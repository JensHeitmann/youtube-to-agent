"""Burn the captions into the film frames from make_films.py and write the two README GIFs.
Usage: make_gifs.py <frames root, holding desk/ and jump/> <out dir>
Needs Pillow and gifski. The fonts are the ones that ship with macOS."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

INK, DIM, RED, GREEN, PLATE = (255, 255, 255, 255), (255, 255, 255, 150), (255, 42, 28, 255), (63, 205, 120, 255), (10, 12, 16, 205)


def font(name: str, size: int):
    """The bold face of a macOS font collection."""
    path = f"/System/Library/Fonts/{name}.ttc"
    for index in range(12):
        try:
            face = ImageFont.truetype(path, size, index=index)
        except OSError:
            break
        if face.getname()[1] == "Bold":
            return face
    return ImageFont.truetype(path, size)


def current(labels, frame):
    """The last caption that has started by this frame."""
    shown = [item for item in labels if item[0] <= frame]
    return shown[-1] if shown else None


def desk(frames: Path, work: Path) -> int:
    notes = json.loads((frames / "labels.json").read_text())
    big, mono, small = font("HelveticaNeue", 30), font("Menlo", 23), font("HelveticaNeue", 19)
    count = 0
    for frame in range(1, notes["frames"] + 1):
        image = Image.open(frames / f"{frame:04d}.png").convert("RGBA")
        layer = Image.new("RGBA", image.size, (0, 0, 0, 0))
        draw = ImageDraw.Draw(layer)
        draw.text((28, 24), "3D ARTIST  ·  TRAINED ON 8 BLENDER LESSONS", font=small, fill=DIM)
        _, text, tag = current(notes["labels"], frame)
        wide = draw.textlength(text, font=big)
        tag_wide = draw.textlength(f"[{tag}]", font=mono) + 22 if tag else 0
        bottom = image.height - 26
        draw.rounded_rectangle((24, bottom - 58, 24 + 22 + wide + (14 + tag_wide if tag else 0) + 22, bottom), 16, fill=PLATE)
        draw.text((46, bottom - 29), text, font=big, fill=INK, anchor="lm")
        if tag:
            left = 46 + wide + 14
            draw.rounded_rectangle((left, bottom - 46, left + tag_wide, bottom - 12), 10, fill=RED)
            draw.text((left + tag_wide / 2, bottom - 29), f"[{tag}]", font=mono, fill=INK, anchor="mm")
        Image.alpha_composite(image, layer).convert("RGB").save(work / f"{count:04d}.png")
        count += 1
    for _ in range(notes["fps"] * 2):                       # rest on the finished scene before the loop
        Image.open(work / f"{count - 1:04d}.png").save(work / f"{count:04d}.png")
        count += 1
    return notes["fps"]


def mark(draw, x: float, y: float, good: bool):
    if good:
        draw.line((x, y + 1, x + 6, y + 7, x + 17, y - 7), fill=GREEN, width=4, joint="curve")
    else:
        draw.line((x + 1, y - 7, x + 15, y + 7), fill=RED, width=4)
        draw.line((x + 15, y - 7, x + 1, y + 7), fill=RED, width=4)


def jump(frames: Path, work: Path) -> int:
    notes = json.loads((frames / "labels.json").read_text())
    head, item, small = font("HelveticaNeue", 32), font("HelveticaNeue", 23), font("HelveticaNeue", 15)
    role = "ANIMATION DIRECTOR  ·  TRAINED ON 2 ANIMATION VIDEOS"
    for frame in range(1, notes["frames"] + 1):
        image = Image.open(frames / f"{frame:04d}.png").convert("RGBA")
        layer = Image.new("RGBA", image.size, (0, 0, 0, 0))
        draw = ImageDraw.Draw(layer)
        half = image.width // 2
        draw.line((half, 18, half, image.height - 44), fill=(255, 255, 255, 46), width=2)
        wide = draw.textlength(role, font=small)
        draw.rounded_rectangle((half - wide / 2 - 14, image.height - 36, half + wide / 2 + 14, image.height - 10), 13, fill=PLATE)
        draw.text((half, image.height - 23), role, font=small, fill=DIM, anchor="mm")
        for left, title, key, good in ((26, "BEFORE", "before", False), (half + 26, "AFTER", "after", True)):
            draw.text((left, 22), title, font=head, fill=INK if good else DIM)
            row = 0
            for start, text in notes[key]:
                if start <= frame:
                    mark(draw, left + 2, 80 + row * 30, good)
                    draw.text((left + 30, 80 + row * 30), text, font=item, fill=INK, anchor="lm")
                    row += 1
        Image.alpha_composite(image, layer).convert("RGB").save(work / f"{frame - 1:04d}.png")
    return notes["fps"]


def main() -> None:
    root, out = Path(sys.argv[1]), Path(sys.argv[2])
    for name, build, quality, width in (("example-studio", desk, 80, 720), ("example-jump", jump, 90, 800)):
        source = root / ("desk" if build is desk else "jump")
        with tempfile.TemporaryDirectory() as tmp:
            fps = build(source, Path(tmp))
            stills = sorted(str(p) for p in Path(tmp).glob("*.png"))
            subprocess.run(["gifski", "--fps", str(fps), "--quality", str(quality), "--width", str(width), "--quiet",
                            "-o", str(out / f"{name}.gif"), *stills], check=True)
        print(out / f"{name}.gif", (out / f"{name}.gif").stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
