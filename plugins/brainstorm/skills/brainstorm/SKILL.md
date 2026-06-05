---
name: brainstorm
description: "Visually present design/implementation options to the user and let them pick. Starts a local web server that streams an HTML page showing each option as a card with a live preview, pros/cons, and a recommended badge. Use when the user wants to compare alternatives (e.g. several button designs, layout variants, architecture choices) and make a weighed decision."
trigger: /brainstorm
---

# /brainstorm

Turn a decision into a visual side-by-side picker. You generate concrete options — each with a description, pros, cons, a recommendation, and (when visual) a live HTML/CSS preview — then a local server renders them as cards in the user's browser. The user clicks one, optionally leaves a note, and the choice streams back to you so you can act on it.

## When to use

- User wants to see several variants of a UI element (buttons, cards, navbars, color schemes, layouts).
- User is choosing between implementation approaches, libraries, or architectures and wants pros/cons laid out.
- Any "show me a few options and let me pick" moment.

## How it works

1. You build an `options.json` describing the choices.
2. You run `server.py` — it serves a single-page UI on `127.0.0.1`, opens the browser, and blocks until the user confirms.
3. The user's pick is written to `selection.json` and printed to stdout as `BRAINSTORM_SELECTED {...}`.
4. You read the selection and continue building with that choice.

The server is zero-dependency (Python 3 stdlib). Previews render in **sandboxed iframes**, so option HTML/CSS is isolated and safe.

## Steps

### 1. Generate options

Write a JSON file (e.g. `/tmp/brainstorm-options.json`). Schema:

```json
{
  "title": "Primary button — pick a style",
  "intro": "Four takes on the main CTA button. All accessible, all themeable.",
  "options": [
    {
      "id": "solid",
      "name": "Solid filled",
      "recommended": true,
      "description": "High-contrast filled button. Safest, most universally understood CTA.",
      "pros": ["Highest contrast / clear affordance", "Works on any background", "Best for conversion"],
      "cons": ["Less distinctive", "Can feel heavy in dense UIs"],
      "preview_html": "<button class='btn'>Get started</button>",
      "preview_css": ".btn{background:#2563eb;color:#fff;border:0;padding:12px 22px;border-radius:10px;font-weight:650;font-size:15px;cursor:pointer}.btn:hover{background:#1d4ed8}"
    },
    {
      "id": "outline",
      "name": "Outline / ghost",
      "description": "Bordered, transparent fill. Lighter visual weight.",
      "pros": ["Elegant, low-noise", "Great as a secondary action"],
      "cons": ["Lower contrast", "Weaker affordance for primary CTA"],
      "preview_html": "<button class='btn'>Get started</button>",
      "preview_css": ".btn{background:transparent;color:#2563eb;border:1.5px solid #2563eb;padding:12px 22px;border-radius:10px;font-weight:650;font-size:15px;cursor:pointer}.btn:hover{background:#2563eb12}"
    },
    {
      "id": "gradient",
      "name": "Gradient",
      "description": "Eye-catching gradient fill with subtle shadow.",
      "pros": ["Distinctive, modern", "Draws the eye"],
      "cons": ["Risk of looking dated", "Harder to keep accessible contrast"],
      "preview_html": "<button class='btn'>Get started</button>",
      "preview_css": ".btn{background:linear-gradient(135deg,#6d28d9,#2563eb);color:#fff;border:0;padding:12px 22px;border-radius:10px;font-weight:650;font-size:15px;cursor:pointer;box-shadow:0 6px 18px #2563eb55}"
    }
  ]
}
```

**Field reference**

| Field | Required | Notes |
|---|---|---|
| `title` | yes | Page heading. |
| `intro` | no | One-line context under the title. |
| `layout` | no | `"grid"` (default), `"fullscreen"`, or `"auto"`. See **Layouts** below. |
| `options[].id` | yes | Stable id returned in the selection. |
| `options[].name` | yes | Card title (also the tab label in fullscreen). |
| `options[].description` | no | Short paragraph. |
| `options[].pros` / `cons` | no | String arrays, rendered as colored lists. |
| `options[].recommended` | no | `true` shows a gold "Recommended" badge (a ★ on its tab in fullscreen). Mark exactly one. |
| `options[].fullscreen` | no | `true` on any option flips `"auto"` layout to fullscreen. |
| `options[].preview_html` | no | Rendered live in a sandboxed iframe. Omit for non-visual choices (the card still shows text + pros/cons). |
| `options[].preview_css` | no | Scoped to that option's iframe only. |

**Layouts**

- **`grid`** (default) — all options side-by-side as cards, each with a small preview. Best for small/self-contained items (buttons, badges, color swatches, copy variants) where comparing at a glance matters.
- **`fullscreen`** — one preview fills the viewport; overlay **tabs** at the top switch between options (←/→ arrow keys work too). A draggable info drawer (bottom-left) shows the description + pros/cons and collapses out of the way. Best for full-page or large designs (login pages, dashboards, landing pages) that need real estate to read.
- **`auto`** — picks fullscreen if any option sets `"fullscreen": true`, else grid.

A **Grid / Fullscreen toggle** always shows in the header, so the user can switch live regardless of the default. The selection (`selected` / current tab) is preserved across the switch.

For fullscreen designs, make `preview_html` a real full page that fills the frame (e.g. a wrapper with `min-height:100vh` or `height:100vh`), not a small fixed-height box centered in empty space.

Guidance for good options:
- Give **2–4** distinct options — enough to compare, not overwhelm.
- Make them genuinely different, not minor tweaks.
- Always mark exactly one `recommended` and say why in its description/pros.
- For UI work, make `preview_html` realistic (real text, real states). Keep CSS self-contained.
- Pick the layout by item size: small widgets → `grid`; full pages → set `"layout": "fullscreen"`.
- For placeholder brand/company/product names, use a neutral one like "Acme". Do **not** derive a brand from the user's email, account, or environment. Ask for the real name (or swap it in later) if it matters.

### 2. Run the server

`server.py` ships next to this `SKILL.md`. When this skill is loaded as a plugin, reference it via the plugin root:

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/skills/brainstorm/server.py" /tmp/brainstorm-options.json /tmp/brainstorm-selection.json
```

If `$CLAUDE_PLUGIN_ROOT` is unset (skill installed manually, not as a plugin), fall back to the file's own location, e.g. `~/.claude/skills/brainstorm/server.py`.

Run it as a **background** Bash command so you can keep working while the user looks. The server prints `BRAINSTORM_URL http://127.0.0.1:PORT/` immediately and auto-opens the browser. It blocks until the user confirms a choice.

Options:
- `--port N` — pin a port (default 8765; auto-falls-back if taken only when you pass `--port 0`).
- `--no-open` — don't auto-open the browser (just print the URL for the user to click).

### 3. Read the choice

When the user confirms, the server writes `selection.json` and exits:

```json
{ "id": "solid", "name": "Solid filled", "note": "love it, but make the radius smaller" }
```

Read that file (or the `BRAINSTORM_SELECTED` stdout line). Then:
- Confirm the pick back to the user.
- Honor any `note`.
- Proceed to implement the chosen option.

## Notes

- If the user closes the tab without choosing, the server keeps waiting — tell them they can reopen the printed URL, or stop the background job and ask in chat.
- Everything is local (`127.0.0.1`), nothing leaves the machine.
- You can call the skill repeatedly to iterate (e.g. round 2 with refined variants based on their note).
