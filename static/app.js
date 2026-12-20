const $ = (id) => document.getElementById(id);
const icons = {
  upload: "M12 16V3m-6 6 6-6 6 6M4 15v5h16v-5",
  download: "M12 3v13m-6-6 6 6 6-6M4 17v4h16v-4",
  check: "m4 12 5 5L20 6",
  file: "M5 3h9l5 5v13H5zM14 3v6h5M9 13h6m-6 4h6",
  spark: "M10 4Q10 12 2 13Q10 14 10 22Q11 14 19 13Q11 12 10 4ZM19 2v6m-3-3h6",
  fit: "M3 9V4h5m8 0h5v5M3 15v5h5m8 0h5v-5",
  edit: "m4 16 12-12 4 4-12 12-5 1zM14 6l4 4",
};
document.querySelectorAll("i").forEach((i) => {
  i.innerHTML =
    '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round"><path d="' +
    icons[i.dataset.icon] +
    '"/></svg>';
});
let doc,
  editing = false,
  page = 0,
  zoom = 100,
  revision = 0,
  busy = false;
const esc = (v) =>
  String(v)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll('"', "&quot;");
const amount = (v) =>
  /^\d+(\.\d{1,2})?$/.test(v)
    ? Number(v).toLocaleString("en-GB", { minimumFractionDigits: 2 })
    : v;
async function api(url, body) {
  if (window.previewRequest) return window.previewRequest(url, body);
  const options = body
    ? { method: "POST", headers: { "X-Review": "1" }, body }
    : {};
  if (body && !(body instanceof FormData)) {
    options.headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(body);
  }
  const r = await fetch(url, options);
  if (r.status === 413) throw Error("Please use a file under 8 MB.");
  const data = await r.json();
  if (!r.ok) throw Error(data.error || "Request failed.");
  return data;
}
window.onunhandledrejection = (e) => {
  $("message").textContent = e.reason.message;
};
function preview() {
  $("page").src = doc.pages[page];
  $("page").style.width = zoom + "%";
  $("scale").textContent = zoom + "%";
  $("count").textContent = "Page " + (page + 1) + " of " + doc.pages.length;
  $("prev").disabled = !page;
  $("next").disabled = page === doc.pages.length - 1;
}
$("prev").onclick = () => {
  page--;
  preview();
};
$("next").onclick = () => {
  page++;
  preview();
};
$("plus").onclick = () => {
  zoom = Math.min(240, zoom + 20);
  preview();
};
$("minus").onclick = () => {
  zoom = Math.max(60, zoom - 20);
  preview();
};
$("fit").onclick = () => {
  zoom = 100;
  preview();
};
function flags() {
  const problems = Object.values(doc.issues);
  const approved = doc.status === "Approved";
  document.getElementById("export").disabled = editing;
  $("badge").textContent = approved
    ? "Approved"
    : problems.length
      ? "Needs review"
      : "Ready to approve";
  $("badge").classList.toggle("warn", !!problems.length && !approved);
  $("issues").innerHTML = problems
    .map((p) => "<div>" + esc(p) + "</div>")
    .join("");
  $("approve").disabled = approved || editing || !!problems.length;
  $("hold").disabled = approved || editing;
  $("edit").hidden = approved;
  $("info").textContent =
    "Source · " +
    doc.model +
    "\nRecord #" +
    doc.id +
    " · " +
    doc.status +
    "\nChecked supplier, reference, dates, GBP, rows, subtotal, VAT arithmetic, PDF total, model warnings and history.\n\nOriginal extraction\n" +
    JSON.stringify(doc.original, null, 2);
}
function draw() {
  const f = doc.fields;
  const value = (key, title, row = -1, format = false) => {
    let v = (row < 0 ? f : f.items[row])[key];
    if (editing)
      return (
        '<input aria-label="' +
        title +
        '" data-key="' +
        key +
        '" data-row="' +
        row +
        '" value="' +
        esc(v) +
        '">'
      );
    return esc(v ? (format ? amount(v) : v) : "Missing");
  };
  $("edit").lastChild.textContent = editing ? "Done editing" : "Edit fields";
  $("add").hidden = !editing;
  $("fields").innerHTML = Object.entries({
    vendor: "Vendor",
    number: "Invoice number",
    issued: "Issue date",
    due: "Due date",
    ...(editing ? { currency: "Currency" } : {}),
  })
    .map(([k, t]) => "<label>" + t + "<b>" + value(k, t) + "</b></label>")
    .join("");
  $("items").innerHTML =
    "<table><thead><tr><th>Description</th><th>Qty</th><th>Unit price</th><th>Amount</th>" +
    (editing ? "<th></th>" : "") +
    "</tr></thead><tbody>" +
    f.items
      .map(
        (_, i) =>
          "<tr>" +
          ["description", "qty", "price", "amount"]
            .map(
              (k, j) =>
                "<td>" + value(k, k + " " + (i + 1), i, j > 1) + "</td>",
            )
            .join("") +
          (editing
            ? '<td><button aria-label="Remove row" data-remove="' +
              i +
              '">×</button></td>'
            : "") +
          "</tr>",
      )
      .join("") +
    "</tbody></table>";
  $("totals").innerHTML = Object.entries({
    subtotal: "Subtotal",
    tax: "VAT",
    total: "Total (" + esc(f.currency) + ")",
  })
    .map(
      ([k, t]) =>
        '<div class="sum">' +
        t +
        "<span>" +
        (!editing && f.currency === "GBP" && f[k] ? "£" : "") +
        value(k, k, -1, true) +
        "</span></div>",
    )
    .join("");
  flags();
}
async function recheck() {
  const id = ++revision;
  const result = await api("/invoice/" + doc.id, {
    action: "check",
    fields: doc.fields,
  });
  if (id !== revision) return false;
  doc.issues = result.issues;
  flags();
  return true;
}
$("edit").onclick = async () => {
  if (editing && !(await recheck())) return;
  editing = !editing;
  document.querySelector(".inner").scrollTop = 0;
  draw();
};
document.querySelector(".inner").oninput = (e) => {
  const { key, row } = e.target.dataset;
  if (!key) return;
  const target = row < 0 ? doc.fields : doc.fields.items[row];
  target[key] = e.target.value;
  revision++;
};
$("add").onclick = () => {
  doc.fields.items.push({ description: "", qty: "", price: "", amount: "" });
  draw();
};
$("items").onclick = (e) => {
  if (e.target.dataset.remove !== undefined) {
    doc.fields.items.splice(+e.target.dataset.remove, 1);
    draw();
  }
};
function mode(list) {
  $("list").hidden = !list;
  $("panels").hidden = list;
  $("review").classList.toggle("current", !list);
  $("history").classList.toggle("current", list);
  document.querySelector("h1").textContent = list
    ? "Review history"
    : "Invoice review";
}
function show(item) {
  revision++;
  doc = item;
  editing = false;
  page = 0;
  zoom = 100;
  mode(false);
  $("filename").textContent = doc.name;
  $("message").textContent = "";
  document.querySelector(".inner").scrollTop = 0;
  document.querySelector(".paper").scrollTop = 0;
  preview();
  draw();
}
async function load(sample, file) {
  if (busy) return;
  const data = new FormData();
  const maxMB = window.previewRequest ? 4 : 8;
  if (file && file.size > maxMB * 1024 ** 2) throw Error("File exceeds " + maxMB + " MB.");
  if (sample) data.append("sample", sample);
  else data.append("file", file);
  busy = true;
  $("examples").disabled = $("upload").disabled = true;
  $("message").textContent = sample
    ? "Loading example…"
    : "Reading invoice with Nebius. This may take a minute…";
  $("panels").inert = true;
  try {
    show(await api("/read", data));
  } finally {
    $("panels").inert = false;
    busy = $("examples").disabled = $("upload").disabled = false;
  }
}
$("examples").onchange = (e) => {
  if (e.target.value) load(e.target.value);
  e.target.selectedIndex = 0;
};
function ask(title, notice, label, fn, file = false) {
  $("title").textContent = title;
  $("notice").textContent = notice;
  $("file").hidden = !file;
  $("file").value = "";
  $("confirm").textContent = label;
  $("confirm").disabled = file;
  $("file").onchange = () => {
    $("confirm").disabled = !$("file").files.length;
  };
  $("confirm").onclick = () => {
    $("modal").close();
    fn();
  };
  $("modal").showModal();
}
$("upload").onclick = () =>
  ask(
    "Upload invoice",
    window.previewRequest ? "PDF (1-4 pages), JPG or PNG, 4 MB max. Use synthetic or redacted invoices only. Vercel processes your file and sends page images to Nebius for extraction. History clears on reload. Up to 5 live attempts per IP per UTC hour, subject to a shared quota." : "PDF (up to 4 pages), JPG or PNG · 8 MB max. Use synthetic data only. New files send page images to Nebius and are saved locally.",
    "Extract fields",
    () => load(null, $("file").files[0]),
    true,
  );

async function save(action) {
  show(await api("/invoice/" + doc.id, { action, fields: doc.fields }));
  $("message").textContent =
    action === "Held"
      ? "Held for review in History."
      : "Approval recorded locally. No payment was sent.";
}
$("approve").onclick = () =>
  ask(
    "Confirm review",
    "I checked the fields against the original, checked for prior payment and verified the supplier. This records a local decision only.",
    "Confirm approval",
    () => save("Approved"),
  );
$("hold").onclick = () => save("Held");
$("export").onclick = () => {
  const { pages, ...record } = doc;
  const link = document.createElement("a");
  link.href = URL.createObjectURL(
    new Blob([JSON.stringify(record, null, 2)], { type: "application/json" }),
  );
  link.download = "invoice-" + doc.id + ".json";
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 5000);
};
$("review").onclick = () => mode(false);
$("history").onclick = async () => {
  if (busy) return;
  const records = await api("/history");
  mode(true);
  $("message").textContent = "";
  $("list").innerHTML = records.length
    ? "<table><tr><th>Vendor / invoice</th><th>Total</th><th>Status</th><th></th></tr>" +
      records
        .map(
          (r) =>
            "<tr><td>#" +
            r.id +
            " · " +
            esc(r.fields.vendor) +
            " / " +
            esc(r.fields.number) +
            "</td><td>" +
            esc(r.fields.currency) +
            " " +
            esc(amount(r.fields.total)) +
            "</td><td>" +
            r.status +
            '</td><td><button data-id="' +
            r.id +
            '">Open</button></td></tr>',
        )
        .join("") +
      "</table>"
    : "No uploads or saved decisions yet. Example previews stay out of history until you hold or approve them.";
};
$("list").onclick = async (e) => {
  if (e.target.dataset.id) show(await api("/invoice/" + e.target.dataset.id));
};
api("/samples").then((names) => {
  names.forEach((n) =>
    $("examples").add(
      new Option(n.slice(3).split(".")[0].replaceAll("-", " "), n),
    ),
  );
  load(names[0]);
});
