"""Stateless Vercel preview. Only bundled synthetic invoices can be opened."""

import json
from functools import lru_cache
from pathlib import Path

from flask import Flask, request

from checks import check, clean
from reader import render

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 256 * 1024
root = Path(__file__).resolve().parents[1]
results = json.loads((root / "docs/results.json").read_text())
samples = {item["name"]: (digest, item) for digest, item in results.items()}


@lru_cache(maxsize=6)
def document(name):
    pages = render((root / "samples" / name).read_bytes())
    return [page for page, _ in pages], "\n".join(text for _, text in pages)


@app.get("/api/review")
def names():
    return list(samples)


@app.post("/api/review")
def review():
    data = request.get_json()
    if (
        not isinstance(data, dict)
        or not isinstance(data.get("name"), str)
        or data["name"] not in samples
    ):
        return {"error": "Choose one of the demo invoices."}, 400
    name = data["name"]
    digest, sample = samples[name]
    original = clean(sample["fields"])
    pages, source = document(name)
    try:
        fields = clean(data.get("fields", original))
        fields["warnings"] = original["warnings"]
        history = [
            dict(
                id=int(r["id"]),
                digest=samples[r["name"]][0],
                status=r["status"],
                fields=clean(r["fields"]),
            )
            for r in data.get("history", [])
        ]
    except (KeyError, TypeError, AttributeError, ValueError, OverflowError):
        return {"error": "Invalid demo data. Reload to reset."}, 400
    issues = check(fields, digest, source, history)
    if issues and data.get("action") == "Approved":
        return {"error": "Resolve the warnings before approval."}, 409
    if data.get("action") == "check":
        return {"issues": issues}
    return dict(
        name=name,
        model=sample["model"] + " · replay",
        digest=digest,
        fields=fields,
        original=original,
        issues=issues,
        pages=pages,
    )
