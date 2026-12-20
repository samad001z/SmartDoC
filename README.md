# The Invoice That Almost Got Paid: Syed Saad Ur Rahman

## The problem, in my words

A clerk needs to catch two different errors. A supplier can print the wrong total, and a model can misread a perfectly good invoice. Either can also be a resend. SmartDoc puts the source beside editable fields and gives a reason whenever it blocks approval. A clean result still needs a human decision.

## Questions I asked (and the answers), and questions I'd still ask

The brief establishes the manual process and a double payment. No council answers were available. My first questions would be how the two copies entered the system, where to check prior payments, and whether an external model can see invoice data. See [Questions & Assumptions](docs/questions.md) for the full list and the effect of each unanswered question.

## Assumptions I made

This is a local, single-clerk exercise with fictional suppliers, GBP amounts and one invoice per file. “Approved” records a decision in SQLite. It never pays a supplier. Only use synthetic data. The app has no login, retention policy or production access controls. It stores rendered pages, text and fields locally, including previews. New files send page images to Nebius. The paid endpoint stays on localhost, so the submission includes a recording instead of a public deployment.

## What I built and how to run it

Use Python 3.11 from the repository root. On Windows PowerShell run

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

On macOS or Linux use `python3 -m venv .venv` and `.venv/bin/python` for the last two commands. Open [localhost](http://127.0.0.1:5050). The six bundled documents replay saved Nebius results by SHA-256 and work without a key. To process new documents, set the server environment variable `NEBIUS_API_KEY` before starting Flask. The app does not load .env files. Each new upload can incur a charge. PDFs up to four pages, PNG and JPEG are supported, with an 8 MB file limit and a 20 MP raster limit.

1. Compare Alder's original with the fields. Edit a quantity and choose **Done editing** to see a mismatch. Restore the original before approving.
2. Open **Try an example** and choose **Resent**. Check the matching record ID in **History**. Example previews enter history only on hold or approval. Uploaded documents enter history immediately.
3. Use **Hold** to save corrections for later. Unsaved edits are lost on navigation. **JSON** exports the reviewed fields, original extraction, status and check results.

### Design and known limits

- Flask serves a plain browser client. PDFium renders pages and reads the PDF text separately. Gemma receives page images together so it can associate table cells and headers. It returns prompted JSON. Malformed results may require retrying.
- Python checks required fields, supplier names, dates, GBP, line arithmetic, VAT addition and a labeled PDF total. Decimal arithmetic avoids binary floating-point rounding. A matching text layer corroborates the printed total only. Other fields can still be wrong. A scan or unrecognized layout can require manual review outside the app.
- A file digest catches identical uploads. Supplier plus normalized reference catches some resends. A same-supplier, same-currency, equal-total match within 30 days raises a weaker alert. Approval rechecks history inside a write transaction. Matching scans local records and can overflag recurring work or miss aliases. Held and pending matches also block approval. The prototype has no duplicate resolution override.
- The supplier register is two hardcoded names. There is no fraud detection, proof of delivery, ledger integration or guarantee the invoice is unpaid. History reflects current decisions, not a complete audit trail. Use a fresh database path via `INVOICE_DB` for isolated runs.

## How I checked it works

[Verification log](docs/verification.md) links the six files and [saved Nebius results](docs/results.json). Run `python -m unittest -v` in the activated environment. Tests use temporary databases. [demo.py](demo.py) drives Chrome using Playwright and records the main workflow. Re-recording additionally requires Playwright with its FFmpeg runtime, Google Chrome and the ffmpeg command on PATH.

## How I used AI tools

The [Claude brainstorm](docs/claude.txt) explored OCR, business identifiers and verification. [Codex conversation excerpts](docs/codex.md) cover implementation and testing. Codex wrote the application, generated fixtures, ran the checks and prepared these notes and recording. Nebius Token Factory served google/gemma-3-27b-it for transcription. On the blank-number sample the model copied the field label as a value. That finding led to an explicit placeholder check.

## What I'd do next with more time

Start with a read-only ledger lookup, stable supplier IDs and a way to resolve false matches. Test unfamiliar layouts with accounts staff and measure missed errors and unnecessary holds. Before a pilot, agree on processing permissions, retention, authentication, audit logging and spending limits.

## Demo: [Watch the captioned walkthrough](docs/demo.mp4)

Download the MP4 if GitHub shows a file preview. The recording uses saved responses in a fresh database. No real council documents or payments are involved.
