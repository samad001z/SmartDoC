"""Run with Playwright, Chrome and ffmpeg installed. Uses only the recorded examples."""

import os
import subprocess
import threading
import uuid
from pathlib import Path

from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server

from app import app

Path("work").mkdir(exist_ok=True)
os.environ["INVOICE_DB"] = f"work/{uuid.uuid4()}.sqlite"
server = make_server("127.0.0.1", 5052, app)
threading.Thread(target=server.serve_forever, daemon=True).start()
with sync_playwright() as pw:
    b = pw.chromium.launch(channel="chrome")
    size = {"width": 1366, "height": 976}
    p = b.new_page(viewport=size, record_video_dir="work", record_video_size=size)
    p.set_default_timeout(5000)
    p.on("pageerror", lambda e: print(e))
    p.goto("http://127.0.0.1:5052")
    p.wait_for_selector("#badge:not(:empty)")
    p.evaluate("""()=>{
        document.body.style.height='900px'
        const caption=document.createElement('div')
        caption.id='caption'
        caption.style='position:fixed;bottom:0;left:0;right:0;background:#143932;color:white;text-align:center;padding:24px;font:19px/28px Segoe UI'
        document.body.append(caption)
        document.querySelectorAll('.viewer,.form').forEach(el=>el.style.height='700px')
    }""")

    def say(s, seconds=8):
        p.evaluate("s=>document.getElementById('caption').textContent=s", s)
        p.wait_for_timeout(seconds * 1000 / 3)

    def choose(i):
        p.select_option("#examples", index=i)
        p.wait_for_function(
            "i=>document.getElementById('filename').textContent.startsWith('0'+i)",
            arg=i,
        )

    say(
        "SmartDoc   /   Can a council clerk spot a repeat invoice before it reaches the payment system?"
    )
    say(
        "On the left is the source. On the right is Gemma’s extraction, with separate checks in Python."
    )
    p.click("#upload")
    p.set_input_files("#file", "samples/01-Alder.pdf")
    say(
        "New documents send page images to Nebius. These synthetic examples replay saved responses at no cost."
    )
    p.click("#confirm")
    p.wait_for_function(
        "()=>document.querySelector('#info').textContent.includes('Pending')"
    )
    say(
        "Alder & Co issued INV-0042 on 31 May. Compare those details with the printed header."
    )
    p.click("#plus")
    p.eval_on_selector(".paper", "e=>{e.scrollTop=320;e.scrollLeft=80}")
    say(
        "Four visits at £150 give £600. The other two rows bring the subtotal to £1,040."
    )
    say("Adding £208 VAT gives £1,248. The PDF text also confirms that printed total.")
    p.click("#fit")
    p.eval_on_selector(".paper", "e=>e.scrollTop=0")
    p.click("summary")
    p.eval_on_selector(".inner", "e=>e.scrollTop=320")
    say(
        "Verification details preserve the original output, even after a clerk changes a field."
    )
    p.click("summary")
    p.click("#edit")
    p.fill('input[data-key="qty"][data-row="0"]', "5")
    say(
        "Let’s deliberately change the first quantity to five and check whether the clerk can still approve."
    )
    p.click("#edit")
    assert p.is_disabled("#approve")
    say(
        "The quantity no longer explains £600. Approval is blocked until the discrepancy is resolved."
    )
    p.click("#edit")
    p.fill('input[data-key="qty"][data-row="0"]', "4")
    p.click("#edit")
    say(
        "Restoring the printed quantity clears the warning. A human still needs to check the invoice."
    )
    p.click("#approve")
    say(
        "Approval records a local decision only. No money moves and no payment system is connected."
    )
    p.click("#confirm")
    p.wait_for_selector("#message:not(:empty)")
    p.click("#history")
    say(
        "History now contains one approved invoice. What happens if the supplier sends a different PDF?"
    )
    choose(2)
    assert "Same supplier" in p.inner_text("#issues")
    say(
        "The resend says ‘inv 42’. The file bytes changed, but the supplier and normalized reference still match."
    )
    p.click("#hold")
    p.wait_for_selector("#message:not(:empty)")
    say(
        "Hold keeps the resend in history for investigation. The clerk can open the earlier record by ID."
    )
    choose(3)
    say(
        "Here the number is blank. Gemma copied the label ‘Invoice no.’ and gave no warning."
    )
    say(
        "A rule rejects the label. The same supplier and total also trigger a weaker match within 30 days."
    )
    choose(4)
    p.eval_on_selector(".paper", "e=>e.scrollTop=250")
    say(
        "This supplier printed £1,428. The model copied it correctly, but the arithmetic says £1,248."
    )
    choose(5)
    say(
        "The Birch invoice spans two pages. Gemma flagged the split, so the clerk must review it."
    )
    p.click("#next")
    say(
        "The second page carries the totals. Page controls let the clerk compare them with the first page’s rows."
    )
    choose(6)
    assert p.is_disabled("#approve")
    say(
        "This rotated scan has no text layer. Its due date is also earlier than its issue date."
    )
    p.click("#history")
    say(
        "Only uploads and saved decisions appear here. An example preview alone does not enter the matching pool."
    )
    p.locator("#list button").last.click()
    with p.expect_download() as result:
        p.click("#export")
    assert result.value.suggested_filename.endswith(".json")
    say(
        "JSON export includes the original, reviewed fields and checks. A council would still need its own supplier and payment records."
    )
    b.close()
    video = p.video.path()
subprocess.run(
    [
        "ffmpeg",
        "-loglevel",
        "error",
        "-y",
        "-i",
        str(video),
        "-vf",
        "setpts=3*PTS,fps=12",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "19",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        "docs/demo.mp4",
    ],
    check=True,
)
