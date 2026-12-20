// Keep documents in memory in this tab. Only multipart requests can invoke Nebius.
window.previewRequest = (() => {
  const records = new Map();
  const uploads = new Map();
  let next = 1;
  async function requestReview(payload) {
    const file = payload instanceof FormData;
    const response = await fetch("/api/review", payload && {
      method: "POST",
      headers: file ? {"X-Review":"1"} : {"Content-Type":"application/json"},
      body: file ? payload : JSON.stringify(payload),
    });
    const data = await response.json().catch(() => null);
    if (!response.ok || !data) {
      throw Error(data?.error || (response.status === 413
        ? "Choose a smaller file (4 MB maximum)."
        : "Review service unavailable. Please try again later."));
    }
    return data;
  }

  return async function previewRequest(url, body) {
    if (url === "/samples") return requestReview();
    const history = Array.from(records.values()).reverse();
    if (url === "/history") return history;
    const opening = url === "/read";
    const id = opening ? next++ : Number(url.split("/").pop());
    const current = records.get(id);
    if (opening && body.has("file")) {
      const file = body.get("file");
      const bytes = await crypto.subtle.digest("SHA-256", await file.arrayBuffer());
      const hash = Array.from(new Uint8Array(bytes), b=>b.toString(16).padStart(2,"0")).join("");
      const previous = Array.from(uploads.values()).find(u=>u.digest===hash);
      uploads.set(id, previous ? {...previous, name:file.name} : await requestReview(body));
    }
    const uploaded = uploads.get(id);
    const name = uploaded?.name ?? (opening ? body.get("sample") : current?.name ?? doc.name);
    const action = body?.action;
    const result = await requestReview({
      name, action, fields: body?.fields ?? current?.fields,
      upload: uploaded && {digest:uploaded.digest,source:uploaded.source,original:uploaded.original},
      history: history.filter(record => record.id !== id),
    });
    const item = uploaded ? {...uploaded, ...result} : result;
    if (action === "check") return result;
    const status = action ?? current?.status ?? (uploaded ? "Pending" : "Preview");
    if (action || (uploaded && opening)) {
      records.set(id, {id, name, status, digest:item.digest, fields:structuredClone(item.fields)});
    }
    const {source, ...visible} = item;
    return {...visible, id, status};
  };
})();
