"""Write the README title in a light and a dark version: a red play button and the name,
both drawn with ASCII characters. The drawings are the two text files next to this script.
Usage: make_title.py <out dir>"""
import sys
from pathlib import Path
from xml.sax.saxutils import escape

THEMES = {"light": {"ink": "#1f2328", "shade": "#afb8c1"}, "dark": {"ink": "#e6edf3", "shade": "#484f58"}}
RED, WHITE = "#ff0000", "#ffffff"
FONT = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace"
SIZE, CELL_W, CELL_H, PAD = 10, 6, 9, 12      # font size, one cell across and down, margin
DROP_COLS, DROP_ROWS = 1, 1                   # where the shade falls: right and down
GAP = 5                                       # empty columns between the button and the name


def shade(rows: list[str]) -> list[str]:
    """A second drawing behind the first: a dot wherever a shape would cast a shadow
    onto empty space."""
    width = max(map(len, rows)) + DROP_COLS
    grid = [row.ljust(width) for row in rows] + [" " * width] * DROP_ROWS
    out = []
    for r, row in enumerate(grid):
        line = ""
        for c, ch in enumerate(row):
            above = grid[r - DROP_ROWS][c - DROP_COLS] if r >= DROP_ROWS and c >= DROP_COLS else " "
            line += ":" if ch == " " and above != " " else " "
        out.append(line.rstrip())
    return out


def layer(rows: list[str], colour: str) -> str:
    """One <text> per run of characters. textLength pins every run to the grid whatever
    monospace font the reader's system has."""
    out = []
    for r, row in enumerate(rows):
        start = len(row) - len(row.lstrip())
        text = row.strip()
        if text:
            out.append(f'<text x="{PAD + start * CELL_W}" y="{PAD + r * CELL_H + CELL_H - 2}" '
                       f'textLength="{len(text) * CELL_W}" lengthAdjust="spacingAndGlyphs" '
                       f'fill="{colour}" xml:space="preserve">{escape(text)}</text>')
    return "\n".join(out)


def only(rows: list[str], keep) -> list[str]:
    return ["".join(ch if keep(ch) else " " for ch in row).rstrip() for row in rows]


def build(logo: list[str], name: list[str], theme: dict) -> str:
    wide = max(map(len, logo))
    button = [row.ljust(wide) for row in logo]
    words = [" " * (wide + GAP) + row for row in name]
    whole = [(b + " " * GAP + n).rstrip() for b, n in zip(button, name)]
    shaded = shade(whole)
    width = max(map(len, shaded)) * CELL_W + 2 * PAD
    height = len(shaded) * CELL_H + 2 * PAD
    layers = [layer(shaded, theme["shade"]), layer(only(button, lambda ch: ch != ">"), RED),
              layer(only(button, lambda ch: ch == ">"), WHITE), layer(words, theme["ink"])]
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" '
            f'height="{height}" role="img" aria-label="YouTube to Agent">\n'
            f'<title>YouTube to Agent</title>\n'
            f'<g font-family="{FONT}" font-size="{SIZE}" font-weight="700">\n'
            + "\n".join(layers) + '\n</g>\n</svg>\n')


def read(path: Path) -> list[str]:
    return path.read_text(encoding="utf-8").rstrip("\n").split("\n")


if __name__ == "__main__":
    here = Path(__file__).resolve().parent
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else here
    for theme_name, theme in THEMES.items():
        (out / f"title-{theme_name}.svg").write_text(
            build(read(here / "logo.txt"), read(here / "title.txt"), theme), encoding="utf-8")
        print(out / f"title-{theme_name}.svg")
