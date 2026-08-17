"""Turn a captured profile JSON into a sandbox patch script."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

_TPL = Path(__file__).resolve().parent / "templates" / "sandbox_patch.js.tpl"


def _js(value: object) -> str:
    return json.dumps(value, ensure_ascii=False)


def generate_patch(profile: dict) -> str:
    """Return JavaScript that overlays captured values onto an existing window."""
    tpl = _TPL.read_text(encoding="utf-8")
    nav = profile.get("navigator") or {}
    scr = profile.get("screen") or {}
    win = profile.get("window") or {}
    webgl = profile.get("webgl") or {}
    webgl2 = profile.get("webgl2") or {}
    canvas = profile.get("canvas") or {}
    fonts = profile.get("fonts") or {}
    voices = profile.get("voices") or []
    intl = profile.get("intl") or {}
    memory = profile.get("memory")

    samples = canvas.get("samples") or []
    png_by_size = {}
    for s in samples:
        if isinstance(s, dict) and s.get("toDataURL"):
            png_by_size[f"{s.get('width')}x{s.get('height')}"] = s["toDataURL"]

    return (
        tpl.replace("__NAV__", _js(nav))
        .replace("__SCREEN__", _js(scr))
        .replace("__WINDOW__", _js(win))
        .replace("__WEBGL__", _js(webgl))
        .replace("__WEBGL2__", _js(webgl2))
        .replace("__PNG_MAP__", _js(png_by_size))
        .replace("__GID__", _js(canvas.get("getImageData2x2") or [0, 0, 0, 255, 255, 255, 255, 255, 0, 0, 0, 255, 255, 255, 255, 255]))
        .replace("__FONTS__", _js(fonts))
        .replace("__VOICES__", _js(voices))
        .replace("__INTL__", _js(intl))
        .replace("__MEMORY__", _js(memory))
    )


def main() -> int:
    ap = argparse.ArgumentParser(description="Generate a sandbox patch from a dv8 profile JSON.")
    ap.add_argument("--profile", required=True, help="Profile JSON from python -m dv8.capture")
    ap.add_argument("--out", default="sandbox_patch.js", help="Output JavaScript path")
    args = ap.parse_args()
    profile = json.loads(Path(args.profile).read_text(encoding="utf-8"))
    js = generate_patch(profile)
    Path(args.out).write_text(js, encoding="utf-8")
    print(f"wrote {Path(args.out).resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
