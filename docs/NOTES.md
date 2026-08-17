# Notes

Short record of what is worth keeping and what this repo deliberately omits.

## What is reusable

- Capture a **whole machine** over CDP, then generate a patch. Do not hand-edit a GPU string.
- Hook **canvas instances** returned by `document.createElement('canvas')`. Prototype hooks miss sandboxes that assign `el.getContext` on the instance.
- `Function.prototype.toString` on mocks should look like native code if the host script checks it.
- Keep GPU name, WebGL `MAX_*`, extension order, and `toDataURL` bytes in **one** profile. Mixing machines is worse than a single honest snapshot.

## What local parity is not

Matching navigator / canvas / WebGL on the client does **not** mean a remote service will treat a sandbox token the same as a real browser session. Treat dv8 as an alignment tool, not a trust oracle.

## What is not in this repository

- No site names, site keys, cookies, mailboxes, or session files.
- No proof / challenge / token protocol.
- No source rewrite of third-party scripts.
- No vendored JS engine binary.

If you need a V8 host, install one separately and eval the generated `sandbox_patch.js` in that context.
