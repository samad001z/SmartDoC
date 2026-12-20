// The public demo keeps decisions in this page only. No file or API key is needed.
window.previewRequest = (() => {
  const records = new Map();
  let next = 1;
  async function evaluateSample(payload) {
    const response = await fetch("/api/review", payload && {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (response.status === 413) throw Error("Demo capacity reached. Reload to reset.");
    if (!response.ok) throw Error("Unable to check this example. Reload to retry.");
    return response.json();
  }
  return async function previewRequest(url, body) {
    if (url === "/samples") return evaluateSample();
    const history = Array.from(records.values()).reverse();
    if (url === "/history") return history;

    const opening = url === "/read";
    const id = opening ? next++ : Number(url.split("/").pop());
    const current = records.get(id);
    const name = opening ? body.get("sample") : current?.name ?? doc.name;
    const action = body?.action;
    const item = await evaluateSample({
      name, action, fields: body?.fields ?? current?.fields,
      history: history.filter(record => record.id !== id),
    });
    if (action === "check") return item;
    const status = action ?? current?.status ?? "Preview";
    if (action) records.set(id, {id, name, status, fields: structuredClone(item.fields)});
    return {...item, id, status};
  };
})();
