<div align="center">

# SmartDoc

**The Invoice That Almost Got Paid** · Syed Saad Ur Rahman

Compare an invoice with its extracted fields, catch a resend and see exactly why approval is blocked.

[**Open the interactive preview ↗**](https://smartdoc-invoice-review.vercel.app) &nbsp; · &nbsp; [Verification log](docs/verification.md) &nbsp; · &nbsp; [Questions & assumptions](docs/questions.md) &nbsp; · &nbsp; [Run locally](#run-locally)

</div>

## Demo · 3 min 04 sec

https://github.com/user-attachments/assets/68008c6a-e3da-4926-a95a-c7a4727d7dd8

[Open the captioned MP4](https://smartdoc-invoice-review.vercel.app/demo.mp4) · [Browse the six test invoices](samples/)

> [!TIP]
> **Reproduce the double-payment risk in under a minute.** In the [preview](https://smartdoc-invoice-review.vercel.app), approve the opening Alder invoice. Choose **Try an example → Resent**. The file and reference have changed, but the warning points back to the original approval. Reload to start again.

### Try your own invoice

Choose **Upload invoice** in the [live reviewer](https://smartdoc-invoice-review.vercel.app). Use synthetic or fully redacted data. Upload a PDF of up to four pages, a JPG or a PNG, up to 4 MB. Vercel processes the document and Nebius receives rendered pages for new files. History stays in this tab until reload. Do not upload confidential supplier or banking details.

The public site allows **5 live attempts per IP per UTC hour**, **20 site-wide per UTC day** and **60 in total** across deployments sharing the same quota store. A failed model call still counts. The six examples, edits and repeat uploads of the same file in one tab need no additional model calls. When live capacity runs out, the examples still work.

## The problem, in my words

A council clerk receives a £1,248 invoice for grounds maintenance. A reminder arrives with a slightly different invoice number. Retyping both documents perfectly could still lead to a double payment.

I wanted the clerk to see the original page beside editable fields, understand each warning and make the final decision. **Ready to approve** means the configured checks passed. Only a clerk can record approval, and SmartDoc never sends a payment.

## Questions I asked (and the answers), and questions I'd still ask

The brief confirmed manual entry, hundreds of invoices a week and a duplicate payment. I had no further answers from the council. Three questions shaped the prototype.

| Question for the council | How it affected the design |
| --- | --- |
| How did the second copy arrive? | Check identical files, reformatted references and similar amounts on nearby dates. |
| Where can a clerk confirm a payment has already been made? | Show earlier review records and their status. Only a ledger connection could confirm payment. |
| Can an external AI service process supplier documents? | Use synthetic or fully redacted invoices only. New files send rendered pages to Nebius. |

[Read the full decision record](docs/questions.md) for supplier identity, purchase orders, retention, tax and approval roles.

## Assumptions I made

One clerk reviews one GBP invoice at a time. Both dates, line items and an explicit VAT amount are expected. The supplier list contains two fictional names. A possible duplicate or a scan without a text layer requires investigation. The current workflow has no override for an unresolved warning.

## What I built and how to run it

| | [Public preview](https://smartdoc-invoice-review.vercel.app) | Local application |
| --- | --- | --- |
| Documents | PDF, JPEG and PNG uploads up to 4 MB plus six examples | PDF, JPEG and PNG uploads plus the examples |
| Extraction | Live Nebius with shared limits and free example replay | Live Nebius requests for new files, replay for identical examples |
| Review | Edit, check, approve, hold and export JSON | Same controls with persistent records |
| History | In the current page until reload | Local SQLite database |

The [browser interface](static/) uses HTML, CSS and JavaScript. The [Flask application](app.py) accepts uploads and keeps the original extraction alongside the reviewed values. [PDFium and Pillow](reader.py) prepare the page images. Gemma reads the layout and returns JSON, including printed amounts that may be wrong.

The [Python checks](checks.py) independently recalculate each row, subtotal and total using decimal arithmetic. A separate text read looks for a matching labeled PDF total. A file hash catches identical copies. Supplier and reference normalization catches resends such as `INV-0042` and `inv 42`. An equal amount in the same currency from the same supplier within 30 days raises a weaker warning.

### Run locally

With Python 3.11 installed, clone the repository and create a virtual environment.

```sh
git clone https://github.com/samad001z/SmartDoC.git
cd SmartDoC
python -m venv .venv
```

Activate with `.venv\Scripts\Activate.ps1` in Windows PowerShell or `source .venv/bin/activate` on macOS and Linux. Then run

```sh
python -m pip install -r requirements.txt
python app.py
```

Open [localhost:5050](http://127.0.0.1:5050). All six examples work without credentials. For new synthetic documents, set `NEBIUS_API_KEY` in the server environment before startup. Uploads are limited to 8 MB, four PDF pages or 20 megapixels per raster image.

> [!IMPORTANT]
> New files send rendered pages to Nebius and can incur charges. Local SQLite stores images, text and fields without encryption. Use fictional data only. There is no authentication, retention policy or connection to council payment records.

<details>
<summary><strong>Deploy and manage the public reviewer on Vercel</strong></summary>

Import the repository root using the Other framework preset. Link a dedicated private Vercel Blob store to production and set `BLOB_STORE_ID` to its store ID for Vercel OIDC access. Add `NEBIUS_API_KEY` as a sensitive production variable. Deploy with `vercel --prod`. Keep credentials out of the repository and browser. Without model credentials the examples still work.

The [review function](api/review.py) checks edited fields and session history supplied by the browser. Decisions are for demonstration only. It does not write uploaded invoices or fields to Blob. The [quota module](quota.py) reserves private slots before each model request. Slot names use UTC windows and hourly pseudonyms for visitor addresses. If storage fails or two requests contend for a slot, extraction stops. Partial reservations can consume capacity. Change `HOURLY`, `DAILY` or `TOTAL` in quota.py and redeploy to adjust the limits. Keep the same store and prefix across deployments. The total cap does not reset at midnight. These limits bound request counts, not exact charges or other uses of the key.

</details>

## How I checked it works

I compared the [saved model output](docs/results.json) with six [generated documents](fixtures.py). Two cases show why the original and the arithmetic both matter.

| Test invoice | What happened |
| --- | --- |
| [Clean invoice](samples/01-Alder.pdf) | Three rows totalled £1,040. Adding £208 VAT matched the printed £1,248. |
| [Resend](samples/02-Resent.pdf) | A different file hash passed the exact-file check. The normalized supplier and reference matched the earlier decision. |
| [Missing number](samples/03-Missing-number.pdf) | **Gemma copied “Invoice no.” as the value** and gave no warning. I added a rule to reject field labels and common placeholders. |
| [Wrong total](samples/04-Wrong-total.pdf) | **The supplier overstated the total by £180.** Both Gemma and the PDF text said £1,428. Arithmetic caught the discrepancy. |
| [Two pages](samples/05-Two-pages.pdf) | The fields were correct. A page-split warning still blocked approval, an unnecessary hold. |
| [Skewed scan](samples/06-Skewed.jpg) | The due date preceded the issue date, and there was no embedded text to check. |

Run `python -m unittest -v` for the [workflow tests](test_app.py). They replay recorded outputs using temporary databases, including a case where another approval changes history while a review is open. These documents share one template, so the results cannot establish accuracy across suppliers. [Full verification log →](docs/verification.md)

## How I used AI tools

I explored OCR and duplicate matching with [Claude](docs/claude.txt). [Codex](docs/codex.md) implemented the application, generated the fixtures, ran tests and prepared the documentation, recording and preview. The linked Codex file contains conversation excerpts. Inside the application, Nebius Token Factory hosts Google's `gemma-3-27b-it` for transcription. The [prompt and request](reader.py) are available for review.

## What I'd do next with more time

First, connect the supplier register and payment ledger using stable supplier IDs. Give authorised staff a way to resolve legitimate recurring invoices and record why they did so. Before a pilot, agree on data handling and access controls, then measure missed duplicates, false holds and review time on unfamiliar layouts.
