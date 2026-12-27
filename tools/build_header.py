"""Draws the profile header: python tools/build_header.py
Edit STOPS when something new happens, run again, commit the four SVG files."""
from pathlib import Path
from html import escape

NAME = "Rizvi Faiz Syed"
ROLE = "Software engineer at Cashfree Payments"
STOPS = [  # date, title, detail
    ("Dec 2023", "ITC", "IT intern"),
    ("Sep 2024", "GSSoC", "Open source"),
    ("Dec 2024", "SIH 2024", "National winner"),
    ("Feb 2025", "Qunova", "Full-stack intern"),
    ("Jun 2025", "Cashfree", "SDE intern"),
    ("Jun 2026", "Cashfree", "SDE-1, now"),
]
THEMES = {
    "dark": dict(ink="#f0f3f6", soft="#9aa7b4", rail="#33404d", hot="#ffb454", bg="#0d1117"),
    "light": dict(ink="#14202b", soft="#566472", rail="#c9d2da", hot="#b45309", bg="#ffffff"),
}
SANS = "-apple-system,'Segoe UI',Helvetica,Arial,sans-serif"
MONO = "ui-monospace,SFMono-Regular,Consolas,monospace"
LOOP = 9  # seconds for one trip along the line


def text(x, y, s, size, fill, weight=400, font=SANS, anchor="start"):
    return (f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" '
            f'font-weight="{weight}" fill="{fill}" text-anchor="{anchor}">{escape(s)}</text>')


def build(theme, tall):
    c = THEMES[theme]
    n = len(STOPS)
    if tall:
        w, h = 400, 560
        pts = [(24, 150 + i * 72) for i in range(n)]
        head = [text(12, 52, NAME, 38, c["ink"], 700), text(12, 86, ROLE, 19, c["soft"])]
    else:
        w, h = 880, 270
        pts = [(68 + i * 148.8, 178) for i in range(n)]
        head = [text(12, 60, NAME, 48, c["ink"], 700), text(14, 98, ROLE, 21, c["soft"])]
    (x0, y0), (x1, y1) = pts[0], pts[-1]
    path = f"M{x0} {y0}L{x1} {y1}"
    length = abs(x1 - x0) + abs(y1 - y0)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-labelledby="t">',
           f'<title id="t">{escape(NAME)}. {escape(ROLE)}. ' + escape("; ".join(" ".join(s) for s in STOPS)) + '</title>',
           f'<style>.run{{stroke-dasharray:70 {length + 70};animation:run {LOOP}s linear infinite}}'
           f'.ring{{opacity:0;transform-box:fill-box;transform-origin:center;animation:hit {LOOP}s ease-out infinite}}'
           f'@keyframes run{{0%{{stroke-dashoffset:70}}80%,100%{{stroke-dashoffset:{-length}}}}}'
           '@keyframes hit{0%{opacity:.9;transform:scale(.5)}12%,100%{opacity:0;transform:scale(1.7)}}'
           '@media (prefers-reduced-motion:reduce){.run,.ring{animation:none;opacity:0}}</style>']
    out += head
    out.append(f'<path d="{path}" stroke="{c["rail"]}" stroke-width="3"/>')
    out.append(f'<path class="run" d="{path}" stroke="{c["hot"]}" stroke-width="3" stroke-linecap="round" fill="none"/>')
    for i, ((x, y), (date, title, detail)) in enumerate(zip(pts, STOPS)):
        last = i == n - 1
        delay = LOOP * .8 * (i * length / (n - 1) + 35) / (length + 70)
        out.append(f'<circle class="ring" cx="{x}" cy="{y}" r="15" fill="none" stroke="{c["hot"]}" stroke-width="2" style="animation-delay:{delay:.2f}s"/>')
        out.append(f'<circle cx="{x}" cy="{y}" r="7" fill="{c["hot"] if last else c["bg"]}" stroke="{c["hot"] if last else c["soft"]}" stroke-width="3"/>')
        if tall:
            out += [text(52, y - 1, title, 20, c["ink"], 600), text(52, y + 21, detail, 16, c["soft"]),
                    text(w - 12, y - 1, date, 15, c["soft"], font=MONO, anchor="end")]
        else:
            out += [text(x, y - 24, date, 14, c["soft"], font=MONO, anchor="middle"),
                    text(x, y + 38, title, 18, c["ink"], 600, anchor="middle"),
                    text(x, y + 60, detail, 15, c["soft"], anchor="middle")]
    return "\n".join(out + ["</svg>"]) + "\n"


folder = Path(__file__).resolve().parent.parent / "assets"
for theme in THEMES:
    for tall in (False, True):
        (folder / f"header-{theme}{'-phone' if tall else ''}.svg").write_text(build(theme, tall), encoding="utf-8", newline="\n")
