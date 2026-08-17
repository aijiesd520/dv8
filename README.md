# dv8

**Browser environment parity toolkit.**

dv8 captures a real Chrome profile over the Chrome DevTools Protocol (CDP) and turns it into a JSON profile plus a JavaScript sandbox patch. Use it to align a V8 sandbox (`window` / `navigator` / `screen` / Canvas / WebGL / fonts / voices) with a machine you actually control.

This repository is **research and environment-alignment only**.

- It does **not** solve CAPTCHAs.
- It does **not** talk to any third-party site.
- It does **not** include a JavaScript VM, a proof engine, or any site-specific protocol.
- Example numbers in this repo are **sanitized placeholders**. Capture your own machine before using a profile in a sandbox.

The third-party V8 host (for example [iv8](https://github.com/HanZzzzz000/iv8)) is **not** vendored here. Install it yourself if you need a JS context.

Repository: [https://github.com/aijiesd520/dv8](https://github.com/aijiesd520/dv8)

## Why this exists

Sandbox stubs that return a constant PNG, `measureText` width `length * 7`, or a GPU string that does not match canvas pixels are easy to detect. The useful part of alignment is:

1. Read values from a **real** Chrome tab.
2. Keep **one machine = one profile**. Do not mix a GPU name from machine A with canvas hashes from machine B.
3. Replay that snapshot in the sandbox. Local parity is not the same as a server trust score.

Instance-level hooks on `document.createElement('canvas')` matter more than `HTMLCanvasElement.prototype` hooks. Many sandboxes install methods on the instance; prototype instrumentation never fires.

## Layout

```
dv8/
├── README.md
├── LICENSE
├── requirements.txt
├── pyproject.toml
├── dv8/
│   ├── __init__.py
│   ├── cdp.py             # tiny CDP helper (Chrome --remote-debugging-port=9222)
│   ├── capture.py         # navigator / screen / WebGL / canvas / fonts / voices
│   ├── generate.py        # profile JSON -> sandbox patch JS
│   └── templates/
│       └── sandbox_patch.js.tpl
├── examples/
│   └── example-profile.json   # sanitized, not a real device
└── docs/
    └── NOTES.md
```

## Requirements

- Python 3.10+
- Chrome (or Chromium) started with remote debugging:

```bash
chrome --remote-debugging-port=9222 --user-data-dir=%TEMP%\dv8-chrome
```

- `websocket-client` (see `requirements.txt`)

## Install

```bash
git clone https://github.com/aijiesd520/dv8.git
cd dv8
pip install -r requirements.txt
```

From the repo root (so `dv8` is importable):

```bash
set PYTHONPATH=.
```

## Usage

Capture the attached Chrome tab:

```bash
python -m dv8.capture --out my-profile.json
```

Generate a sandbox patch from that profile:

```bash
python -m dv8.generate --profile my-profile.json --out sandbox_patch.js
```

Eval `sandbox_patch.js` **after** the sandbox builds its default `window`, and **before** you load the target script.

Programmatic:

```python
from dv8.capture import capture_profile
from dv8.generate import generate_patch

profile = capture_profile()
js = generate_patch(profile)
open("sandbox_patch.js", "w", encoding="utf-8").write(js)
```

## What is captured

| Group | Examples |
| --- | --- |
| Navigator | UA, platform, languages, `hardwareConcurrency`, `deviceMemory`, plugins, `userAgentData` |
| Screen / window | width, height, avail*, `devicePixelRatio`, inner/outer size |
| WebGL | `UNMASKED_VENDOR` / `UNMASKED_RENDERER`, `VERSION`, `MAX_*`, extension list |
| Canvas | `toDataURL` for a few fixed draws, `getImageData` pixels, `measureText` widths |
| Other | `speechSynthesis.getVoices()`, `Intl` resolved options, `performance.memory` |

GPU name, WebGL limits, extension order, and canvas pixels **must stay in the same profile**. Changing only the renderer string makes the snapshot less consistent, not more.

## License

MIT. See [LICENSE](LICENSE).
