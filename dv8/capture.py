"""Capture navigator / screen / WebGL / canvas / font metrics from a live Chrome tab."""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from typing import Any

from .cdp import call, connect, evaluate

# Runs in the page. No network. Draws a few deterministic canvases and reads
# WebGL constants + measureText widths for a small glyph set.
CAPTURE_JS = r"""
(async function () {
  function safe(fn) {
    try { return fn(); } catch (e) { return { _error: String(e && e.message || e) }; }
  }

  const nav = navigator || {};
  const scr = screen || {};
  const out = { capturedAt: new Date().toISOString(), source: "chrome-cdp" };

  out.navigator = safe(function () {
    const plugins = [];
    if (nav.plugins) {
      for (let i = 0; i < nav.plugins.length; i++) plugins.push(nav.plugins[i].name);
    }
    return {
      userAgent: nav.userAgent,
      appVersion: nav.appVersion,
      platform: nav.platform,
      vendor: nav.vendor,
      language: nav.language,
      languages: nav.languages ? Array.from(nav.languages) : [],
      hardwareConcurrency: nav.hardwareConcurrency,
      deviceMemory: nav.deviceMemory,
      maxTouchPoints: nav.maxTouchPoints,
      webdriver: nav.webdriver,
      cookieEnabled: nav.cookieEnabled,
      onLine: nav.onLine,
      pdfViewerEnabled: nav.pdfViewerEnabled,
      plugins: plugins,
      userAgentData: nav.userAgentData ? {
        brands: nav.userAgentData.brands,
        mobile: nav.userAgentData.mobile,
        platform: nav.userAgentData.platform
      } : null
    };
  });

  out.screen = safe(function () {
    return {
      width: scr.width,
      height: scr.height,
      availWidth: scr.availWidth,
      availHeight: scr.availHeight,
      colorDepth: scr.colorDepth,
      pixelDepth: scr.pixelDepth,
      availLeft: scr.availLeft || 0,
      availTop: scr.availTop || 0
    };
  });

  out.window = safe(function () {
    return {
      innerWidth: window.innerWidth,
      innerHeight: window.innerHeight,
      outerWidth: window.outerWidth,
      outerHeight: window.outerHeight,
      devicePixelRatio: window.devicePixelRatio
    };
  });

  out.intl = safe(function () {
    return {
      collator: new Intl.Collator().resolvedOptions(),
      dateTimeFormat: new Intl.DateTimeFormat().resolvedOptions(),
      numberFormat: new Intl.NumberFormat().resolvedOptions()
    };
  });

  out.voices = safe(function () {
    if (!window.speechSynthesis) return [];
    return window.speechSynthesis.getVoices().map(function (v) {
      return { name: v.name, lang: v.lang, localService: v.localService, default: v.default };
    });
  });

  out.memory = safe(function () {
    if (!performance.memory) return null;
    return {
      jsHeapSizeLimit: performance.memory.jsHeapSizeLimit,
      totalJSHeapSize: performance.memory.totalJSHeapSize,
      usedJSHeapSize: performance.memory.usedJSHeapSize
    };
  });

  function readWebGL(type) {
    const c = document.createElement("canvas");
    c.width = 300; c.height = 150;
    const gl = c.getContext(type);
    if (!gl) return null;
    const dbg = gl.getExtension("WEBGL_debug_renderer_info");
    const aniso = gl.getExtension("EXT_texture_filter_anisotropic");
    const params = {};
    const keys = {
      VENDOR: 7936, RENDERER: 7937, VERSION: 7938, SHADING_LANGUAGE_VERSION: 35724,
      MAX_TEXTURE_SIZE: 3379, MAX_CUBE_MAP_TEXTURE_SIZE: 34076, MAX_RENDERBUFFER_SIZE: 34024,
      MAX_VIEWPORT_DIMS: 3386, MAX_VERTEX_ATTRIBS: 34921, MAX_VARYING_VECTORS: 36348,
      MAX_VERTEX_UNIFORM_VECTORS: 36347, MAX_FRAGMENT_UNIFORM_VECTORS: 36349
    };
    Object.keys(keys).forEach(function (k) {
      const v = gl.getParameter(keys[k]);
      params[k] = (v && v.length) ? Array.from(v) : v;
    });
    if (dbg) {
      params.UNMASKED_VENDOR = gl.getParameter(dbg.UNMASKED_VENDOR_WEBGL);
      params.UNMASKED_RENDERER = gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL);
    }
    if (aniso) {
      params.MAX_TEXTURE_MAX_ANISOTROPY_EXT = gl.getParameter(aniso.MAX_TEXTURE_MAX_ANISOTROPY_EXT);
    }
    return {
      type: type,
      params: params,
      extensions: gl.getSupportedExtensions() || []
    };
  }

  out.webgl = safe(function () { return readWebGL("webgl"); });
  out.webgl2 = safe(function () { return readWebGL("webgl2"); });

  function dataUrl(draw, w, h) {
    const c = document.createElement("canvas");
    c.width = w; c.height = h;
    const ctx = c.getContext("2d");
    draw(ctx, c);
    return { width: w, height: h, toDataURL: c.toDataURL("image/png"), length: c.toDataURL("image/png").length };
  }

  out.canvas = safe(function () {
    const samples = [];
    samples.push(dataUrl(function (ctx) {
      ctx.fillStyle = "#000";
      ctx.fillRect(0, 0, 20, 20);
      ctx.font = "16px system-ui, sans-serif";
      ctx.fillStyle = "#fff";
      ctx.fillText("A", 2, 16);
    }, 20, 20));
    samples.push(dataUrl(function (ctx, c) {
      const g = ctx.createLinearGradient(0, 0, c.width, c.height);
      g.addColorStop(0, "#4af");
      g.addColorStop(1, "#f4a");
      ctx.fillStyle = g;
      ctx.fillRect(0, 0, c.width, c.height);
    }, 300, 150));
    const pix = document.createElement("canvas");
    pix.width = 2; pix.height = 2;
    const pctx = pix.getContext("2d");
    pctx.fillStyle = "#000";
    pctx.fillRect(0, 0, 2, 2);
    pctx.fillStyle = "#fff";
    pctx.fillRect(1, 1, 1, 1);
    const img = pctx.getImageData(0, 0, 2, 2);
    return { samples: samples, getImageData2x2: Array.from(img.data) };
  });

  out.fonts = safe(function () {
    const probe = document.createElement("canvas").getContext("2d");
    const texts = ["mwmwmwmwlli", "Cwm fjord-bank glyphs vext quiz", "A", "0"];
    const faces = ["16px monospace", "16px serif", "16px sans-serif", "16px Arial", "16px system-ui"];
    const widths = {};
    faces.forEach(function (font) {
      probe.font = font;
      widths[font] = {};
      texts.forEach(function (t) { widths[font][t] = probe.measureText(t).width; });
    });
    return widths;
  });

  return out;
})()
"""


def capture_profile(cdp_http: str = "http://127.0.0.1:9222") -> dict[str, Any]:
    """Return a JSON-serializable profile from the first Chrome page target."""
    ws = connect(cdp_http)
    try:
        call(ws, "Runtime.enable", msg_id=1)
        call(ws, "Page.enable", msg_id=2)
        # Voices are often empty until the speech engine warms up.
        evaluate(ws, "window.speechSynthesis && speechSynthesis.getVoices()", msg_id=3)
        time.sleep(0.4)
        profile = evaluate(ws, CAPTURE_JS, msg_id=4)
        if not isinstance(profile, dict):
            raise RuntimeError("Chrome did not return a profile object")
        return profile
    finally:
        ws.close()


def main() -> int:
    ap = argparse.ArgumentParser(description="Capture a Chrome environment profile over CDP.")
    ap.add_argument("--cdp", default="http://127.0.0.1:9222", help="DevTools HTTP endpoint")
    ap.add_argument("--out", default="my-profile.json", help="Output JSON path")
    args = ap.parse_args()
    profile = capture_profile(args.cdp)
    path = Path(args.out)
    path.write_text(json.dumps(profile, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"wrote {path.resolve()}")
    nav = profile.get("navigator") or {}
    webgl = profile.get("webgl") or {}
    params = (webgl.get("params") or {}) if isinstance(webgl, dict) else {}
    print("  ua      =", (nav.get("userAgent") or "")[:80])
    print("  renderer=", params.get("UNMASKED_RENDERER"))
    print("  samples =", len(((profile.get("canvas") or {}).get("samples") or [])))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
