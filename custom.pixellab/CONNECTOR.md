# PixelLab MCP

- `custom.pixellab` will connect Muse to PixelLab's official hosted
  MCP server at `https://api.pixellab.ai/mcp` (Streamable HTTP,
  `Authorization: Bearer <token>`). PixelLab generates pixel art with
  AI models (PixFlux / BitForge): 4- and 8-direction characters,
  animations, Wang and sidescroller tilesets, isometric tiles, map
  objects and freeform sprites. Generation is asynchronous (job IDs,
  typically 2–5 minutes) and pay-per-generation against the account
  balance (roughly $0.008–$0.013 per image at API rates).

## Status: NOT connected — client staged, credential missing

- `bin/client.py` is in place (MCP client with vault-surrogate auth),
  but its `ALLOWED_TOOLS` set is empty and **no credential is
  registered**, so no operation has been run. Everything below is
  untested.
- **The one missing key:** a PixelLab API token, issued from the MCP
  setup page at https://api.pixellab.ai/mcp (sign in, token shown
  there). Register it with `credentials.request_api_access` using:
  provider `custom.pixellab`, api_hosts `["api.pixellab.ai"]`,
  auth_scheme `api_key`, placement `bearer_header`.
- After the credential lands: run `bin/client.py list-tools`, add the
  exact read/generation tool names to `ALLOWED_TOOLS`, then verify
  with a free capability/quote call before any paid generation.

## Why it is not the primary pixel-art route

Surveyed 2026-11-24 in
`~/workspace/skidzontheblock/docs/PIXEL-ART-MCP-SURVEY.md`. Native
output caps out at 400×400 (PixFlux; BitForge 200×200, most tools
128–200), which cannot reach RFC-004 sizes for the bus (512×256),
façades (512–2048) or the Chinatown gate (1024×1024), and every asset
costs money and a network round-trip. The local pixelart-mcp
connector (`custom.pixelart-local`) covers the game's sizes exactly,
free, and is already proven. PixelLab stays valuable as an optional
AI-generation sidecar for character/tileset ideation at small sizes
if Zack chooses to fund a token.
