# Pixel Art (local pixelart-mcp)

- `custom.pixelart-local` runs the open-source **pixelart-mcp** server
  (github.com/light-vp/pixelart-mcp, v0.7.0, vendored under `server/`)
  as a local child process over stdio MCP. There is **no account, no API
  key and no network access**: canvases are ordinary PNG files on disk,
  drawn with Pillow, one canvas pixel = one image pixel.
- The server does not generate images from prompts. It gives the calling
  model a craft toolset — palettes, hue-shifted shading ramps, one-call
  auto-shading, dithering, symmetry, text-grid drawing, a technique
  guide, and a rigging system that turns one drawn sprite into a full
  animation cycle — so the model draws the art itself, deterministically
  and for free. 39 tools (verified by `tools/list`, 2026-11-24).
- Helpers live in `~/workspace/custom-connectors/custom.pixelart-local/bin/`.
  The server runs from the connector's own venv:
  `.venv/bin/python -m pixelart_mcp` with cwd `server/`
  (override with `PIXELART_MCP_CMD`).

## Use

```text
# List the server's tools
~/workspace/custom-connectors/custom.pixelart-local/.venv/bin/python \
  ~/workspace/custom-connectors/custom.pixelart-local/bin/client.py list-tools

# Call a tool (arguments are a JSON object)
~/workspace/custom-connectors/custom.pixelart-local/.venv/bin/python \
  ~/workspace/custom-connectors/custom.pixelart-local/bin/client.py call-tool \
  --name pixel_create_canvas \
  --arguments-json '{"params": {"path": "/abs/path/sprite.png", "width": 64, "height": 96, "background": "transparent"}}'
```

- **Argument convention (verified against the live schemas):** every
  tool wraps its arguments in a single `params` object —
  `{"params": { ... }}`. Flat arguments fail validation.
- Keep canvases at native game size (e.g. 64×96 for a SkidZ character
  body frame) and upscale only at export (`pixel_export_png` with
  `scale`), nearest-neighbour, so pixels stay crisp. Transparency is
  native (RGBA PNGs).
- Read `pixel_guide` (via call-tool) before drawing a new kind of
  subject; use `pixel_batch` to send a whole drawing stage in one call.
- Working canvases belong in a scratch dir (e.g.
  `~/workspace/skidz-art-scratch/`); finished art is exported into the
  game repo.

## Verify

End-to-end proof, re-runnable:

```text
~/workspace/custom-connectors/custom.pixelart-local/.venv/bin/python \
  ~/workspace/custom-connectors/custom.pixelart-local/bin/prove.py
```

It drives the real server over MCP and draws a two-frame street
character at the RFC-004 body-frame size, exporting into the SkidZ repo:

- `client/assets/mcp-proof/street-kid-frame-a.png` — 64×96 RGBA
- `client/assets/mcp-proof/street-kid-frame-b.png` — 64×96 RGBA
- `client/assets/mcp-proof/street-kid-sheet.png` — 128×96 spritesheet
- `client/assets/mcp-proof/street-kid-preview.png` — 256×384 (4× export)

Verified 2026-11-24: server handshake OK, 39 tools, both frames report
`has_transparency: true`, exports written and dimensions confirmed with
Pillow. Survey of the alternatives (PixelLab, Retro Diffusion,
aseprite-mcp, mcpbytes-pixel-sprite) and why this one is the pick:
`~/workspace/skidzontheblock/docs/PIXEL-ART-MCP-SURVEY.md`.

## Notes

- The upstream repo ships no LICENSE file (checked 2026-11-24). The
  server is only a drawing tool — every pixel in an output was placed
  through it by the calling model — but do not redistribute the server
  code itself until its licence is clarified.
- Server unit tests live in `server/tests/`; benchmarks and reference
  pieces in `server/benchmarks/`.
