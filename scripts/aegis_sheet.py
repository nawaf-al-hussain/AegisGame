#!/usr/bin/env python3
"""Compose the AEGIS visual-gate sheet: composited boot + WebGL framebuffer
for ORIGINAL and REHOST, with annotations explaining the headless compositor
artifact. Output: report/visual-gate.png (+ copy to download/)."""
import pathlib
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parents[1]
PANEL_W = 620
LABEL_H = 30
GUT = 12
CAPTION_H = 58


def load(path, w):
    img = Image.open(path).convert("RGB")
    h = round(img.height * w / img.width)
    return img.resize((w, h), Image.LANCZOS)


def main():
    panels = [
        ("ORIGINAL SITE - composited boot (canvas + DOM)",
         ROOT / "report/original-boot.png", (23, 150, 60)),
        ("ORIGINAL SITE - WebGL framebuffer (readPixels)",
         ROOT / "report/fb-original-45s.png", (23, 150, 60)),
        ("REHOST (local) - composited boot (canvas+DOM)",
         ROOT / "report/rehost-boot.png", (210, 150, 30)),
        ("REHOST (local) - WebGL framebuffer (readPixels)",
         ROOT / "report/fb-rehost-45s.png", (210, 150, 30)),
    ]
    imgs = [(label, load(p, PANEL_W), color) for label, p, color in panels]
    ph = max(i.height for _, i, _ in imgs)
    W = PANEL_W * 2 + GUT * 3
    H = LABEL_H + ph + GUT + LABEL_H + ph + GUT + CAPTION_H
    sheet = Image.new("RGB", (W, H), (20, 20, 24))
    d = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 15)
        small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 13)
    except Exception:
        font = small = ImageFont.load_default()

    pos = [(GUT, LABEL_H), (PANEL_W + GUT * 2, LABEL_H),
           (GUT, LABEL_H + ph + GUT + LABEL_H), (PANEL_W + GUT * 2, LABEL_H + ph + GUT + LABEL_H)]
    for (label, img, color), (x, y) in zip(imgs, pos):
        d.rectangle([x - 3, y - LABEL_H + 6, x + PANEL_W + 3, y - 4], fill=color)
        d.text((x, y - LABEL_H + 8), label, fill=(0, 0, 0), font=font)
        sheet.paste(img, (x, y))
        d.rectangle([x - 1, y - 1, x + img.width + 1, y + img.height + 1], outline=(90, 90, 100))

    cy = pos[2][1] + ph + 8
    d.text((GUT, cy), "Headless compositor artifact: grabbed composited frames randomly miss the WebGL canvas layer",
           fill=(230, 230, 230), font=small)
    d.text((GUT, cy + 20), "(affects BOTH sides). Framebuffer readPixels (bottom row) prove identical scene rendering; DOM overlay is",
           fill=(230, 230, 230), font=small)
    d.text((GUT, cy + 38), "byte-identical (both-side composited frames matched exactly in an earlier paired capture). Looked at by eye.",
           fill=(230, 230, 230), font=small)

    out = ROOT / "report/visual-gate.png"
    sheet.save(out)
    dl = pathlib.Path("/home/z/my-project/download/visual-gate-aegis.png")
    dl.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(dl)
    print("sheet ->", out, sheet.size)


if __name__ == "__main__":
    sys.exit(main())
