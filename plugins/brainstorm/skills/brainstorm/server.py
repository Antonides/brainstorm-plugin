#!/usr/bin/env python3
"""Brainstorm visual option picker.

Reads an options JSON file, serves a single-page UI on localhost showing each
option as a card (description, pros, cons, recommended badge, live HTML preview),
waits for the user to pick one, writes the selection to an output file, and exits.

Usage:
    python3 server.py <options.json> <selection.json> [--port N] [--no-open]

The options.json schema is documented in SKILL.md.
"""

import json
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PAGE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__</title>
<style>
  :root {
    --bg: #0b0d12; --panel: #14171f; --panel-2: #1b1f2a; --line: #262b38;
    --text: #e7e9ee; --muted: #9aa3b2; --accent: #6ea8fe; --good: #4ade80;
    --bad: #f87171; --rec: #fbbf24; --shadow: 0 10px 30px rgba(0,0,0,.35);
  }
  @media (prefers-color-scheme: light) {
    :root {
      --bg: #f4f5f8; --panel: #ffffff; --panel-2: #f7f8fb; --line: #e3e6ee;
      --text: #161922; --muted: #5b6478; --accent: #2563eb; --good: #15803d;
      --bad: #dc2626; --rec: #b45309; --shadow: 0 8px 24px rgba(20,30,60,.10);
    }
  }
  * { box-sizing: border-box; }
  html, body { height: 100%; }
  body {
    margin: 0; background: var(--bg); color: var(--text);
    font: 15px/1.55 -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
  }
  header {
    padding: 28px 32px 18px; max-width: 1280px; margin: 0 auto;
    display: flex; align-items: flex-start; gap: 16px;
  }
  header .htext { flex: 1; min-width: 0; }
  header h1 { margin: 0 0 6px; font-size: 26px; letter-spacing: -.02em; }
  header p { margin: 0; color: var(--muted); max-width: 70ch; }
  .layout-toggle {
    display: inline-flex; flex: 0 0 auto; background: var(--panel); border: 1px solid var(--line);
    border-radius: 10px; overflow: hidden;
  }
  .layout-toggle button {
    appearance: none; cursor: pointer; font: inherit; font-size: 13px; font-weight: 600;
    border: 0; background: transparent; color: var(--muted); padding: 8px 12px;
    display: inline-flex; align-items: center; gap: 6px;
  }
  .layout-toggle button.on { background: var(--accent); color: #fff; }
  .layout-toggle button:not(.on):hover { color: var(--text); }
  .grid {
    display: grid; gap: 20px; padding: 12px 32px 40px; max-width: 1280px; margin: 0 auto;
    grid-template-columns: repeat(auto-fill, minmax(340px, 1fr));
  }
  .card {
    background: var(--panel); border: 1px solid var(--line); border-radius: 16px;
    overflow: hidden; display: flex; flex-direction: column; box-shadow: var(--shadow);
    transition: transform .12s ease, border-color .12s ease, box-shadow .12s ease;
  }
  .card:hover { transform: translateY(-2px); border-color: var(--accent); }
  .card.sel { border-color: var(--accent); box-shadow: 0 0 0 2px var(--accent), var(--shadow); }
  .preview {
    position: relative; background: var(--panel-2); border-bottom: 1px solid var(--line);
    min-height: 150px;
  }
  .preview iframe { width: 100%; height: 100%; min-height: 150px; border: 0; display: block; }
  .body { padding: 16px 18px; display: flex; flex-direction: column; gap: 12px; flex: 1; }
  .titlerow { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
  .name { font-size: 17px; font-weight: 650; letter-spacing: -.01em; }
  .badge {
    font-size: 11px; font-weight: 700; text-transform: uppercase; letter-spacing: .04em;
    padding: 2px 8px; border-radius: 999px; background: color-mix(in srgb, var(--rec) 18%, transparent);
    color: var(--rec); border: 1px solid color-mix(in srgb, var(--rec) 40%, transparent);
  }
  .desc { color: var(--muted); margin: 0; }
  .lists { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
  .lists h4 { margin: 0 0 4px; font-size: 12px; text-transform: uppercase; letter-spacing: .05em; color: var(--muted); }
  .lists ul { margin: 0; padding-left: 18px; }
  .lists li { margin: 2px 0; }
  .pros li::marker { color: var(--good); }
  .cons li::marker { color: var(--bad); }
  .pick {
    margin-top: auto; appearance: none; cursor: pointer; font: inherit; font-weight: 650;
    padding: 10px 14px; border-radius: 10px; border: 1px solid var(--line);
    background: var(--panel-2); color: var(--text); transition: background .12s, border-color .12s;
  }
  .pick:hover { border-color: var(--accent); }
  .card.sel .pick { background: var(--accent); color: #fff; border-color: var(--accent); }

  /* ---------- fullscreen layout ---------- */
  body.fs { overflow: hidden; }
  .fs-wrap { position: fixed; inset: 0; display: flex; flex-direction: column; background: var(--bg); }
  .fs-top {
    flex: 0 0 auto; padding: 12px 18px; border-bottom: 1px solid var(--line);
    background: color-mix(in srgb, var(--bg) 88%, transparent); backdrop-filter: blur(8px);
    display: flex; flex-direction: column; gap: 10px;
  }
  .fs-titlerow { display: flex; align-items: center; gap: 14px; }
  .fs-titlerow h1 { margin: 0; font-size: 18px; letter-spacing: -.01em; }
  .fs-titlerow .intro { color: var(--muted); font-size: 13px; flex: 1; min-width: 0;
    overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .fs-tabs { display: flex; gap: 8px; overflow-x: auto; padding-bottom: 2px; scrollbar-width: thin; }
  .fs-tab {
    appearance: none; cursor: pointer; font: inherit; font-size: 13px; font-weight: 600;
    white-space: nowrap; padding: 7px 14px; border-radius: 999px; border: 1px solid var(--line);
    background: var(--panel); color: var(--muted); display: inline-flex; align-items: center; gap: 7px;
    transition: background .12s, color .12s, border-color .12s;
  }
  .fs-tab:hover { color: var(--text); border-color: var(--accent); }
  .fs-tab.on { background: var(--accent); color: #fff; border-color: var(--accent); }
  .fs-tab .star { color: var(--rec); font-size: 12px; }
  .fs-tab.on .star { color: #fff; }
  .fs-stage { flex: 1; position: relative; background: var(--panel-2); min-height: 0; }
  .fs-stage iframe { position: absolute; inset: 0; width: 100%; height: 100%; border: 0; display: block; }
  .fs-info {
    position: absolute; left: 16px; bottom: 16px; width: min(380px, calc(100% - 32px));
    background: color-mix(in srgb, var(--panel) 94%, transparent); backdrop-filter: blur(10px);
    border: 1px solid var(--line); border-radius: 14px; box-shadow: var(--shadow);
    display: flex; flex-direction: column; overflow: hidden; max-height: calc(100% - 32px);
  }
  .fs-info .head {
    display: flex; align-items: center; gap: 8px; padding: 12px 14px; cursor: pointer;
    user-select: none;
  }
  .fs-info .head .name { font-weight: 650; font-size: 15px; flex: 1; }
  .fs-info .head .chev { color: var(--muted); transition: transform .15s; }
  .fs-info.collapsed .body-fs { display: none; }
  .fs-info.collapsed .head .chev { transform: rotate(-90deg); }
  .fs-info .body-fs {
    padding: 0 14px 14px; display: flex; flex-direction: column; gap: 12px;
    overflow-y: auto;
  }
  .fs-info .desc { color: var(--muted); margin: 0; font-size: 13.5px; }
  footer {
    position: sticky; bottom: 0; background: color-mix(in srgb, var(--bg) 86%, transparent);
    backdrop-filter: blur(8px); border-top: 1px solid var(--line);
    padding: 14px 32px; display: flex; gap: 14px; align-items: center; justify-content: flex-end;
  }
  footer .hint { margin-right: auto; color: var(--muted); font-size: 13px; }
  textarea {
    flex: 0 1 360px; background: var(--panel); color: var(--text); border: 1px solid var(--line);
    border-radius: 10px; padding: 8px 10px; font: inherit; resize: vertical; min-height: 38px;
  }
  .confirm {
    appearance: none; cursor: pointer; font: inherit; font-weight: 700; padding: 11px 22px;
    border-radius: 10px; border: 0; background: var(--accent); color: #fff;
  }
  .confirm:disabled { opacity: .45; cursor: not-allowed; }
  .done { text-align: center; padding: 80px 20px; }
  .done h2 { font-size: 28px; margin: 0 0 8px; }
  .done p { color: var(--muted); }
</style>
</head>
<body>
<div id="app"></div>
<script>
const DATA = __DATA__;
let selected = null;
let fsIndex = 0;

// layout: 'grid' | 'fullscreen'. DATA.layout may be 'grid'|'fullscreen'|'auto'(default).
function initialLayout() {
  const l = (DATA.layout || 'auto').toLowerCase();
  if (l === 'grid' || l === 'fullscreen') return l;
  // auto: if any option opts into fullscreen, use it.
  if ((DATA.options || []).some(o => o.fullscreen)) return 'fullscreen';
  return 'grid';
}
let layout = initialLayout();

function el(tag, attrs, ...kids) {
  const n = document.createElement(tag);
  for (const k in (attrs||{})) {
    if (k === 'class') n.className = attrs[k];
    else if (k === 'html') n.innerHTML = attrs[k];
    else n.setAttribute(k, attrs[k]);
  }
  for (const kid of kids) if (kid != null) n.append(kid);
  return n;
}

function previewDoc(o, full) {
  const css = o.preview_css || '';
  const html = o.preview_html || '';
  if (!html && !css) return null;
  const frame = full
    ? `html,body{margin:0;min-height:100vh;width:100%;display:block;
        font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;
        background:transparent;box-sizing:border-box}
       body>*{min-height:100vh}`
    : `html,body{margin:0;display:grid;place-items:center;min-height:150px;
        font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;
        background:transparent;padding:18px;box-sizing:border-box}`;
  return `<!doctype html><html><head><meta charset=utf-8>
    <style>
      ${frame}
      ${css}
    </style></head><body>${html}</body></html>`;
}

// shared pros/cons block builder
function prosCons(o) {
  if (!((o.pros && o.pros.length) || (o.cons && o.cons.length))) return null;
  const lists = el('div', { class: 'lists' });
  const pros = el('div', { class: 'pros' }, el('h4', {}, 'Pros'));
  const pul = el('ul', {});
  (o.pros || []).forEach(p => pul.append(el('li', {}, p)));
  pros.append(pul);
  const cons = el('div', { class: 'cons' }, el('h4', {}, 'Cons'));
  const cul = el('ul', {});
  (o.cons || []).forEach(p => cul.append(el('li', {}, p)));
  cons.append(cul);
  lists.append(pros, cons);
  return lists;
}

function card(o) {
  const c = el('div', { class: 'card', 'data-id': o.id });
  const doc = previewDoc(o);
  if (doc) {
    const wrap = el('div', { class: 'preview' });
    const f = el('iframe', { sandbox: '', loading: 'lazy', srcdoc: doc });
    wrap.append(f);
    c.append(wrap);
  }
  const body = el('div', { class: 'body' });
  const titlerow = el('div', { class: 'titlerow' },
    el('span', { class: 'name' }, o.name || o.id));
  if (o.recommended) titlerow.append(el('span', { class: 'badge' }, 'Recommended'));
  body.append(titlerow);
  if (o.description) body.append(el('p', { class: 'desc' }, o.description));

  const lists = prosCons(o);
  if (lists) body.append(lists);

  const btn = el('button', { class: 'pick' }, 'Select');
  btn.onclick = () => select(o.id);
  body.append(btn);
  c.append(body);
  c.onclick = (e) => { if (e.target.tagName !== 'BUTTON') select(o.id); };
  return c;
}

function select(id) {
  selected = id;
  document.querySelectorAll('.card').forEach(c =>
    c.classList.toggle('sel', c.dataset.id === id));
  const cb = document.getElementById('confirm');
  if (cb) cb.disabled = false;
}

function setLayout(l) {
  if (l === layout) return;
  layout = l;
  render();
}

function layoutToggle() {
  const wrap = el('div', { class: 'layout-toggle' });
  const g = el('button', { class: layout === 'grid' ? 'on' : '' }, '▦ Grid');
  const f = el('button', { class: layout === 'fullscreen' ? 'on' : '' }, '⛶ Fullscreen');
  g.onclick = () => setLayout('grid');
  f.onclick = () => setLayout('fullscreen');
  wrap.append(g, f);
  return wrap;
}

// ---------- grid layout ----------
function renderGrid() {
  const app = document.getElementById('app');
  app.innerHTML = '';
  document.body.classList.remove('fs');
  const head = el('header', {},
    el('div', { class: 'htext' },
      el('h1', {}, DATA.title || 'Brainstorm'),
      DATA.intro ? el('p', {}, DATA.intro) : null),
    layoutToggle());
  const grid = el('div', { class: 'grid' });
  (DATA.options || []).forEach(o => grid.append(card(o)));
  const foot = el('footer', {},
    el('span', { class: 'hint' }, 'Click a card to select, add an optional note, then confirm.'),
    el('textarea', { id: 'note', placeholder: 'Optional note for Claude…' }));
  const confirm = el('button', { class: 'confirm', id: 'confirm', disabled: '' }, 'Confirm choice');
  confirm.onclick = submit;
  foot.append(confirm);
  app.append(head, grid, foot);
  if (selected) select(selected);  // re-applies .sel + enables confirm
}

// ---------- fullscreen layout ----------
function showFsOption(i) {
  const opts = DATA.options || [];
  if (i < 0 || i >= opts.length) return;
  fsIndex = i;
  const o = opts[i];
  selected = o.id; // viewing == candidate in fullscreen
  // tabs
  document.querySelectorAll('.fs-tab').forEach((t, j) => t.classList.toggle('on', j === i));
  // stage iframe
  const stage = document.getElementById('fs-stage');
  stage.innerHTML = '';
  const doc = previewDoc(o, true);
  if (doc) stage.append(el('iframe', { sandbox: '', srcdoc: doc }));
  // info panel
  const info = document.getElementById('fs-info');
  info.querySelector('.name').textContent = o.name || o.id;
  let badge = info.querySelector('.badge');
  if (o.recommended && !badge) {
    badge = el('span', { class: 'badge' }, 'Recommended');
    info.querySelector('.head .name').after(badge);
  } else if (!o.recommended && badge) { badge.remove(); }
  const bodyFs = info.querySelector('.body-fs');
  bodyFs.innerHTML = '';
  if (o.description) bodyFs.append(el('p', { class: 'desc' }, o.description));
  const lists = prosCons(o);
  if (lists) bodyFs.append(lists);
  const cb = document.getElementById('confirm');
  if (cb) cb.disabled = false;
}

function renderFullscreen() {
  const app = document.getElementById('app');
  app.innerHTML = '';
  document.body.classList.add('fs');
  const opts = DATA.options || [];

  const tabs = el('div', { class: 'fs-tabs' });
  opts.forEach((o, i) => {
    const t = el('button', { class: 'fs-tab' },
      o.recommended ? el('span', { class: 'star' }, '★') : null,
      o.name || o.id);
    t.onclick = () => showFsOption(i);
    tabs.append(t);
  });

  const top = el('div', { class: 'fs-top' },
    el('div', { class: 'fs-titlerow' },
      el('h1', {}, DATA.title || 'Brainstorm'),
      DATA.intro ? el('span', { class: 'intro' }, DATA.intro) : null,
      layoutToggle()),
    tabs);

  const stage = el('div', { class: 'fs-stage', id: 'fs-stage' });

  const infoHead = el('div', { class: 'head' },
    el('span', { class: 'name' }, ''),
    el('span', { class: 'chev' }, '▾'));
  const info = el('div', { class: 'fs-info', id: 'fs-info' },
    infoHead,
    el('div', { class: 'body-fs' }));
  infoHead.onclick = () => info.classList.toggle('collapsed');
  stage.append(info);

  const foot = el('footer', {},
    el('span', { class: 'hint' }, 'Switch tabs to preview each option full-size, add an optional note, then confirm.'),
    el('textarea', { id: 'note', placeholder: 'Optional note for Claude…' }));
  const confirm = el('button', { class: 'confirm', id: 'confirm', disabled: '' }, 'Confirm choice');
  confirm.onclick = submit;
  foot.append(confirm);

  app.append(el('div', { class: 'fs-wrap' }, top, stage, foot));

  // pick the currently-selected option, else the recommended one, else first
  let start = opts.findIndex(o => o.id === selected);
  if (start < 0) start = opts.findIndex(o => o.recommended);
  if (start < 0) start = 0;
  showFsOption(start);

  // arrow-key navigation between previews
  document.onkeydown = (e) => {
    if (e.key === 'ArrowRight') showFsOption((fsIndex + 1) % opts.length);
    else if (e.key === 'ArrowLeft') showFsOption((fsIndex - 1 + opts.length) % opts.length);
  };
}

function render() {
  document.onkeydown = null;
  if (layout === 'fullscreen') renderFullscreen();
  else renderGrid();
}

async function submit() {
  if (!selected) return;
  const note = document.getElementById('note').value || '';
  const chosen = (DATA.options || []).find(o => o.id === selected) || {};
  try {
    await fetch('/select', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ id: selected, name: chosen.name || selected, note })
    });
  } catch (e) {}
  const app = document.getElementById('app');
  app.innerHTML = '';
  app.append(el('div', { class: 'done' },
    el('h2', {}, '✓ Choice sent'),
    el('p', {}, 'Selected: ' + (chosen.name || selected) + '. You can close this tab and return to Claude.')));
}

render();
</script>
</body>
</html>
"""


def build_page(data):
    title = data.get("title", "Brainstorm")
    return (PAGE
            .replace("__TITLE__", title.replace("<", "&lt;"))
            .replace("__DATA__", json.dumps(data)))


def main():
    args = [a for a in sys.argv[1:]]
    port = 8765
    auto_open = True
    if "--no-open" in args:
        auto_open = False
        args.remove("--no-open")
    if "--port" in args:
        i = args.index("--port")
        port = int(args[i + 1])
        del args[i:i + 2]
    if len(args) < 2:
        print("usage: server.py <options.json> <selection.json> [--port N] [--no-open]", file=sys.stderr)
        sys.exit(2)

    options_path, selection_path = args[0], args[1]
    with open(options_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    page = build_page(data).encode("utf-8")

    done = threading.Event()
    result = {}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            if self.path in ("/", "/index.html"):
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(page)))
                self.end_headers()
                self.wfile.write(page)
            else:
                self.send_response(404)
                self.end_headers()

        def do_POST(self):
            if self.path == "/select":
                length = int(self.headers.get("Content-Length", 0))
                body = self.rfile.read(length)
                try:
                    result.update(json.loads(body))
                except Exception:
                    result["raw"] = body.decode("utf-8", "replace")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(b'{"ok":true}')
                done.set()
            else:
                self.send_response(404)
                self.end_headers()

    httpd = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    actual_port = httpd.server_address[1]
    url = f"http://127.0.0.1:{actual_port}/"
    print(f"BRAINSTORM_URL {url}", flush=True)

    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    if auto_open:
        try:
            webbrowser.open(url)
        except Exception:
            pass

    try:
        done.wait()
    except KeyboardInterrupt:
        pass
    finally:
        with open(selection_path, "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2)
        httpd.shutdown()
    print(f"BRAINSTORM_SELECTED {json.dumps(result)}", flush=True)


if __name__ == "__main__":
    main()
