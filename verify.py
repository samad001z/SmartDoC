import hashlib
import json
import sys
from pathlib import Path

from reader import DOCUMENT_ERRORS, MODEL, MODEL_ERRORS, extract, render

out = Path("docs/results.json")
results = json.loads(out.read_text()) if out.exists() else {}
for path in sorted(Path("samples").glob("*"))[: int(sys.argv[1])]:
    raw = path.read_bytes()
    key = hashlib.sha256(raw).hexdigest()
    if key in results:
        continue
    try:
        fields = extract(render(raw))
    except (*DOCUMENT_ERRORS, *MODEL_ERRORS) as error:
        print(path, type(error).__name__, str(error), flush=True)
        continue
    print(path, fields, flush=True)
    results[key] = {"name": path.name, "model": MODEL, "fields": fields}
    out.write_text(json.dumps(results, indent=2))
