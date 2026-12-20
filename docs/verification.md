# Verification log

Six synthetic documents generated with [fixtures.py](../fixtures.py), all processed through Nebius with google/gemma-3-27b-it. Compare the [saved fields](results.json) with the printed documents and generator literals. One connection closed on the second document. The retry worked. The tests replay the saved responses to separate model variability from rule regressions.

The generator prints grounds maintenance 4 × £150, hedge trimming 5 × £64 and green waste collection 2 × £60. These give £600 + £320 + £120 = £1,040. VAT adds £208 for £1,248. All six outputs preserved these descriptions, quantities, prices, row amounts, subtotal and VAT. Issue date is 31 May 2026. The default due date is 30 June 2026.

| Input and check | What the model returned | Outcome and limitation |
|---|---|---|
| [Clean](../samples/01-Alder.pdf) · compare sender, reference, dates and all amounts with the printed page | Alder & Co, INV-0042, both dates correct, GBP 1248.00 | Ready in empty history. An independent PDF text read found the same labeled total. |
| [Resend](../samples/02-Resent.pdf) · save the clean invoice first | inv 42, correct dates and total. File hash differs. | Ready in isolation. Blocked after the first approval because both references normalize to 42. Also tested a byte-identical repeat. |
| [Blank number](../samples/03-Missing-number.pdf) · inspect empty space opposite the label | **Wrong.** Returned “Invoice no.” with no warnings. | A simple presence test would pass. Added a rejection for label-only and placeholder values. Other hallucinations remain possible. |
| [Incorrect total](../samples/04-Wrong-total.pdf) · compare print and independently add VAT | INV-0081, printed 1428.00 copied correctly | PDF text agrees with the error. Arithmetic blocks approval because the invoice overstates the sum by £180. |
| [Two pages](../samples/05-Two-pages.pdf) · rows on page one, totals on page two | Birch Services, B-213, correct total. Warned about page split. | Conservative false alert. All model warnings block approval, even this informational warning. |
| [Skewed scan](../samples/06-Skewed.jpg) · grayscale, four-degree rotation, blur and JPEG compression | INV-0097, due 12 May 2026, issued 31 May 2026, correctly transcribed | Reversed dates and no PDF text trigger review. With the first invoice saved, a weaker supplier/amount/date match also fires despite different references. |

Run `python -m unittest -v` for workflow assertions. The browser walkthrough also exercises upload, edit, approval, hold, history, paging and JSON download. The examples share a template. They do not measure general accuracy on real suppliers, handwriting or unseen layouts.

To rerun paid inference, back up and move results.json out of docs, then run `python verify.py 6` with the key configured. It skips saved hashes. Check that all six completed before starting the app. Results can differ on rerun.

## Live upload verification

A fresh synthetic PDF uploaded through Vercel returned Alder & Co, INV-8710, issued 2 March 2026 and due 2 April 2026. The test used one live Nebius request. A separate browser run uploaded the bundled Alder PDF, changed a quantity, observed the row warning, selected Hold and reuploaded the same file. It produced an identical-file alert with one multipart request. All six example workflows were checked again.

[Quota tests](../test_quota.py) simulate the private store and model to check hourly, daily and cumulative limits, stale listings, storage failure, invalid input and free sample replay. The production quota was not deliberately exhausted.
