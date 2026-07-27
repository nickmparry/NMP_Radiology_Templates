#!/usr/bin/env python3
"""Bake templates/ + app/config.json into one self-contained docs/index.html.

The output has zero network calls and zero external files - every
template's text is embedded directly in the page. That means it works by
double-clicking it in any browser, on any computer, fully offline (USB
stick, locked-down machine, no terminal needed) - and it's also what
GitHub Pages serves when this repo is pushed.

Run this locally whenever you add or edit templates:
    python3 build.py

A GitHub Action (.github/workflows/build.yml) also runs this
automatically on every push, as a safety net for edits made directly on
GitHub's web site.
"""
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent
TEMPLATES_DIR = ROOT / "templates"
CONFIG_PATH = ROOT / "app" / "config.json"
OUT_PATH = ROOT / "docs" / "index.html"

SKIP_STEMS = {"00_Study_List", "Study_List"}


def humanize(name: str) -> str:
    parts = name.split("_", 1)
    stem = parts[1] if len(parts) > 1 and parts[0].isdigit() else name
    return stem.replace("_", " ").strip()


def collect_files():
    """Return {relative_path: text_content} for every real template."""
    files = {}
    for p in sorted(TEMPLATES_DIR.rglob("*.md")):
        if p.stem in SKIP_STEMS:
            continue
        rel = p.relative_to(TEMPLATES_DIR).as_posix()
        text = p.read_text(encoding="utf-8")
        # belt-and-suspenders: strip stray markdown bold/heading markers so
        # nothing shows up as literal "**" or "#" once pasted into a report
        text = text.replace("**", "")
        text = re.sub(r"(?m)^#+[ \t]*", "", text)
        files[rel] = text
    return files


def load_config():
    if CONFIG_PATH.exists():
        return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    return {"pinned": [], "columns": [], "categoryColors": {}}


PAGE_TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>Reporting templates</title>
<style>
  :root {
    --bg: #14161a;
    --card: #1c1f24;
    --border: #2a2e35;
    --border-strong: #3a3f47;
    --text: #e8e6e1;
    --text-secondary: #a8a49a;
    --text-muted: #6f6b62;
    --accent: #6ea8fe;
    --accent-bg: #17233a;
    --radius: 8px;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0;
    padding: 24px 16px 60px;
    background: var(--bg);
    color: var(--text);
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
    font-size: 14px;
  }
  .wrap { max-width: 720px; margin: 0 auto; }

  .pinned-row {
    display: grid;
    grid-template-columns: repeat(5, minmax(0, 1fr));
    gap: 8px;
    margin-bottom: 12px;
  }
  .pinned-btn {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 2px;
    padding: 10px 4px;
    background: var(--card);
    border: 0.5px solid var(--border-strong);
    border-radius: var(--radius);
    font-size: 12px;
    font-weight: 500;
    color: var(--text);
    cursor: pointer;
    text-align: center;
    line-height: 1.3;
  }
  .pinned-btn:hover { background: var(--accent-bg); border-color: var(--accent); }
  .pinned-btn:active { transform: scale(0.98); }

  .search-wrap {
    display: flex;
    align-items: center;
    gap: 8px;
    border: 0.5px solid var(--border-strong);
    border-radius: var(--radius);
    padding: 0 10px;
    height: 38px;
    background: var(--card);
    margin-bottom: 12px;
  }
  .search-wrap input {
    border: none;
    outline: none;
    background: transparent;
    font-size: 14px;
    flex: 1;
    color: var(--text);
    font-family: inherit;
  }
  .search-icon, .clear-btn { color: var(--text-muted); font-size: 13px; cursor: default; }
  .clear-btn { cursor: pointer; }
  .clear-btn:hover { color: var(--text); }

  .columns-grid {
    display: grid;
    grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
    gap: 12px;
    margin-bottom: 12px;
  }
  .box {
    background: var(--card);
    border: 0.5px solid var(--border);
    border-radius: 12px;
    padding: 8px 10px;
  }
  .box-full { grid-column: 1 / -1; }

  .row {
    display: flex;
    align-items: center;
    gap: 6px;
    padding: 7px 4px;
    border-radius: 6px;
    cursor: pointer;
    user-select: none;
  }
  .row:hover { background: var(--accent-bg); }
  .row .chev {
    width: 12px;
    font-size: 11px;
    color: var(--text-muted);
    transition: transform 0.1s ease;
    flex-shrink: 0;
  }
  .row.expanded > .chev { transform: rotate(90deg); }
  .row .badge {
    font-size: 10px;
    font-weight: 600;
    padding: 2px 6px;
    border-radius: 4px;
    flex-shrink: 0;
  }
  .row .name { flex: 1; }
  .row .copy-hint { font-size: 11px; color: var(--text-muted); opacity: 0; }
  .row:hover .copy-hint { opacity: 1; }
  .children { margin-left: 10px; border-left: 0.5px solid var(--border); padding-left: 8px; display: none; }
  .children.open { display: block; }
  .children.two-col.open {
    display: grid;
    grid-template-columns: 1fr 1fr;
    column-gap: 12px;
  }

  .cat-amber  { background: #3a2c0f; color: #f5c76b; }
  .cat-blue   { background: #12233a; color: #7db2f0; }
  .cat-green  { background: #1c2f12; color: #9bd66b; }
  .cat-red    { background: #3a1414; color: #f08080; }
  .cat-purple { background: #251d3a; color: #c3aef0; }
  .cat-gray   { background: #24262a; color: #b9b6ae; }

  #results { display: none; }
  #results.show { display: block; }
  .columns-wrap.hidden { display: none; }
  .results-count { font-size: 12px; color: var(--text-muted); margin: 4px 4px 8px; display: flex; justify-content: space-between; }

  #toast {
    position: fixed;
    left: 50%;
    bottom: 24px;
    transform: translateX(-50%) translateY(8px);
    background: #3a3f47;
    color: #f5f4f2;
    padding: 8px 16px;
    border-radius: 6px;
    font-size: 13px;
    opacity: 0;
    pointer-events: none;
    transition: opacity 0.15s ease, transform 0.15s ease;
  }
  #toast.show { opacity: 1; transform: translateX(-50%) translateY(0); }

  .empty { padding: 16px 4px; color: var(--text-muted); font-size: 13px; }

  .last-copied {
    margin-top: 12px;
  }
  .last-copied-header {
    display: flex;
    align-items: baseline;
    gap: 8px;
    margin-bottom: 8px;
  }
  .last-copied-label {
    font-size: 11px;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.03em;
    color: var(--text-muted);
    flex-shrink: 0;
  }
  .last-copied-value {
    font-size: 13px;
    color: var(--text-secondary);
  }
  .last-copied-text {
    margin: 0;
    max-height: 200px;
    overflow-y: auto;
    white-space: pre-wrap;
    word-break: break-word;
    font-family: inherit;
    font-size: 12px;
    line-height: 1.5;
    color: var(--text-secondary);
    background: var(--bg);
    border: 0.5px solid var(--border);
    border-radius: 6px;
    padding: 8px 10px;
  }
</style>
</head>
<body>
<div class="wrap">

  <div class="pinned-row" id="pinnedRow"></div>

  <div class="search-wrap">
    <span class="search-icon">&#9906;</span>
    <input id="search" type="text" placeholder="Search templates…" autocomplete="off" />
    <span class="clear-btn" id="clearBtn" title="Clear">&times;</span>
  </div>

  <div class="results-count" id="resultsCount" style="display:none;"></div>
  <div id="results"></div>

  <div class="columns-wrap" id="columnsWrap">
    <div class="columns-grid">
      <div class="box" id="boxLeft"></div>
      <div class="box" id="boxRight"></div>
    </div>
    <div class="box box-full" id="boxBottom"></div>
    <div class="box box-full last-copied" id="lastCopiedBox">
      <div class="last-copied-header">
        <span class="last-copied-label">Last copied</span>
        <span class="last-copied-value" id="lastCopiedValue">—</span>
      </div>
      <pre class="last-copied-text" id="lastCopiedText"></pre>
    </div>
  </div>

</div>

<div id="toast"></div>

<script>
// Everything the app needs is embedded below - no network calls, no
// server, works offline. Regenerated by build.py whenever templates change.
const DATA = __DATA_JSON__;

const TEMPLATES_PREFIX = "templates/";
const EXPANDED_KEY = "templatesApp.expanded";

const CONFIG = DATA.config || { pinned: [], columns: [], categoryColors: {} };
let FLAT = [];
let TREE_BY_TOP = {};
let expandedSet = new Set();

function humanize(name) {
  const parts = name.split("_");
  if (parts.length > 1 && /^\\d+$/.test(parts[0])) parts.shift();
  return parts.join(" ").replace(/\\.md$/i, "");
}

function loadExpanded() {
  try {
    const raw = localStorage.getItem(EXPANDED_KEY);
    if (raw) expandedSet = new Set(JSON.parse(raw));
  } catch (e) { /* ignore */ }
}
function saveExpanded() {
  try { localStorage.setItem(EXPANDED_KEY, JSON.stringify([...expandedSet])); } catch (e) { /* ignore */ }
}

function showToast(msg) {
  const t = document.getElementById("toast");
  t.textContent = msg;
  t.classList.add("show");
  clearTimeout(showToast._timer);
  showToast._timer = setTimeout(() => t.classList.remove("show"), 1600);
}

function setLastCopied(label, text) {
  const nameEl = document.getElementById("lastCopiedValue");
  if (nameEl) nameEl.textContent = label;
  const textEl = document.getElementById("lastCopiedText");
  if (textEl) textEl.textContent = text;
}

async function copyTemplate(path, label) {
  try {
    const text = DATA.files[path];
    if (text === undefined) throw new Error("not found");
    await navigator.clipboard.writeText(text);
    showToast(`Copied: ${label}`);
    setLastCopied(label, text);
    collapseAll();
  } catch (e) {
    showToast(`Couldn't copy ${label}`);
  }
}

function collapseAll() {
  expandedSet.clear();
  saveExpanded();
  renderColumns();
}

function catClass(top) {
  const color = CONFIG.categoryColors[top] || "gray";
  return `cat-${color}`;
}

function buildTree(paths) {
  const root = {};
  for (const rel of paths) {
    const segments = rel.split("/");
    const fileName = segments[segments.length - 1];

    let node = root;
    let pathSoFar = "";
    for (let i = 0; i < segments.length - 1; i++) {
      const seg = segments[i];
      pathSoFar = pathSoFar ? `${pathSoFar}/${seg}` : seg;
      node.children = node.children || {};
      if (!node.children[seg]) {
        node.children[seg] = { type: "folder", name: humanize(seg), path: pathSoFar, children: {} };
      }
      node = node.children[seg];
    }
    node.children = node.children || {};
    node.children[fileName] = { type: "file", name: humanize(fileName), path: rel };
  }
  return root.children || {};
}

function childrenAsSortedArray(childrenObj) {
  return Object.values(childrenObj).sort((a, b) => {
    if (a.type !== b.type) return a.type === "folder" ? -1 : 1;
    return a.name.localeCompare(b.name);
  });
}

function flattenFiles(node, top, out) {
  if (node.type === "file") {
    out.push({ name: node.name, path: node.path, category: top });
    return;
  }
  const kids = node.children ? Object.values(node.children) : [];
  for (const k of kids) flattenFiles(k, top, out);
}

function renderRow(node, top, depth) {
  const row = document.createElement("div");
  row.className = "row";

  if (node.type === "folder") {
    const isOpen = expandedSet.has(node.path);
    row.innerHTML = `<span class="chev">&#9656;</span><span class="name">${node.name}</span>`;
    if (isOpen) row.classList.add("expanded");

    const childWrap = document.createElement("div");
    childWrap.className = "children" + (isOpen ? " open" : "");
    const kids = childrenAsSortedArray(node.children || {});
    for (const kid of kids) {
      childWrap.appendChild(renderRow(kid, top, depth + 1));
    }

    row.addEventListener("click", () => {
      const nowOpen = childWrap.classList.toggle("open");
      row.classList.toggle("expanded", nowOpen);
      if (nowOpen) expandedSet.add(node.path); else expandedSet.delete(node.path);
      saveExpanded();
    });

    const wrapper = document.createElement("div");
    wrapper.appendChild(row);
    wrapper.appendChild(childWrap);
    return wrapper;
  } else {
    row.innerHTML = `
      <span class="chev"></span>
      <span class="badge ${catClass(top)}">${top}</span>
      <span class="name">${node.name}</span>
      <span class="copy-hint">click to copy</span>
    `;
    row.addEventListener("click", () => copyTemplate(node.path, node.name));
    return row;
  }
}

function renderBox(containerId, topNames) {
  const el = document.getElementById(containerId);
  el.innerHTML = "";
  for (const top of topNames) {
    const node = TREE_BY_TOP[top];
    if (!node) continue;
    const header = document.createElement("div");
    header.className = "row";
    const isOpen = expandedSet.has(top);
    if (isOpen) header.classList.add("expanded");
    header.innerHTML = `<span class="chev">&#9656;</span><span class="badge ${catClass(top)}">${top}</span><span class="name" style="font-weight:500;">${node.name}</span>`;

    const isTwoCol = (CONFIG.twoColumnFolders || []).includes(top);
    const childWrap = document.createElement("div");
    childWrap.className = "children" + (isTwoCol ? " two-col" : "") + (isOpen ? " open" : "");
    const kids = childrenAsSortedArray(node.children || {});
    for (const kid of kids) childWrap.appendChild(renderRow(kid, top, 1));

    header.addEventListener("click", () => {
      const nowOpen = childWrap.classList.toggle("open");
      header.classList.toggle("expanded", nowOpen);
      if (nowOpen) expandedSet.add(top); else expandedSet.delete(top);
      saveExpanded();
    });

    el.appendChild(header);
    el.appendChild(childWrap);
  }
}

function renderPinned() {
  const el = document.getElementById("pinnedRow");
  el.innerHTML = "";
  for (const p of (CONFIG.pinned || [])) {
    const btn = document.createElement("div");
    btn.className = "pinned-btn";
    btn.textContent = p.label;
    btn.addEventListener("click", () => copyTemplate(p.path, p.label));
    el.appendChild(btn);
  }
}

function renderColumns() {
  for (const col of (CONFIG.columns || [])) {
    const id = col.box === "left" ? "boxLeft" : col.box === "right" ? "boxRight" : "boxBottom";
    renderBox(id, col.folders);
  }
}

function runSearch(query) {
  const resultsEl = document.getElementById("results");
  const countEl = document.getElementById("resultsCount");
  const columnsWrap = document.getElementById("columnsWrap");

  const q = query.trim().toLowerCase();
  if (!q) {
    resultsEl.classList.remove("show");
    countEl.style.display = "none";
    columnsWrap.classList.remove("hidden");
    return;
  }
  columnsWrap.classList.add("hidden");
  resultsEl.classList.add("show");
  countEl.style.display = "flex";

  const starts = [];
  const contains = [];
  for (const item of FLAT) {
    const lower = item.name.toLowerCase();
    if (lower.startsWith(q)) starts.push(item);
    else if (lower.includes(q)) contains.push(item);
  }
  starts.sort((a, b) => a.name.localeCompare(b.name));
  contains.sort((a, b) => a.name.localeCompare(b.name));
  const matches = [...starts, ...contains].slice(0, 40);

  resultsEl.innerHTML = "";
  if (matches.length === 0) {
    resultsEl.innerHTML = `<div class="empty">No templates match "${query}".</div>`;
  } else {
    for (const item of matches) {
      const row = document.createElement("div");
      row.className = "row";
      row.innerHTML = `
        <span class="chev"></span>
        <span class="badge ${catClass(item.category)}">${item.category}</span>
        <span class="name">${item.name}</span>
        <span class="copy-hint">click to copy</span>
      `;
      row.addEventListener("click", () => copyTemplate(item.path, item.name));
      resultsEl.appendChild(row);
    }
  }
  countEl.innerHTML = `<span>${matches.length === 40 ? "40+" : matches.length} match${matches.length === 1 ? "" : "es"}</span><span>${FLAT.length} total</span>`;
}

function init() {
  loadExpanded();
  document.getElementById("search").focus();

  const built = buildTree(Object.keys(DATA.files || {}));
  TREE_BY_TOP = built;

  FLAT = [];
  for (const [top, node] of Object.entries(built)) {
    flattenFiles(node, top, FLAT);
  }

  renderPinned();
  renderColumns();
}

document.getElementById("search").addEventListener("input", (e) => runSearch(e.target.value));
document.getElementById("clearBtn").addEventListener("click", () => {
  const input = document.getElementById("search");
  input.value = "";
  runSearch("");
  input.focus();
});
document.getElementById("search").addEventListener("keydown", (e) => {
  if (e.key === "Enter") {
    const first = document.querySelector("#results .row");
    if (first) first.click();
  }
  if (e.key === "Escape") {
    document.getElementById("clearBtn").click();
  }
});

init();
</script>
</body>
</html>
"""


def main():
    files = collect_files()
    config = load_config()
    data = {"config": config, "files": files}

    html = PAGE_TEMPLATE.replace("__DATA_JSON__", json.dumps(data))

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(html, encoding="utf-8")
    print(f"Built {OUT_PATH} from {len(files)} templates.")


if __name__ == "__main__":
    main()
