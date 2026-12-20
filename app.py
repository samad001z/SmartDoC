import hashlib
import json
import os
import sqlite3
from pathlib import Path

from flask import Flask, abort, g, request

from checks import check, clean
from reader import DOCUMENT_ERRORS, MODEL, MODEL_ERRORS, extract, render

app = Flask(__name__)
app.config.update(
    MAX_CONTENT_LENGTH=9 * 1024**2, TRUSTED_HOSTS=["localhost", "127.0.0.1"]
)
examples = json.loads(Path("docs/results.json").read_text())


@app.before_request
def start():
    if request.method == "POST" and request.headers.get("X-Review") != "1":
        abort(403)
    g.db = sqlite3.connect(os.getenv("INVOICE_DB", "review.sqlite"))
    g.db.row_factory = sqlite3.Row
    g.db.execute("""CREATE TABLE IF NOT EXISTS invoices(
        id INTEGER PRIMARY KEY,name TEXT,digest TEXT,model TEXT,
        original TEXT,fields TEXT,source TEXT,pages TEXT,status TEXT)""")


@app.teardown_request
def finish(_):
    if "db" in g:
        g.db.close()


@app.get("/")
def home():
    return app.send_static_file("index.html")


@app.get("/samples")
def samples():
    return [x["name"] for x in examples.values()]


def history(exclude=0):
    rows = g.db.execute(
        "SELECT id,name,digest,fields,status FROM invoices WHERE id!=? AND status!='Preview' ORDER BY id DESC",
        (exclude,),
    )
    return [dict(dict(row), fields=json.loads(row["fields"])) for row in rows]


@app.get("/history")
def records():
    return history()


@app.post("/read")
def read():
    sample = request.form.get("sample")
    if sample:
        if sample not in samples():
            abort(404)
        name = sample
        data = (Path("samples") / sample).read_bytes()
    else:
        file = request.files["file"]
        data = file.read()
        name = file.filename
    if len(data) > 8 * 1024**2:
        return {"error": "File exceeds 8 MB."}, 413
    digest = hashlib.sha256(data).hexdigest()
    try:
        pages = render(data)
    except DOCUMENT_ERRORS:
        return {
            "error": "Choose a readable, unlocked PDF (1–4 pages), JPG or PNG up to 8 MB and 20 megapixels."
        }, 400
    try:
        if digest in examples:
            fields = examples[digest]["fields"]
            model = examples[digest]["model"] + " · replay"
        else:
            if not os.getenv("NEBIUS_API_KEY"):
                return {
                    "error": "Set NEBIUS_API_KEY on the server, or choose an example."
                }, 503
            fields = extract(pages)
            model = MODEL
        value = json.dumps(clean(fields))
    except MODEL_ERRORS:
        return {
            "error": "Nebius could not return readable invoice data. Check the key and connection or try a clearer copy."
        }, 502
    source = "\n".join(t for _, t in pages)
    with g.db:
        pk = g.db.execute(
            "INSERT INTO invoices VALUES(NULL,?,?,?,?,?,?,?,?)",
            (
                name,
                digest,
                model,
                value,
                value,
                source,
                json.dumps([p for p, _ in pages]),
                "Preview" if sample else "Pending",
            ),
        ).lastrowid
    return detail(pk)


def fetch(pk):
    row = g.db.execute("SELECT * FROM invoices WHERE id=?", (pk,)).fetchone()
    if row is None:
        abort(404)
    return dict(row)


@app.get("/invoice/<int:pk>")
def detail(pk):
    item = fetch(pk)
    for k in ("pages", "original", "fields"):
        item[k] = json.loads(item[k])
    item["issues"] = check(
        item["fields"], item["digest"], item.pop("source"), history(pk)
    )
    return item


@app.post("/invoice/<int:pk>")
def update(pk):
    body = request.get_json()
    action = body["action"]
    with g.db:
        g.db.execute("BEGIN IMMEDIATE")
        item = fetch(pk)
        f = clean(body["fields"])
        f["warnings"] = json.loads(item["original"])["warnings"]
        issues = check(f, item["digest"], item["source"], history(pk))
        if action == "check":
            return {"issues": issues}
        if (
            item["status"] == "Approved"
            or action not in ("Approved", "Held")
            or (issues and action == "Approved")
        ):
            return {
                "error": "Decision blocked. Reopen the record and check the latest matches."
            }, 409
        g.db.execute(
            "UPDATE invoices SET fields=?,status=? WHERE id=?",
            (json.dumps(f), action, pk),
        )
    return detail(pk)


if __name__ == "__main__":
    app.run(port=5050)
