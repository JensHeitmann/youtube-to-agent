"""Write the README title, an ASCII drawing of the name, in a light and a dark version.
The drawing is the text file next to this script. Usage: make_title.py <out dir> [art.txt]"""
import sys
from pathlib import Path
from xml.sax.saxutils import escape

THEMES = {"light": {"ink": "#1f2328", "shade": "#afb8c1"}, "dark": {"ink": "#e6edf3", "shade": "#484f58"}}
FONT = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace"
SIZE, CELL_W, CELL_H, PAD = 10, 6, 9, 12      # font size, one cell across and down, margin
DROP_COLS, DROP_ROWS = 1, 1                   # where the shade falls: right and down


def shade(rows: list[str]) -> list[str]:
    """A second drawing behind the first: a dot wherever a letter would cast a shadow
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
    """One <text> per row. textLength pins every row to the grid whatever monospace
    font the reader's system has."""
    out = []
    for r, row in enumerate(rows):
        start = len(row) - len(row.lstrip())
        text = row.strip()
        if text:
            out.append(f'<text x="{PAD + start * CELL_W}" y="{PAD + r * CELL_H + CELL_H - 2}" '
                       f'textLength="{len(text) * CELL_W}" lengthAdjust="spacingAndGlyphs" '
                       f'fill="{colour}" xml:space="preserve">{escape(text)}</text>')
    return "\n".join(out)


def build(rows: list[str], theme: dict) -> str:
    shaded = shade(rows)
    width = max(map(len, shaded)) * CELL_W + 2 * PAD
    height = len(shaded) * CELL_H + 2 * PAD
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" '
            f'height="{height}" role="img" aria-label="YouTube to Agent">\n'
            f'<title>YouTube to Agent</title>\n'
            f'<g font-family="{FONT}" font-size="{SIZE}" font-weight="700">\n'
            f'{layer(shaded, theme["shade"])}\n{layer(rows, theme["ink"])}\n</g>\n</svg>\n')


if __name__ == "__main__":
    here = Path(__file__).resolve().parent
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else here
    art = Path(sys.argv[2]) if len(sys.argv) > 2 else here / "title.txt"
    rows = art.read_text(encoding="utf-8").rstrip("\n").split("\n")
    for name, theme in THEMES.items():
        (out / f"title-{name}.svg").write_text(build(rows, theme), encoding="utf-8")
        print(out / f"title-{name}.svg")
