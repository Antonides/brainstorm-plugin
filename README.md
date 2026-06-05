# brainstorm — Claude Code plugin

A Claude Code plugin that turns a decision into a **visual side-by-side picker**. Claude generates concrete options — each with a description, pros, cons, a recommendation, and (when visual) a live HTML/CSS preview — then a local server renders them in your browser. You click one, optionally leave a note, and the choice streams back to Claude.

Zero dependencies (pure Python 3 stdlib). Previews render in **sandboxed iframes**. Everything stays on `127.0.0.1`.

This repo is **both a plugin marketplace and the plugin itself**.

## Install

```
/plugin marketplace add Antonides/brainstorm-plugin
/plugin install brainstorm@antonides-tools
```

Then use it:

```
/brainstorm:brainstorm 3 login page styles
```

(Update later with `/plugin marketplace update antonides-tools`.)

## What it does

- **Grid layout** — all options as cards with small previews, side by side. Best for small items (buttons, color swatches, copy variants).
- **Fullscreen layout** — one preview fills the viewport; overlay tabs (and ←/→ keys) switch between options; a collapsible drawer shows pros/cons. Best for full pages (login screens, dashboards, landing pages).
- A **Grid / Fullscreen toggle** is always in the header to switch live.

See [`plugins/brainstorm/skills/brainstorm/SKILL.md`](./plugins/brainstorm/skills/brainstorm/SKILL.md) for the full `options.json` schema.

## Repo layout

```
brainstorm-plugin/
├── .claude-plugin/
│   └── marketplace.json
└── plugins/
    └── brainstorm/
        ├── .claude-plugin/
        │   └── plugin.json
        └── skills/
            └── brainstorm/
                ├── SKILL.md
                └── server.py
```

## Develop / test locally

```bash
git clone https://github.com/Antonides/brainstorm-plugin
# in Claude Code:
/plugin marketplace add ./brainstorm-plugin
/plugin install brainstorm@antonides-tools
```

Validate before publishing:

```bash
claude plugin validate ./brainstorm-plugin
```

## License

MIT
