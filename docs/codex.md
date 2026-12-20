# Codex conversation excerpts

The assignment appears in [the attached Claude conversation](claude.txt). The excerpts below preserve the project-specific exchange in order. Credential and budget details, tool calls and repetitive progress messages are omitted. The code, recorded responses and browser recording accompany the exchange.

**Applicant**

> I have done a quick brainstorm session with Claude regarding this. I have attached to you the conversation we had.
>
> Previously, I had thought of using PyPDF and Tesseract OCR, but it retrieves the data from the invoice in an unstructured form. We need a structured, short format.
>
> […] Let's use that and start working on this project.

**Codex**

> I’ll read the Claude brainstorm and inspect the workspace first, then build and test the invoice review flow. I’ll also check how to connect Neovis without exposing the token in the browser or submission.

> I found a working Nebius Token Factory key and confirmed the account has vision models. I’ll use synthetic invoices for the API calls and check the results with separate code for totals, dates, suppliers and duplicates. I’ll keep the paid endpoint local and record the demo so a public visitor can’t spend your credits.

> The six test invoices are ready. They include a resend with a reformatted number, a missing number, an incorrect total, a two-page invoice and a skewed scan. I’m testing the first one against Nebius before running the rest.

> Nebius read both versions of the first invoice and preserved the different number formats. One request disconnected, then succeeded on retry. I’ll save the actual responses so reviewers can replay the examples without a key or another API charge.

> The missing-number test caught a real extraction error. Nebius returned the label “Invoice no.” as the number and reported no warning. I’ll add a rule that blocks label-only values and keep the original response in the verification log.

> All six invoices now have saved Nebius responses. The clean invoice passed the checks, and the skewed scan preserved the reversed dates. I’ll test the review screen, including edits, approval blocking and whether a resend links back to a saved record.

> The server tests passed, including a case where a second invoice was already open when the first was approved. The server rechecked history and blocked the second approval. I also checked the layout in Chrome at desktop and phone widths. I’ll now record a captioned walkthrough and prepare the submission files.

> The browser walkthrough passed from upload through JSON export. I’m preparing a private GitHub repository with the recording, test evidence and transcripts. Reviewers will need access to the repo, so I’ll also make a ZIP you can attach directly.
