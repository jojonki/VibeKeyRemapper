# vibekey

Minimal key remapper for the **Ulanzi Vibe Key (AU05)**. Writes the mapping into the device, so nothing has to keep running on the PC. Works on macOS and Windows (via hidapi).

> **Unofficial.** Not affiliated with or endorsed by Ulanzi. Use at your own risk; no warranty.

![Vibe Key Remapper web UI](docs/screenshot.png)

## Web UI (recommended)

Open `web/index.html` in **Chrome or Edge** (WebHID), click **Connect**, pick the AU05 receiver, edit, then **Write to device**.
Click a part of the device picture or a slot, then press the real keys or pick them from the panel (modifiers + one key, up to 4 keys).

## CLI

```sh
uv run vibekey dump                # show current mapping
uv run vibekey set key1 ctrl+c     # key 1 -> Ctrl+C
uv run vibekey set press cmd+shift+4   # up to 4 keys incl. modifiers
uv run vibekey clear key3
uv run vibekey apply keymap.json   # {"key1": "ctrl+c", "right": "volup"}
uv run vibekey keys                # list key names
```

Or `pip install .` and run `vibekey ...`.

Controls (top to bottom): dial `right` / `left` / `press`, then `key1` `key2` `key3`.

Factory default: press=ctrl+n, key1=f3, key2=enter, key3=backspace, right/left=scroll.

Protocol notes: [PROTOCOL.md](PROTOCOL.md)
