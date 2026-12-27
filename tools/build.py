"""Redraws the whole profile: python tools/build.py
A GitHub Action runs this every night. Needs GITHUB_TOKEN; without it the last saved numbers are used.
A public repo joins the AI line by itself when it gets one of the GitHub topics in AI_LINE.
Things to edit by hand: STOPS, STACK, AI_LINE, CARDS, and tools/README.template.md."""
import base64, json, math, os, urllib.request
from datetime import date, datetime, timedelta, timezone
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "assets"
USER = "Rizvi-Faiz"
IST = timezone(timedelta(hours=5, minutes=30))
TODAY = datetime.now(IST).date()
DAY_ONE = date(2026, 12, 27)          # a Sunday: the contribution board starts here
CASHFREE = (2025, 6)                  # year and month I joined
HIDE = {USER, "CA_Website"}           # never shown as "working on now"
LANG_FIX = {"NetRe": "Dart", "my-portfolio": "JavaScript", "Ml_Minor_Project": "Python",
            "Inventory-Management-Syetem-inASP.NET-MVC": "C#"}   # GitHub counts bundled files here

C = dict(bg="#170d2b", panel="#25163f", ink="#f8f4ea", soft="#b9acd1", line="#4b3473", seen="#7fe7ff", route="#f4bb3d", mark="#ff6178",
         steps=["#2c1b4c", "#74501d", "#ad7826", "#e6aa35", "#ffe391"])   # purple board, gold tracks, white print, blue current
SANS = "-apple-system,'Segoe UI',Helvetica,Arial,sans-serif"
STOPS = [  # when, what
    ("Oct 2022", "IIIT Pune, computer science"),
    ("Dec 2023", "ITC, IT intern"),
    ("Feb 2025", "Qunova, full-stack intern"),
    ("Jun 2025", "Cashfree, SDE intern"),
    ("Jun 2026", "Cashfree, SDE-1"),
]
STACK = [  # name, icon, icon colour (0 = text colour)
    ("Backend", [("Go", "go", "#4fd0ee"), ("Java", "openjdk", "#ff9d5c"), ("Spring Boot", "springboot", "#7cc956"),
                 ("Node.js", "nodedotjs", "#7cc956"), ("Express", "express", 0), (".NET", "dotnet", "#a58bf5")]),
    ("Messaging", [("Kafka", "apachekafka", 0), ("AWS SQS", "amazonsqs", "#ff6fa8"), ("ActiveMQ", None, 0)]),
    ("Data", [("MySQL", "mysql", "#6fb3d9"), ("PostgreSQL", "postgresql", "#7ea6e8"), ("MongoDB", "mongodb", "#5fc75c"),
              ("Redis", "redis", "#ff6b5e"), ("Elasticsearch", "elasticsearch", "#38c9bd")]),
    ("Cloud", [("AWS", "amazonaws", "#ffb13d"), ("Kubernetes", "kubernetes", "#7da2f5"), ("Docker", "docker", "#4aa8f5"),
               ("Argo CD", "argo", "#ff8a5c"), ("Grafana", "grafana", "#ff8f4d"), ("Kibana", "kibana", "#ff7ab8")]),
    ("AI", [("Python", "python", "#7fb0e0"), ("LangChain", "langchain", "#5fc9b0"), ("Gemini", "googlegemini", "#9db4ff"), ("FAISS", None, 0)]),
    ("Frontend", [("React", "react", "#61dafb"), ("Next.js", "nextdotjs", 0),
                  ("TypeScript", "typescript", "#5b9ee6"), ("Tailwind CSS", "tailwindcss", "#38bdf8")]),
    ("Games", [("Godot", "godotengine", "#6db3e0"), ("Blender", "blender", "#ff9b45")]),
]
# name, what it means, where I am, GitHub topics that add a repo here, projects that are already there
AI_LINE = [
    ("LLM apps and RAG", "Answers from your files", "Built", {"rag", "llm"}, ["ChatJot"]),
    ("AI agents", "Models that use tools", "Learning now", {"ai-agents", "ai-agent"}, []),
    ("Fine-tuning", "Adapting models with PyTorch", "Up next", {"fine-tuning", "pytorch"}, []),
]
LANG_COLOR = {"JavaScript": "#e0b400", "TypeScript": "#3f86d6", "Python": "#4aa37b", "C#": "#9a63d8",
              "Dart": "#19a7c4", "Java": "#d9702b", "GDScript": "#6f7fd1"}


# ---------- numbers from GitHub ----------
def ask(query):
    req = urllib.request.Request("https://api.github.com/graphql", json.dumps({"query": query}).encode(),
                                 {"Authorization": "bearer " + os.environ["GITHUB_TOKEN"]})
    with urllib.request.urlopen(req, timeout=30) as r:
        reply = json.load(r)
    if reply.get("errors"):
        raise RuntimeError(reply["errors"])
    return reply["data"]


def load():
    saved = HERE / "data.json"
    if not os.environ.get("GITHUB_TOKEN"):
        return json.loads(saved.read_text(encoding="utf-8"))
    d = ask('{user(login:"%s"){contributionsCollection{contributionCalendar{weeks{contributionDays{date contributionCount}}}}'
            'repositories(first:100,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC,orderBy:{field:PUSHED_AT,direction:DESC})'
            '{nodes{name url pushedAt primaryLanguage{name} repositoryTopics(first:20){nodes{topic{name}}}}}}'
            'search(query:"author:%s is:pr is:merged is:public",type:ISSUE){issueCount}}' % (USER, USER))
    u = d["user"]
    repos = u["repositories"]["nodes"]
    days = {x["date"]: x["contributionCount"] for w in u["contributionsCollection"]["contributionCalendar"]["weeks"]
            for x in w["contributionDays"] if x["date"] >= DAY_ONE.isoformat()}
    if saved.exists():  # GitHub only returns one year, so keep the older days
        days = {**json.loads(saved.read_text(encoding="utf-8"))["days"], **days}
    langs = {}
    for r in repos:
        name = LANG_FIX.get(r["name"]) or (r["primaryLanguage"] or {}).get("name")
        if name:
            langs[name] = langs.get(name, 0) + 1
    newest = next((r for r in repos if r["name"] not in HIDE), None)
    tagged = {r["name"]: [t["topic"]["name"] for t in r["repositoryTopics"]["nodes"]] for r in repos if r["name"] not in HIDE}
    data = dict(topics={k: v for k, v in tagged.items() if v}, days=days, merged=d["search"]["issueCount"], langs=langs,
                latest=newest and dict(name=newest["name"], url=newest["url"], pushed=newest["pushedAt"][:10]))
    saved.write_text(json.dumps(data, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    return data


def streak(days):
    d = TODAY if days.get(TODAY.isoformat()) else TODAY - timedelta(1)  # today is not over yet
    n = 0
    while days.get(d.isoformat()):
        n, d = n + 1, d - timedelta(1)
    return n


# ---------- drawing helpers ----------
FONT = (HERE / "font.txt").read_text().strip()
ICONS = json.loads((HERE / "icons.json").read_text())


def T(x, y, s, size, fill, big=False, anchor="start", extra=""):
    font = "Sign,'Arial Narrow',sans-serif" if big else SANS
    return (f'<text x="{x:g}" y="{y:g}" font-family="{font}" font-size="{size}" fill="{fill}" '
            f'text-anchor="{anchor}" {extra}>{escape(str(s))}</text>')


def svg(w, h, title, body, css=""):
    still = "@media (prefers-reduced-motion:reduce){*{animation:none!important}.go{display:none}}"
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" fill="none" width="{w}" height="{h}" role="img" aria-labelledby="t">'
            f'<title id="t">{escape(title)}</title><style>@font-face{{font-family:Sign;src:url(data:font/woff2;base64,{FONT})}}{css}{still}</style>'
            + "\n".join(body) + "</svg>\n")


def panel(w, h, c):
    """A piece of circuit board with gold corner holes."""
    holes = "".join(f'<circle cx="{x}" cy="{y}" r="4.5" fill="#0c0618" stroke="{c["route"]}" stroke-width="2"/>' for x in (13, w - 13) for y in (13, h - 13) if w != 410)
    return f'<rect x=".75" y=".75" width="{w - 1.5}" height="{h - 1.5}" rx="12" fill="{c["bg"]}" stroke="{c["line"]}" stroke-width="1.5"/>' + holes


# ---------- 3D board ----------
class Board:
    """Draws in board units: x runs down to the right, y down to the left, z straight up."""
    def __init__(self, c, ox, oy, s):
        self.c, self.ox, self.oy, self.s = c, ox, oy, s

    def at(self, x, y, z=0):
        return self.ox + (x - y) * .866 * self.s, self.oy + (x + y) * .5 * self.s - z * self.s

    def face(self, pts, fill, extra=""):
        return f'<path d="M{"L".join("%.1f %.1f" % self.at(*q) for q in pts)}Z" fill="{fill}" {extra}/>'

    def flat(self, inner, z=0):
        x, y = self.at(0, 0, z)
        k = self.s
        return f'<g transform="matrix({.866 * k:.4f} {.5 * k:.4f} {-.866 * k:.4f} {.5 * k:.4f} {x:.1f} {y:.1f})">{inner}</g>'

    def block(self, x, y, w, d, h, top, left, right, edge=None):
        a, b = x + w, y + d
        rim = f'stroke="{edge}" stroke-width="1.2" stroke-linejoin="round"' if edge else ""
        return (self.face([(x, b, 0), (a, b, 0), (a, b, h), (x, b, h)], left) + self.face([(a, y, 0), (a, b, 0), (a, b, h), (a, y, h)], right)
                + self.face([(x, y, h), (a, y, h), (a, b, h), (x, b, h)], top, rim))

    def chip(self, x, y, w, d, h, label, size=15, hot=False, sub=""):
        c = self.c
        pins = "".join(f"M{x + i} {y - 5}V{y + d + 5}" for i in range(6, int(w) - 2, 8)) + "".join(f"M{x - 5} {y + i}H{x + w + 5}" for i in range(6, int(d) - 2, 8))
        out = self.flat(f'<path d="{pins}" stroke="{c["route"]}" stroke-width="3"/>')
        out += self.block(x, y, w, d, h, *(("#0f5c78", "#0a3d55", "#083145", c["seen"]) if hot else ("#33323d", "#1d1c25", "#131219", "#5b5968")))
        cy = y + d / 2 + size * .36 - (size * .42 if sub else 0)
        text = T(x + w / 2, cy, label, size, c["ink"], True, "middle") + (T(x + w / 2, cy + size * .82, sub, size * .6, c["route"], True, "middle") if sub else "")
        return out + self.flat(text + f'<circle cx="{x + 7}" cy="{y + 7}" r="2.2" fill="{c["route"]}"/>', h)


def city(c, ox, oy, s):
    """The header picture: skills feed me, and I power the AI chip."""
    b, w, d = Board(c, ox, oy, s), 330, 290
    out = [f'<ellipse cx="{b.at(w / 2, d / 2)[0]:.0f}" cy="{b.at(w / 2, d / 2)[1] + 34 * s:.0f}" rx="{270 * s:.0f}" ry="{150 * s:.0f}" fill="#8a4dff" opacity=".16" filter="url(#blur)"/>',
           b.face([(0, d, 0), (w, d, 0), (w, d, -13), (0, d, -13)], "#c08a22"), b.face([(w, 0, 0), (w, d, 0), (w, d, -13), (w, 0, -13)], "#8d6317"),
           b.face([(0, 0, 0), (w, 0, 0), (w, d, 0), (0, d, 0)], "#3a1f6b", f'stroke="{c["route"]}" stroke-width="1.5"')]
    # skills: x, y, width, depth, label, track to the middle chip (x 116-216, y 92-192)
    skills = [(16, 18, 58, 40, "GO", "M74 38H100L134 72V92"), (16, 88, 58, 40, "JAVA", "M74 108H92L98 114H116"),
              (16, 158, 58, 40, "KAFKA", "M74 178H92L98 172H116"), (16, 232, 58, 40, "MYSQL", "M74 252H98L140 210V192"),
              (118, 234, 58, 40, "REDIS", "M147 234V218L160 205V192"), (212, 234, 58, 40, "MONGO", "M241 234V224L196 208V192"),
              (118, 14, 58, 40, "AWS", "M147 54V66L158 77V92"), (212, 14, 58, 40, "K8S", "M241 54V62L196 80V92")]
    power = ["M216 126H262", "M216 142H262", "M216 158H262"]
    base = "".join(f'<path d="{t}" transform="translate({k * 6 if "V92" in t or "V192" in t else 0} {0 if "V92" in t or "V192" in t else k * 6})"/>' for *_, t in skills for k in (-1, 0, 1))
    flow = "".join(f'<path class="in" pathLength="100" d="{t}" style="animation-delay:{-i * .47:.2f}s"/>' for i, (*_, t) in enumerate(skills))
    go = "".join(f'<path class="out" pathLength="100" d="{t}" style="animation-delay:{-i * .3:.1f}s"/>' for i, t in enumerate(power))
    vias = "".join(f'<circle cx="{x}" cy="{y}" r="3"/>' for x, y in ((94, 60), (100, 140), (186, 70), (204, 214), (300, 60), (300, 226), (250, 200), (90, 214), (284, 88), (310, 250)))
    small = "".join(f'<path d="M{x} {y}h{n}"/>' for x, y, n in ((286, 40, 26), (286, 48, 18), (286, 262, 26), (286, 254, 18)))
    out.append(b.flat(f'<g fill="none" stroke="#b07d23" stroke-width="2.4">{base}{small}<path d="{"".join(power)}" stroke-width="5"/></g><g fill="#0c0618" stroke="{c["route"]}" stroke-width="2">{vias}</g>'
                      f'<g fill="none" stroke="{c["seen"]}" stroke-linecap="round"><g stroke-width="9" opacity=".28">{flow}</g><g stroke-width="3.6">{flow}{go}</g></g>'))
    out.append(b.flat(f'<rect class="glow" x="246" y="94" width="92" height="92" rx="16" fill="{c["seen"]}" opacity=".4" filter="url(#blur)"/>'))
    parts = [(x + y, b.chip(x, y, w1, d1, 13, label)) for x, y, w1, d1, label, _ in skills]
    parts += [(116 + 92, b.chip(116, 92, 100, 100, 30, "RIZVI", 34, sub="SDE-1")), (262 + 112, b.chip(262, 112, 60, 60, 24, "AI", 32, hot=True))]
    parts += [(x + y, b.block(x, y, 9, 15, 8, "#d8c7a0", "#8f7d55", "#6e5f3e")) for x, y in ((92, 74), (228, 78), (228, 204), (96, 196), (296, 200), (300, 20))]
    out += [art for _, art in sorted(parts, key=lambda q: q[0])]
    return out


CITY_CSS = ("text{font-kerning:normal}.in{stroke-dasharray:16 104;animation:i 2.6s linear infinite}@keyframes i{from{stroke-dashoffset:16}to{stroke-dashoffset:-104}}"
            ".out{stroke-dasharray:22 38;animation:o .9s linear infinite}@keyframes o{to{stroke-dashoffset:-60}}"
            ".glow{animation:w 2.6s ease-in-out infinite}@keyframes w{50%{opacity:.85}}")
BLUR = '<filter id="blur" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="14"/></filter>'


def hero(c, tall):
    w, h = (400, 690) if tall else (880, 450)
    left = 24 if tall else 36
    body = [BLUR, panel(w, h, c)] + (city(c, 188, 392, .7) if tall else city(c, 584, 66, 1))
    sizes = (74, 56, 104, 18.5, 130, 16) if tall else (92, 70, 128, 20, 155, 16.5)
    body += [T(left, sizes[0], "Rizvi Faiz Syed", sizes[1], c["ink"], True), T(left, sizes[2], "Software engineer at Cashfree Payments", sizes[3], c["ink"]),
             T(left, sizes[4], "Backend and payment systems." if not tall else "Backend and payment systems. Moving into AI.", sizes[5], c["seen"])]
    if not tall:
        body.append(T(left, 178, "Moving into AI.", sizes[5], c["seen"]))
    y0, gap = (178, 36) if tall else (246, 38)
    end = y0 + gap * (len(STOPS) - 1)
    body.append(f'<path d="M{left + 7} {y0}V{end}" stroke="#b07d23" stroke-width="3"/><path class="in" pathLength="100" d="M{left + 7} {y0}V{end}" stroke="{c["seen"]}" stroke-width="3.6" stroke-linecap="round"/>')
    for i, (when, what) in enumerate(STOPS):
        y, now = y0 + gap * i, i == len(STOPS) - 1
        body.append(f'<circle cx="{left + 7}" cy="{y}" r="7" fill="{c["seen"] if now else "#0c0618"}" stroke="{c["seen"] if now else c["route"]}" stroke-width="3"/>'
                    + T(left + 28, y + 6, when, 18, c["route"], True) + T(left + 98, y + 5.5, what, 16, c["ink"]))
    return svg(w, h, "Rizvi Faiz Syed, software engineer at Cashfree Payments. " + "; ".join(f"{a}: {b}" for a, b in STOPS), body, CITY_CSS)


# ---------- live panel ----------
def live(c, tall, d):
    w, h = (400, 520) if tall else (880, 330)
    weeks, step = (20 if tall else 26), 18
    ox, oy = (20, 74) if tall else (34, 82)
    first = DAY_ONE + timedelta(weeks=max(0, (TODAY - DAY_ONE).days // 7 - weeks + 1))
    body = [panel(w, h, c), T(ox, 40, "Contributions", 28, c["ink"], True)]
    month = None
    for wk in range(weeks):
        end = first + timedelta(weeks=wk, days=6)
        if end.month != month and wk < weeks - 1:
            month = end.month
            body.append(T(ox + wk * step, oy - 9, end.strftime("%b"), 13, c["soft"]))
        for dow in range(7):
            day = first + timedelta(weeks=wk, days=dow)
            x, y = ox + wk * step, oy + dow * step
            if day > TODAY:
                body.append(f'<circle cx="{x + 7}" cy="{y + 7}" r="5.8" fill="none" stroke="{c["line"]}" stroke-width="1.2"/>')
                continue
            n = d["days"].get(day.isoformat(), 0)
            level = 0 if not n else 1 if n < 3 else 2 if n < 6 else 3 if n < 10 else 4
            glow = f'<circle cx="{x + 7}" cy="{y + 7}" r="10" fill="{c["steps"][level]}" opacity=".25"/>' if level > 1 else ""
            body.append(glow + f'<circle cx="{x + 7}" cy="{y + 7}" r="6.4" fill="{c["steps"][level]}"/>')
            if day == TODAY:
                body.append(f'<circle class="now" cx="{x + 7}" cy="{y + 7}" r="9" fill="none" stroke="{c["seen"]}" stroke-width="2"/>')
    total, run = sum(d["days"].values()), streak(d["days"])
    months = (TODAY.year - CASHFREE[0]) * 12 + TODAY.month - CASHFREE[1]
    first_fact = (run, "days in a row") if run >= 7 else (sum(d["langs"].values()), "public projects")  # a short streak says little
    facts = [first_fact, (f"{total:,}", f"contribution{'s' * (total != 1)} so far"),
             (d["merged"], "pull requests merged"), (months, "months at Cashfree")]
    for i, (big, small) in enumerate(facts):
        x, y = (20 + i % 2 * 190, 262 + i // 2 * 82) if tall else (548 + i % 2 * 156, 92 + i // 2 * 92)
        body += [T(x, y, big, 52, c["seen"] if i == 0 else c["ink"], True), T(x, y + 21, small, 14.5, c["soft"])]
    count = sum(d["langs"].values())
    by, bw, x = (418 if tall else 256), w - 2 * ox, ox
    body.append(T(ox, by - 12, "Main language of each project", 14.5, c["soft"]))
    body.append(f'<clipPath id="b"><rect x="{ox}" y="{by}" width="{bw}" height="14" rx="4"/></clipPath>')
    lx, ly = ox, by + 38
    for name, n in sorted(d["langs"].items(), key=lambda kv: (-kv[1], kv[0])):
        colour = LANG_COLOR.get(name, c["soft"])
        body.append(f'<rect clip-path="url(#b)" x="{x:.1f}" y="{by}" width="{bw * n / count - 2:.1f}" height="14" fill="{colour}"/>')
        x += bw * n / count
        wide = 30 + 8.2 * len(f"{name} {n}")
        if lx + wide > w - ox + 10:
            lx, ly = ox, ly + 25
        body.append(f'<circle cx="{lx + 5:g}" cy="{ly - 5}" r="5" fill="{colour}"/>' + T(lx + 16, ly, f"{name} {n}", 14.5, c["ink"]))
        lx += wide
    return svg(w, h, f"{total} contributions since 27 December 2026, {d['merged']} pull requests merged, {months} months at Cashfree", body,
               ".now{animation:n 2.4s ease-in-out infinite}@keyframes n{50%{opacity:.25}}")


# ---------- tech stack ----------
def stack(c, tall):
    w, x0, y = (400, 20, 26) if tall else (880, 176, 26)
    body, marks, css = [], [], ""
    for label, items in STACK:
        if tall:
            body.append(T(20, y + 18, label, 23, c["ink"], True))
            y += 30
        else:
            body.append(T(50, y + 28, label, 25, c["ink"], True))
            marks.append(y + 20)
        x = x0
        for name, icon, colour, *_ in items:
            wide = (49 if icon else 26) + sum(10.6 if ch.isupper() or ch in "+#" else 7.7 for ch in name)
            if x + wide > w - 14:
                x, y = x0, y + 55
            pins = "".join(f"M{x + k:g} {y - 4}V{y + 43}" for k in range(10, int(wide) - 5, 10))
            body.append(f'<path d="{pins}" stroke="#b07d23" stroke-width="3"/><rect x="{x:g}" y="{y}" width="{wide:g}" height="39" rx="4" fill="#24222e" stroke="#55526a"/>'
                        + (f'<path transform="translate({x + 11:g} {y + 10.5}) scale(.75)" d="{ICONS[icon]}" fill="{colour or c["ink"]}"/>' if icon else "")
                        + T(x + (37 if icon else 14), y + 25, name, 15.5, c["ink"]))
            x += wide + 9
        y += 62
    h = y + 5
    if marks:
        a, b = marks[0], marks[-1]
        body.insert(0, f'<path d="M34 {a}V{b}" stroke="{c["line"]}" stroke-width="2"/>'
                    + "".join(f'<circle cx="34" cy="{m}" r="5" fill="{c["bg"]}" stroke="{c["seen"]}" stroke-width="2.5"/>' for m in marks)
                    + f'<circle class="go" cx="34" cy="{a}" r="5" fill="{c["route"]}"/>')
        css = f".go{{animation:g 5s ease-in-out infinite alternate}}@keyframes g{{to{{transform:translateY({b - a}px)}}}}"
    return svg(w, h, "Tech stack. " + ". ".join(f"{l}: " + ", ".join(i[0] for i in items) for l, items in STACK), [panel(w, h, c)] + body, css)


# ---------- AI line ----------
def ai(c, tall, d):
    w, h = (400, 450) if tall else (880, 186)
    body = [BLUR, panel(w, h, c), T(24 if tall else 36, 46, "AI engineering: chips I'm plugging in", 27, c["ink"], True)]
    for i, (name, what, state, topics, fixed) in enumerate(AI_LINE):
        found = fixed + [r for r, t in sorted(d.get("topics", {}).items()) if topics & set(t) and r not in fixed]
        x, y = (76, 86 + i * 128) if tall else ((92, 390, 660)[i], 88)
        b = Board(c, x, y, 1)
        body.append(b.flat(f'<rect x="0" y="0" width="62" height="62" rx="4" fill="#3a1f6b" stroke="{c["route"]}" stroke-width="2"/>'))
        if found:
            body.append(b.flat(f'<rect class="glow" x="0" y="0" width="62" height="62" rx="12" fill="{c["seen"]}" opacity=".4" filter="url(#blur)"/>') + b.chip(8, 8, 46, 46, 16, "RAG", 20, hot=True))
        else:
            holes = "".join(f'<circle cx="{14 + k * 8.5}" cy="{14 + m * 8.5}" r="2"/>' for k in range(5) for m in range(5))
            ghost = b.face([(8, 8, 30), (54, 8, 30), (54, 54, 30), (8, 54, 30)], "none", f'stroke="{c["seen"]}" stroke-width="1.6" stroke-dasharray="4 4"')
            body.append(b.flat(f'<g fill="{c["route"]}">{holes}</g>') + f'<g class="drop" style="animation-delay:{-i * .8:.1f}s">{ghost}</g>')
        tx, ty = x + 72, y + 8
        shown = ", ".join(found[:2]) + (f" +{len(found) - 2}" if len(found) > 2 else "")
        body += [T(tx, ty, name, 23, c["ink"], True), T(tx, ty + 23, what.split(" with ")[0], 14.5, c["ink"]),
                 T(tx, ty + 45, f"{state}: {shown}"[:28] if shown else state, 14.5, c["seen"] if found else c["route"])]
    return svg(w, h, "AI engineering. " + "; ".join(f"{a}: {s}" for a, _, s, _, _ in AI_LINE), body,
               CITY_CSS + ".drop{animation:d 2.6s ease-in-out infinite}@keyframes d{50%{transform:translateY(9px)}}")


# ---------- project cards ----------
def box(c, x, y, w, h, label, hot=None):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="7" fill="{c["panel"]}" stroke="{hot or c["line"]}" stroke-width="2"/>'
            + T(x + w / 2, y + h / 2 + 6, label, 18, c["ink"], True, "middle"))


def mover(path, colour, secs, r=5.5, begin=0):
    return f'<circle class="go" r="{r}" fill="{colour}"><animateMotion dur="{secs}s" begin="{begin}s" repeatCount="indefinite" path="{path}"/></circle>'


def art_postman(c):
    best = "M44 104L140 118L262 118Q318 20 366 60"
    stops = [(44, 104, 1), (140, 118, 0), (262, 118, 0), (366, 60, 1)]
    return [f'<path d="M44 104L140 52L262 118M140 52Q250 -4 366 60" fill="none" stroke="{c["line"]}" stroke-width="2.5"/>',
            f'<path d="{best}" fill="none" stroke="{c["route"]}" stroke-width="4" stroke-linecap="round"/>',
            f'<path d="M150 118H254" stroke="{c["bg"]}" stroke-width="4" stroke-dasharray="3 9"/>'] + [
            f'<circle cx="{x}" cy="{y}" r="8" fill="{c["mark"] if end else c["bg"]}" stroke="{c["mark"] if end else c["seen"]}" stroke-width="3"/>' for x, y, end in stops] + [
            f'<circle cx="140" cy="52" r="15" fill="{c["bg"]}" stroke="{c["soft"]}" stroke-width="2.5"/>'
            f'<path d="M143 42l-8 11h8l-5 10" fill="none" stroke="{c["soft"]}" stroke-width="2.5" stroke-linejoin="round"/>',
            T(120, 28, "storm, avoided", 13.5, c["soft"], anchor="end"), T(88, 134, "road", 13.5, c["soft"], anchor="middle"),
            T(201, 142, "rail", 13.5, c["soft"], anchor="middle"), T(322, 106, "air", 13.5, c["soft"]), mover(best, c["ink"], 5)]


def art_sso(c):
    out = [f'<path d="M100 84H172M236 84C268 84 262 45 294 45M236 84C268 84 262 123 294 123" fill="none" stroke="{c["line"]}" stroke-width="2.5"/>',
           f'<circle cx="42" cy="84" r="13" fill="none" stroke="{c["route"]}" stroke-width="5"/>'
           f'<path d="M55 84h40m-9 0v11m-12 -11v8" fill="none" stroke="{c["route"]}" stroke-width="5" stroke-linecap="round"/>',
           mover("M100 84H236C268 84 262 45 294 45", c["route"], 3), mover("M100 84H236C268 84 262 123 294 123", c["route"], 3),
           box(c, 172, 58, 64, 52, "SSO", c["seen"])]
    for y, name in ((20, "Calculator"), (98, "Notes")):
        out.append(box(c, 294, y, 92, 50, name) + f'<rect class="lit" x="294" y="{y}" width="92" height="50" rx="7" fill="none" stroke="{c["route"]}" stroke-width="3"/>')
    return out


def art_food(c):
    out = []
    for i, name in enumerate(("Login", "Coupons", "Products", "Cart")):
        x = 24 + i * 93
        path = f"M205 52C205 84 {x + 41} 62 {x + 41} 96"
        out.append(f'<path d="{path}" fill="none" stroke="{c["line"]}" stroke-width="2.5"/>'
                   + mover(path, (c["route"], c["seen"], c["mark"], c["route"])[i], 2.4, 5, i * .6 - 2.4) + box(c, x, 96, 83, 40, name))
    return out + [box(c, 150, 16, 110, 38, "Web app", c["seen"])]


def art_chat(c):
    return [f'<path d="M32 14h92l20 20v108h-112z" fill="{c["panel"]}" stroke="{c["line"]}" stroke-width="2" stroke-linejoin="round"/>'
            f'<path d="M124 14v20h20" fill="none" stroke="{c["line"]}" stroke-width="2"/>',
            f'<rect class="lit" x="42" y="59" width="94" height="31" rx="4" fill="{c["route"]}" opacity=".45"/>'] + [
            f'<path d="M48 {34 + i * 16}h{n}" stroke="{c["soft"]}" stroke-width="4" stroke-linecap="round"/>' for i, n in enumerate((70, 82, 60, 82, 70, 46))] + [
            f'<path d="M146 75C190 75 184 106 214 106" fill="none" stroke="{c["route"]}" stroke-width="2.5" stroke-dasharray="5 6"/>',
            f'<rect x="232" y="18" width="154" height="38" rx="12" fill="{c["line"]}"/>', T(309, 43, "What does it say?", 18, c["ink"], True, "middle"),
            f'<rect x="216" y="74" width="154" height="62" rx="12" fill="{c["panel"]}" stroke="{c["route"]}" stroke-width="2"/>',
            f'<path d="M234 95h116M234 114h78" stroke="{c["ink"]}" stroke-width="4" stroke-linecap="round"/>']


def art_overdraw(c):
    picture = base64.b64encode((HERE / "overdraw.jpg").read_bytes()).decode()
    return [f'<clipPath id="k"><path d="M0 156V10a10 10 0 0 1 10-10H400a10 10 0 0 1 10 10V156z"/></clipPath>'
            f'<image clip-path="url(#k)" width="410" height="156" preserveAspectRatio="xMidYMid slice" href="data:image/jpeg;base64,{picture}"/>']


def art_flappy(c):
    pipes = "".join(f'<path d="M{x} 0V{t}M{x} {t + 66}V156" stroke="{c["seen"]}" stroke-width="34"/><path d="M{x - 22} {t - 5}h44M{x - 22} {t + 71}h44" stroke="{c["seen"]}" stroke-width="10"/>'
                    for x, t in ((130, 62), (250, 26), (365, 52)))
    way = "M48 70C80 40 105 95 130 95S210 60 250 59S330 100 365 85"
    return [f'<g opacity=".75">{pipes}</g><path d="{way}" fill="none" stroke="{c["soft"]}" stroke-width="2.5" stroke-dasharray="2 8" stroke-linecap="round"/>',
            f'<g><animateMotion dur="4s" repeatCount="indefinite" path="{way}"/><circle r="13" fill="{c["route"]}"/><circle cx="5" cy="-4" r="3" fill="{c["bg"]}"/><path d="M11 0l10 3-10 4z" fill="{c["mark"]}"/></g>']


CARDS = {
    "overdraw": ("Overdraw: One Last Job", "An arcade shooter where health is ammo.", "Five planets. Play it in the browser", "Godot · GDScript · Blender", art_overdraw),
    "flappy": ("Flappy Bird", "The classic, rebuilt for the browser.", "Made with the Cursor AI editor", "Next.js · TypeScript", art_flappy),
    "postman": ("Travelling Postman", "Plans mail routes for India Post.", "Won Smart India Hackathon, team of six", "Next.js · PostgreSQL · Mapbox · Python", art_postman),
    "sso": ("SSO system", "Sign in once, use two separate apps.", "Access tokens, refresh, Redis sessions", "Node.js · Express · Redis · JWT · Docker", art_sso),
    "food": ("Food ordering", "Each part runs as its own service.", "Four APIs behind one web app", "C# · ASP.NET Web API · SQL Server · JWT", art_food),
    "chatjot": ("ChatJot", "Ask your own PDFs a question.", "Finds the right passage, then answers", "Python · LangChain · FAISS · Gemini", art_chat),
}


def card(c, key):
    name, line1, line2, tech, art = CARDS[key]
    body = [panel(410, 268, c)] + art(c) + [
        f'<path d="M0 156H262l9 9H410" fill="none" stroke="#b07d23" stroke-width="2.5"/>', T(22, 190, name, 28, c["ink"], True),
        T(22, 213, line1, 15.5, c["ink"]), T(22, 233, line2, 15.5, c["ink"]), T(22, 255, tech, 13.5, c["soft"])]
    return svg(416, 276, f"{name}. {line1} {line2}. {tech}", body, ".lit{animation:l 3s linear infinite}@keyframes l{0%,55%{opacity:0}75%,90%{opacity:.6}100%{opacity:0}}")


# ---------- write everything ----------
def main():
    data = load()
    OUT.mkdir(exist_ok=True)
    files = {f"card-{k}": card(C, k) for k in CARDS}
    for tall in (False, True):
        end = "-phone" * tall
        files |= {f"hero{end}": hero(C, tall), f"ai{end}": ai(C, tall, data), f"stack{end}": stack(C, tall), f"live{end}": live(C, tall, data)}
    for name, text in files.items():
        (OUT / f"{name}.svg").write_text(text, encoding="utf-8", newline="\n")
    latest, new = data["latest"], ""
    if latest and TODAY - date.fromisoformat(latest["pushed"]) <= timedelta(60):  # stay quiet rather than look old
        new = f"**Working on now:** [{latest['name']}]({latest['url']})\n\n"
    page = (HERE / "README.template.md").read_text(encoding="utf-8").replace("{{LATEST}}\n\n", new)
    (HERE.parent / "README.md").write_text(page, encoding="utf-8", newline="\n")


main()
