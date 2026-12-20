# Questions & Assumptions

The brief confirms PDFs and scans, hundreds of invoices per week, manual entry and a duplicate payment. I have no council replies. These are the questions I would take to accounts payable, IT and information governance before a pilot.

| Question | Working assumption and consequence |
|---|---|
| Can you walk me through both copies of last month’s invoice and their payment records? Which systems saw them? | A supplier may change formatting on a reminder. Check file bytes, normalized supplier and reference, then amount and issue date proximity. An empty history cannot rule out prior payment. |
| Where is the ledger of paid, pending, rejected and credited invoices? Can we query it by supplier ID? | Local SQLite only knows about this installation. A match blocks approval even for a held invoice. Accounts staff must investigate outside the app. |
| Which supplier master, aliases and bank-change procedures apply? | Only two invented names are recognized. No identity or bank verification. A matching name is easy to copy. |
| Which fields and format does the finance system require? Are purchase orders and goods receipts mandatory? | Export JSON for inspection. No PO matching, integration or transfer of funds. |
| What does approval mean, who can give it, and are there value thresholds or a second sign-off? | One clerk records a demo decision. Production requires authenticated roles, segregation of duties and an audit trail. |
| Can external inference process invoices? Which regions, retention terms and access controls are acceptable? | Only synthetic or fully redacted documents. Vercel review history clears on reload and the private quota store holds request counters only. New uploads send all rendered pages to Nebius. Local images and fields persist in an unencrypted database. |
| Which currencies, tax rates, credits, discounts and rounding conventions occur? | GBP, positive totals, explicit VAT amount including zero, exact row arithmetic and two decimal places. Other formats may require a hold. |
| How common are handwriting, ambiguous dates, partial deliveries and batches? | One invoice per upload. Require both dates, allow same-day terms and hold all scans without independent text. |
| Which mistakes cost most, and how many false alerts can staff handle? | Prefer a hold to a missed duplicate. Measure field errors, false alerts and review time on representative, approved data before changing thresholds. |
