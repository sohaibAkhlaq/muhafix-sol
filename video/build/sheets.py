"""Tile review stills into labelled 3x3 contact sheets (review aid)."""
import sys
from pathlib import Path
from PIL import Image, ImageDraw
src = Path(sys.argv[1]); out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
files = sorted(src.glob("s_*.jpg"))
for k in range(0, len(files), 9):
    sheet = Image.new("RGB", (1920, 1080), (40, 40, 40))
    for i, f in enumerate(files[k:k + 9]):
        im = Image.open(f).resize((636, 358))
        x, y = (i % 3) * 642, (i // 3) * 362
        sheet.paste(im, (x, y))
        ImageDraw.Draw(sheet).text((x + 6, y + 4), f.stem[2:], fill=(255, 255, 0))
    sheet.save(out / f"sheet_{k // 9:02d}.jpg", quality=85)
print(len(files), "stills")
