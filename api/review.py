"""Public review session. The browser retains documents, Blob stores quotas only."""

import hashlib
import json
import os
from functools import lru_cache
from pathlib import Path

from flask import Flask, request

from checks import check, clean
from quota import reserve, LimitReached
from reader import render, extract, MODEL, DOCUMENT_ERRORS, MODEL_ERRORS

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 4 * 1024**2 + 65536
root = Path(__file__).resolve().parents[1]
results = json.loads((root / "docs/results.json").read_text())
samples = {item["name"]: (digest, item) for digest, item in results.items()}


@app.after_request
def private(response):
    response.headers["Cache-Control"] = "private, no-store"
    return response


@lru_cache(maxsize=6)
def document(name):
    pages = render((root / "samples" / name).read_bytes())
    return [page for page, _ in pages], "\n".join(text for _, text in pages)


@app.get("/api/review")
def names():
    return list(samples)


def upload():
    if request.headers.get("X-Review") != "1" or "file" not in request.files:
        return {"error": "Choose a file in the upload dialog."}, 400
    file = request.files["file"]
    raw = file.read()
    if len(raw) > 4 * 1024**2:
        return {"error": "Upload a file up to 4 MB."}, 413
    digest = hashlib.sha256(raw).hexdigest()
    try:
        pages = render(raw)
    except DOCUMENT_ERRORS:
        return {
            "error": "Use a readable PDF (1–4 pages), JPG or PNG up to 20 megapixels."
        }, 400
    source = "\n".join(text for _, text in pages)
    if sum(len(p) for p, _ in pages) > 3_500_000 or len(source.encode()) > 100_000:
        return {
            "error": "Document too complex. Try fewer pages or a smaller image."
        }, 413

    if digest in results:
        model = results[digest]["model"] + " · replay"
        fields = clean(results[digest]["fields"])
    else:
        if not os.environ.get("NEBIUS_API_KEY", "").strip():
            return {
                "error": "Live extraction is unavailable. Try a saved example."
            }, 503
        try:
            reserve(
                request.headers.get("x-vercel-forwarded-for", "").split(",")[0].strip()
            )
        except LimitReached as exc:
            return {"error": str(exc)}, 429
        except Exception as exc:
            # Never log credentials, document contents or raw exception messages.
            app.logger.warning("Quota reservation failed (%s)", type(exc).__name__)
            return {
                "error": "Could not reserve an upload. Try again later or use an example."
            }, 503
        try:
            fields = clean(extract(pages))
        except MODEL_ERRORS as exc:
            app.logger.warning("Extraction failed (%s)", type(exc).__name__)
            return {
                "error": "Nebius could not read this document. Try a clearer copy or a saved example."
            }, 502
        model = MODEL
    return dict(
        name=(file.filename or "Invoice")[:200],
        digest=digest,
        original=fields,
        model=model,
        source=source,
        pages=[p for p, _ in pages],
    )


@app.post("/api/review")
def review():
    if request.mimetype == "multipart/form-data":
        return upload()
    data = request.get_json()
    if not isinstance(data, dict):
        return {"error": "Invalid review data."}, 400
    name = data.get("name")
    live = data.get("upload")
    if not isinstance(name, str) or (live is None and name not in samples):
        return {"error": "Choose an invoice."}, 400
    try:
        if live is None:
            digest, sample = samples[name]
            original = clean(sample["fields"])
            pages, source = document(name)
        else:
            # Session values are for demonstration only, never a payment authority.
            digest = str(live["digest"])
            source = str(live["source"])
            original = clean(live["original"])
        fields = clean(data.get("fields", original))
        fields["warnings"] = original["warnings"]
        history = [
            dict(
                id=int(r["id"]),
                digest=str(r["digest"]),
                status=str(r["status"]),
                fields=clean(r["fields"]),
            )
            for r in data.get("history", [])
        ]
    except (KeyError, TypeError, AttributeError, ValueError, OverflowError):
        return {"error": "Invalid review data. Reload to reset."}, 400
    issues = check(fields, digest, source, history)
    if issues and data.get("action") == "Approved":
        return {"error": "Resolve the warnings before approval."}, 409
    if data.get("action") == "check" or live is not None:
        return dict(issues=issues, fields=fields)
    return dict(
        name=name,
        model=sample["model"] + " · replay",
        digest=digest,
        fields=fields,
        original=original,
        issues=issues,
        pages=pages,
    )
