// Parses PDFs with OpenResume's own parser code (steps 2-4 are used unchanged; step 1 only swaps the browser PDF reader for Node).
// Usage: node openresume.mjs <path to an open-resume checkout> <pdf> [<pdf> ...]   (prints JSON)
import { build } from "esbuild";
import { readFileSync, writeFileSync, mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import path from "node:path";
import { pathToFileURL } from "node:url";

const [repoArg, ...pdfs] = process.argv.slice(2);
const repo = repoArg && path.resolve(repoArg);
if (!repo || !pdfs.length) { console.error("usage: node openresume.mjs <open-resume checkout> <pdf>..."); process.exit(2); }
const lib = path.join(repo, "src/app/lib/parse-resume-from-pdf");
const dir = mkdtempSync(path.join(tmpdir(), "openresume-"));
const entry = path.join(dir, "entry.ts");
writeFileSync(entry, `
import { groupTextItemsIntoLines } from ${JSON.stringify(lib + "/group-text-items-into-lines")};
import { groupLinesIntoSections } from ${JSON.stringify(lib + "/group-lines-into-sections")};
import { extractResumeFromSections } from ${JSON.stringify(lib + "/extract-resume-from-sections")};
export const parse = (textItems) => {
  const lines = groupTextItemsIntoLines(textItems);
  const sections = groupLinesIntoSections(lines);
  return { lines: lines.map(l => l.map(i => i.text).join(" ")), sections: Object.fromEntries(Object.entries(sections).map(([k, v]) => [k, v.length])), resume: extractResumeFromSections(sections) };
};`);
const out = path.join(dir, "bundle.mjs");
// The parser imports the app's Redux store only for its default values; the parsing code itself never uses Redux, so it gets an empty stand-in.
const stub = path.join(dir, "redux-stub.js");
writeFileSync(stub, "export const createSlice = () => ({ actions: {}, reducer: () => ({}) }); export const configureStore = () => ({});");
await build({ entryPoints: [entry], bundle: true, format: "esm", platform: "node", outfile: out,
  alias: { lib: path.join(repo, "src/app/lib"), "@reduxjs/toolkit": stub }, logLevel: "error" });
const { parse } = await import(pathToFileURL(out).href);

// pdf.js wants the optional native `canvas` package to draw pages. Reading text never draws, so an empty stand-in is enough.
import { existsSync, mkdirSync } from "node:fs";
const canvasDir = path.join(path.dirname(new URL(import.meta.url).pathname), "node_modules", "canvas");
if (!existsSync(canvasDir)) { mkdirSync(canvasDir, { recursive: true }); writeFileSync(path.join(canvasDir, "index.js"), "module.exports = {};"); writeFileSync(path.join(canvasDir, "package.json"), '{"name":"canvas","version":"0.0.0","main":"index.js"}'); }
const pdfjs = await import("pdfjs-dist/legacy/build/pdf.js");
const result = {};
for (const file of pdfs) {
  const doc = await pdfjs.getDocument({ data: new Uint8Array(readFileSync(file)), disableWorker: true }).promise;
  let items = [];
  for (let i = 1; i <= doc.numPages; i++) {
    const page = await doc.getPage(i);
    const content = await page.getTextContent();
    await page.getOperatorList();
    items = items.concat(content.items.map((it) => {
      const { str: text, dir: _d, transform, fontName: loaded, ...rest } = it;
      const font = page.commonObjs.get(loaded);
      return { ...rest, fontName: font.name, text: text.replace(/-­‐/g, "-"), x: transform[4], y: transform[5] };
    }));
  }
  result[path.basename(file)] = { pages: doc.numPages, ...parse(items) };
}
console.log(JSON.stringify(result, null, 1));
