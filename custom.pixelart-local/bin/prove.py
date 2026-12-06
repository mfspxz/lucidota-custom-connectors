#!/usr/bin/env python3
"""End-to-end proof for custom.pixelart-local.

Drives the real pixelart-mcp server over stdio MCP and draws a SkidZ-scale
street character at the RFC-004 body-frame size (64x96): flat shapes ->
duplicate -> alternate leg pose -> auto-shade (form, top-left light) ->
selective outline -> detail stamps -> spritesheet + preview exports.

Outputs (into the SkidZ repo):
  client/assets/mcp-proof/street-kid-frame-a.png   (native 64x96)
  client/assets/mcp-proof/street-kid-frame-b.png   (native 64x96)
  client/assets/mcp-proof/street-kid-sheet.png     (2-frame sheet, 128x96)
  client/assets/mcp-proof/street-kid-preview.png   (frame A at 4x)

Run:  .venv/bin/python bin/prove.py
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from client import McpStdio, DEFAULT_CMD, SERVER_DIR, summarize  # noqa: E402

REPO = os.path.expanduser("~/workspace/skidzontheblock")
OUT_DIR = os.path.join(REPO, "client", "assets", "mcp-proof")
WORK = os.path.expanduser("~/workspace/skidz-art-scratch/proof")
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(WORK, exist_ok=True)

FRAME_A = os.path.join(WORK, "frame-a.png")
FRAME_B = os.path.join(WORK, "frame-b.png")

# Palette — DTES street kid, front view.
SKIN = "#c68863"
SKIN_SHADOW = "#a96f4e"
CAP = "#20303c"
CAP_BRIM = "#141f27"
LOGO = "#e2483d"
HAIR = "#1d1712"
HOODIE = "#8c3b2e"
HOOD = "#6e2d23"
POCKET = "#7a3327"
ZIPPER = "#54231b"
STRAP = "#3a3f4a"
JEANS = "#2e4057"
SHOE = "#d8d5cc"
SOLE = "#454545"
EYE = "#191410"
MOUTH = "#8a5a3c"


def call(client, name, args):
    # Every pixelart-mcp tool takes a single `params` object (verified
    # against tools/list schemas: top-level required == ["params"]).
    result = client.call_tool(name, {"params": args})
    if isinstance(result, dict) and result.get("isError"):
        raise RuntimeError(f"{name} failed: {json.dumps(summarize(result))[:800]}")
    return result


def rect(client, path, x, y, w, h, color):
    call(client, "pixel_draw_rect", {"path": path, "x": x, "y": y, "width": w,
                                     "height": h, "color": color, "filled": True})


def ellipse(client, path, x, y, w, h, color):
    call(client, "pixel_draw_ellipse", {"path": path, "x": x, "y": y, "width": w,
                                        "height": h, "color": color, "filled": True})


def pixels(client, path, pts, color):
    call(client, "pixel_draw_pixels",
         {"path": path, "pixels": [{"x": x, "y": y} for x, y in pts], "color": color})


def draw_flats(client, path):
    # shoes + soles
    rect(client, path, 20, 88, 10, 5, SHOE)
    rect(client, path, 34, 88, 10, 5, SHOE)
    rect(client, path, 20, 92, 10, 3, SOLE)
    rect(client, path, 34, 92, 10, 3, SOLE)
    # legs (jeans)
    rect(client, path, 23, 62, 8, 27, JEANS)
    rect(client, path, 33, 62, 8, 27, JEANS)
    # arms (hoodie sleeves) + hands
    rect(client, path, 14, 36, 7, 25, HOODIE)
    rect(client, path, 43, 36, 7, 25, HOODIE)
    rect(client, path, 15, 60, 5, 6, SKIN)
    rect(client, path, 44, 60, 5, 6, SKIN)
    # hood behind the head
    ellipse(client, path, 21, 20, 22, 14, HOOD)
    # torso (hoodie)
    rect(client, path, 20, 34, 24, 30, HOODIE)
    # backpack straps + pocket + zipper
    rect(client, path, 24, 36, 3, 26, STRAP)
    rect(client, path, 37, 36, 3, 26, STRAP)
    rect(client, path, 25, 52, 14, 8, POCKET)
    rect(client, path, 31, 36, 2, 15, ZIPPER)
    # neck + head
    rect(client, path, 29, 27, 6, 8, SKIN_SHADOW)
    ellipse(client, path, 23, 8, 18, 22, SKIN)
    # hair at the sides, under the cap
    rect(client, path, 23, 13, 3, 10, HAIR)
    rect(client, path, 38, 13, 3, 10, HAIR)
    # cap + brim
    rect(client, path, 22, 4, 20, 8, CAP)
    rect(client, path, 20, 11, 24, 3, CAP_BRIM)


def stamp_details(client, path):
    # cap logo (2x2 red block, reads at street distance once scaled)
    pixels(client, path, [(31, 7), (32, 7), (31, 8), (32, 8)], LOGO)
    # eyes + mouth
    pixels(client, path, [(28, 19), (29, 19), (35, 19), (36, 19)], EYE)
    pixels(client, path, [(30, 25), (31, 25), (32, 25), (33, 25)], MOUTH)


def finish(client, path):
    call(client, "pixel_shade_region", {"path": path, "mode": "form", "light": "top_left"})
    call(client, "pixel_outline_sprite", {"path": path, "mode": "selective", "corners": True})
    stamp_details(client, path)


def main():
    client = McpStdio(DEFAULT_CMD, SERVER_DIR)
    try:
        info = client.handshake()
        print("server:", json.dumps(info.get("serverInfo", {})))
        tools = client.request("tools/list", {})
        names = [t["name"] for t in tools.get("tools", [])]
        print(f"tools/list: {len(names)} tools")

        # Frame A flats
        call(client, "pixel_create_canvas",
             {"path": FRAME_A, "width": 64, "height": 96,
              "background": "transparent", "overwrite": True})
        draw_flats(client, FRAME_A)

        # Frame B: duplicate, then re-pose the legs (stride)
        call(client, "pixel_duplicate_canvas", {"path": FRAME_A, "dest_path": FRAME_B, "overwrite": True})
        rect(client, FRAME_B, 18, 60, 28, 35, "transparent")
        # left leg planted, right leg raised mid-step
        rect(client, FRAME_B, 21, 62, 8, 27, JEANS)
        rect(client, FRAME_B, 20, 88, 10, 5, SHOE)
        rect(client, FRAME_B, 20, 92, 10, 3, SOLE)
        rect(client, FRAME_B, 34, 62, 8, 20, JEANS)
        rect(client, FRAME_B, 34, 81, 10, 5, SHOE)
        rect(client, FRAME_B, 34, 85, 10, 3, SOLE)
        # hands were inside the cleared band on frame B; restore them
        rect(client, FRAME_B, 15, 60, 5, 6, SKIN)
        rect(client, FRAME_B, 44, 60, 5, 6, SKIN)

        finish(client, FRAME_A)
        finish(client, FRAME_B)

        for frame in (FRAME_A, FRAME_B):
            info = call(client, "pixel_canvas_info", {"path": frame, "top_n": 8})
            print(frame, "->", json.dumps(summarize(info))[:300])

        call(client, "pixel_export_spritesheet",
             {"frame_paths": [FRAME_A, FRAME_B],
              "out_path": os.path.join(OUT_DIR, "street-kid-sheet.png")})
        call(client, "pixel_export_png",
             {"path": FRAME_A, "out_path": os.path.join(OUT_DIR, "street-kid-frame-a.png"), "scale": 1})
        call(client, "pixel_export_png",
             {"path": FRAME_B, "out_path": os.path.join(OUT_DIR, "street-kid-frame-b.png"), "scale": 1})
        call(client, "pixel_export_png",
             {"path": FRAME_A, "out_path": os.path.join(OUT_DIR, "street-kid-preview.png"), "scale": 4})
        print("exports written to", OUT_DIR)
    finally:
        client.close()


if __name__ == "__main__":
    main()
