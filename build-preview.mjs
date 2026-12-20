import { copyFileSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";

mkdirSync("public/static", {recursive:true});
for (const file of ["app.js", "style.css", "preview.js"]) {
  copyFileSync("static/" + file, "public/static/" + file);
}
copyFileSync("docs/demo.mp4", "public/demo.mp4");
const html = readFileSync("static/index.html", "utf8")
  .replace('<script src="/static/app.js">', '<script src="/static/preview.js"></script><script src="/static/app.js">')
  .replace("Westbridge City Council", "Demo · History resets on reload")
  .replace(/<button id="upload"[\s\S]*?<\/button>/, '<button id="upload" class="primary">Watch demo</button>')
  .replace('<div id="message"', '<p class="preview-note">Explore six synthetic invoices with saved AI results. Approve Alder, then choose Resent to see a duplicate. Reload to reset.</p><div id="message"');
writeFileSync("public/index.html", html);
