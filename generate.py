#!/usr/bin/env python3
"""Builds the profile SVGs in assets/ from live GitHub data. Stdlib only.
Run: GH_TOKEN=... python3 generate.py"""
import base64, datetime as dt, json, math, os, urllib.request
import xml.etree.ElementTree as ET
from html import escape

LOGIN = "itxkarthik"
NAME = "Karthik Das P"
LAT, LON = 11.2588, 75.7804  # Kozhikode, for the window weather
PROJECTS = ["jobhunt", "swarmrail", "arbiterdb", "gaming-intelligence", "cognolith", "k3sNix"]
# Card text for repos whose GitHub description is empty.
DESCRIPTIONS = {"k3sNix": "Nix-aware K3s scheduling: places pods on nodes that already hold their Nix closure "
                          "and serves missing store paths from an in-cluster binary cache."}
# Infra tools GitHub can't measure as languages; shown in the tools grid without a percentage.
TOOLS = [("Kubernetes", "#326ce5"), ("Docker", "#2496ed"), ("Kafka", "#e6edf3"), ("Nix", "#7e7eff"),
         ("PostgreSQL", "#4169e1"), ("Linux", "#f2c14e")]
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")

CARD, LINE, TXT, DIM, GREEN = "#151b23", "#262c36", "#e6edf3", "#8b949e", "#7ee787"
NB = "\u00a0"
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"
SANS = "-apple-system,Segoe UI,Helvetica,Arial,sans-serif"

# ── 5x7 bitmap font: the pixel-studio lettering ───────────────────────────────
F = {k: v.split("|") for k, v in {
 "A": ".###.|#...#|#...#|#####|#...#|#...#|#...#", "B": "####.|#...#|#...#|####.|#...#|#...#|####.",
 "C": ".###.|#...#|#....|#....|#....|#...#|.###.", "D": "####.|#...#|#...#|#...#|#...#|#...#|####.",
 "E": "#####|#....|#....|####.|#....|#....|#####", "F": "#####|#....|#....|####.|#....|#....|#....",
 "G": ".###.|#...#|#....|#.###|#...#|#...#|.###.", "H": "#...#|#...#|#...#|#####|#...#|#...#|#...#",
 "I": ".###.|..#..|..#..|..#..|..#..|..#..|.###.", "J": "..###|...#.|...#.|...#.|...#.|#..#.|.##..",
 "K": "#...#|#..#.|#.#..|##...|#.#..|#..#.|#...#", "L": "#....|#....|#....|#....|#....|#....|#####",
 "M": "#...#|##.##|#.#.#|#.#.#|#...#|#...#|#...#", "N": "#...#|#...#|##..#|#.#.#|#..##|#...#|#...#",
 "O": ".###.|#...#|#...#|#...#|#...#|#...#|.###.", "P": "####.|#...#|#...#|####.|#....|#....|#....",
 "Q": ".###.|#...#|#...#|#...#|#.#.#|#..#.|.##.#", "R": "####.|#...#|#...#|####.|#.#..|#..#.|#...#",
 "S": ".####|#....|#....|.###.|....#|....#|####.", "T": "#####|..#..|..#..|..#..|..#..|..#..|..#..",
 "U": "#...#|#...#|#...#|#...#|#...#|#...#|.###.", "V": "#...#|#...#|#...#|#...#|#...#|.#.#.|..#..",
 "W": "#...#|#...#|#...#|#.#.#|#.#.#|#.#.#|.#.#.", "X": "#...#|#...#|.#.#.|..#..|.#.#.|#...#|#...#",
 "Y": "#...#|#...#|.#.#.|..#..|..#..|..#..|..#..", "Z": "#####|....#|...#.|..#..|.#...|#....|#####",
 "0": ".###.|#...#|#..##|#.#.#|##..#|#...#|.###.", "1": "..#..|.##..|..#..|..#..|..#..|..#..|.###.",
 "2": ".###.|#...#|....#|...#.|..#..|.#...|#####", "3": "####.|....#|....#|.###.|....#|....#|####.",
 "4": "...#.|..##.|.#.#.|#..#.|#####|...#.|...#.", "5": "#####|#....|####.|....#|....#|#...#|.###.",
 "6": ".###.|#....|#....|####.|#...#|#...#|.###.", "7": "#####|....#|...#.|..#..|.#...|.#...|.#...",
 "8": ".###.|#...#|#...#|.###.|#...#|#...#|.###.", "9": ".###.|#...#|#...#|.####|....#|....#|.###.",
 " ": ".....|.....|.....|.....|.....|.....|.....", ".": ".....|.....|.....|.....|.....|.....|..#..",
 ">": "#....|.#...|..#..|...#.|..#..|.#...|#....", "-": ".....|.....|.....|#####|.....|.....|.....",
 ":": ".....|..#..|.....|.....|.....|..#..|.....", "/": "....#|....#|...#.|..#..|.#...|#....|#....",
 "*": "..#..|#.#.#|.###.|#.#.#|..#..|.....|.....", "+": ".....|..#..|..#..|#####|..#..|..#..|.....",
 "!": "..#..|..#..|..#..|..#..|..#..|.....|..#..", "'": "..#..|..#..|.....|.....|.....|.....|.....",
}.items()}


def glyphs(s):
    return [F.get(ch, F[" "]) for ch in s.upper()]


def pix(s, x, y, scale, color):
    """Bitmap text as rects; horizontal runs merged so the SVG stays small."""
    out = []
    for gi, g in enumerate(glyphs(s)):
        gx = x + gi * 6 * scale
        for r, row in enumerate(g):
            c = 0
            while c < 5:
                if row[c] == "#":
                    e = c
                    while e < 5 and row[e] == "#":
                        e += 1
                    out.append(f'<rect x="{gx + c*scale:g}" y="{y + r*scale:g}" width="{(e-c)*scale}" height="{scale}" fill="{color}"/>')
                    c = e
                else:
                    c += 1
    return "".join(out)


def pix_w(s, scale):
    return len(s) * 6 * scale - scale


def svg(w, h, body, label):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'role="img" aria-label="{escape(label)}">{body}</svg>')


def card(w, h, fill=CARD):
    return f'<rect x="0.5" y="0.5" width="{w-1}" height="{h-1}" rx="8" fill="{fill}" stroke="{LINE}"/>'


def wrap(text, n):
    lines, cur = [], ""
    for word in (text or "").split():
        if len(cur) + len(word) + 1 > n and cur:
            lines.append(cur)
            cur = word
        else:
            cur = f"{cur} {word}".strip()
    return lines + ([cur] if cur else [])


def short(n):
    return f"{n/1000:.1f}K".replace(".0K", "K") if n >= 1000 else str(n)


def streaks(counts):
    """(current, best) runs of days with >0 contributions; today may still be 0."""
    best = run = 0
    for c in counts:
        run = run + 1 if c else 0
        best = max(best, run)
    cur, tail = 0, counts[:-1] if counts and counts[-1] == 0 else counts
    for c in reversed(tail):
        if not c:
            break
        cur += 1
    return cur, best


assert streaks([1, 1, 0, 1, 1, 1, 0]) == (3, 3) and streaks([1, 0, 1, 1]) == (2, 2) and streaks([]) == (0, 0)


# ── data ──────────────────────────────────────────────────────────────────────
def http(url, data=None, headers=None):
    req = urllib.request.Request(url, data=data, headers={"User-Agent": "profile-readme", **(headers or {})})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read(), r.headers.get_content_type()


Q = """query($login:String!){user(login:$login){
 bio location company avatarUrl(size:32) followers{totalCount}
 all:repositories(privacy:PUBLIC,ownerAffiliations:OWNER){totalCount}
 repos:repositories(privacy:PUBLIC,ownerAffiliations:OWNER,first:100,orderBy:{field:PUSHED_AT,direction:DESC}){nodes{
  name isFork description stargazerCount primaryLanguage{name color}
  languages(first:10,orderBy:{field:SIZE,direction:DESC}){edges{size node{name color}}}
  defaultBranchRef{target{...on Commit{history(first:3){nodes{messageHeadline}}}}}}}
 contributionsCollection{totalCommitContributions restrictedContributionsCount totalPullRequestContributions
  contributionCalendar{totalContributions weeks{contributionDays{date contributionCount contributionLevel}}}}}}"""


def fetch():
    tok = os.environ["GH_TOKEN"]
    body, _ = http("https://api.github.com/graphql", json.dumps({"query": Q, "variables": {"login": LOGIN}}).encode(),
                   {"Authorization": f"bearer {tok}", "Content-Type": "application/json"})
    res = json.loads(body)
    if "errors" in res:
        raise SystemExit(res["errors"])
    u = res["data"]["user"]
    try:
        w, _ = http(f"https://api.open-meteo.com/v1/forecast?latitude={LAT}&longitude={LON}&current=weather_code,is_day")
        cur = json.loads(w)["current"]
        u["weather"] = (cur["weather_code"], cur["is_day"])
    except Exception:  # weather is decoration; never fail the build over it
        u["weather"] = (1, 1)
    img, ctype = http(u["avatarUrl"])
    u["avatar"] = f"data:{ctype};base64,{base64.b64encode(img).decode()}"
    return u


# ── sections ──────────────────────────────────────────────────────────────────
def wordmark():
    """Cinematic-style ASCII name: 5x7 glyphs drawn as '$$' with a ':' drop shadow, in a terminal."""
    gl = glyphs(NAME)
    grid = [[c < 5 and g[r][c] == "#" for g in gl for c in range(6)] for r in range(7)]
    cols = len(grid[0])
    rows = []
    for r in range(8):
        s, sh = "", ""
        for c in range(cols):
            on = r < 7 and grid[r][c]
            shadow = not on and r > 0 and c > 0 and grid[r-1][c-1]
            s += "$$" if on else "  "
            sh += "::" if shadow else "  "
        rows.append((s, sh))
    cw, lh, top = 6, 13, 58
    W = cols * 2 * cw + 60
    H = top + 8 * lh + 46
    body = [card(W, H, "#0a0d14"), f'<rect x="1" y="1" width="{W-2}" height="29" rx="8" fill="#11161f"/><path d="M1 30H{W-1}" stroke="{LINE}"/>']
    body += [f'<circle cx="{20+i*16}" cy="15" r="5" fill="{c}"/>' for i, c in enumerate(["#ff5f57", "#febc2e", "#28c840"])]
    body.append(f'<text x="{W/2}" y="19" text-anchor="middle" font-family="{MONO}" font-size="11" fill="{DIM}">{LOGIN}@github: ~$ ./wordmark.sh --name</text>')
    body.append(f'<clipPath id="rv"><rect x="0" y="0" width="0" height="{H}"><animate attributeName="width" from="0" to="{W}" dur="2.2s" fill="freeze"/></rect></clipPath>'
                f'<g clip-path="url(#rv)" font-family="{MONO}" font-size="10" xml:space="preserve">')
    for i, (s, sh) in enumerate(rows):
        y = top + i * lh
        # NBSP, not spaces: SVG-in-<img> collapses ordinary whitespace and breaks the letters
        body.append(f'<text x="30" y="{y}" fill="#4b5563">{sh.replace(" ", NB)}</text><text x="30" y="{y}" fill="{TXT}">{s.replace(" ", NB)}</text>')
    py = top + 8 * lh + 18
    body.append(f'</g><text x="30" y="{py}" font-family="{MONO}" font-size="11" fill="{GREEN}">$ <tspan fill="{DIM}">backend &amp; systems engineer · go · distributed systems</tspan></text>')
    body.append(f'<rect x="30" y="{py+8}" width="7" height="12" fill="{GREEN}"><animate attributeName="opacity" values="1;0;1" dur="1s" repeatCount="indefinite"/></rect>')
    return svg(W, H, "".join(body), f"{NAME} in ASCII art")


def room(u, langs):
    P = 8
    o = []

    def R(x, y, w, h, c, extra="/>"):
        o.append(f'<rect x="{x*P:g}" y="{y*P:g}" width="{w*P:g}" height="{h*P:g}" fill="{c}"{extra}')

    def anim(attr):  # child animation, closes the rect
        return f">{attr}</rect>"

    code, day = u["weather"]
    rain = 51 <= code <= 67 or 80 <= code <= 82 or code >= 95
    cloudy = code >= 2
    sky = "#121a3a" if not day else "#5f7489" if rain else "#9fb3c8" if cloudy else "#7ec8f2"
    # wall, floor
    R(0, 0, 110, 40, "#272b47")
    for x in range(0, 110, 6):
        R(x, 0, 3, 40, "#2c3150")
    R(0, 39, 110, 1, "#3a2618")
    R(0, 40, 110, 16, "#5b3b29")
    for i, y in enumerate((43, 46, 49, 52)):
        R(0, y, 110, .25, "#4a3020")
        for x in range(7 + i * 9 % 18, 110, 18):
            R(x, y - 2.75, .25, 2.75, "#4a3020")
    # window + weather
    R(4, 4, 18, 16, "#14172b")
    R(5, 5, 16, 14, sky)
    if not day:
        R(15, 6.5, 2.5, 2.5, "#e8e6d0")
        for i, (sx, sy) in enumerate(((7, 7), (10, 13), (18, 15), (8, 16))):
            R(sx, sy, .4, .4, "#fff", anim(f'<animate attributeName="opacity" values="1;.2;1" dur="2.5s" begin="{i*.6}s" repeatCount="indefinite"/>'))
    elif not rain:
        R(15, 6.5, 3, 3, "#f6d34a")
    if cloudy:
        o.append('<g><animateTransform attributeName="transform" type="translate" values="0 0;24 0;0 0" dur="14s" repeatCount="indefinite"/>')
        R(7, 7, 4, 1, "#f4f6fb")
        R(6, 8, 6, 1, "#f4f6fb")
        o.append("</g>")
    if rain:
        for i, dx in enumerate((6.5, 9, 11.5, 14, 16.5, 19)):
            o.append(f'<rect x="{dx*P}" y="{6*P}" width="2" height="6" fill="#bcd3ea"><animate attributeName="y" from="{5*P}" to="{18*P}" dur="0.9s" begin="{i*0.15:.2f}s" repeatCount="indefinite"/></rect>')
    R(12.5, 5, 1, 14, "#14172b")
    R(5, 11.5, 16, 1, "#14172b")
    R(3, 20, 20, 1.5, "#6b4a32")
    # nameplate
    sc = 3
    tw = pix_w(NAME, sc)
    nx, ny = 48.5 * P - tw / 2, 3 * P
    o.append(f'<rect x="{nx-14:g}" y="{ny-10}" width="{tw+28}" height="{7*sc+20}" fill="#f4ecd0" stroke="#1a1d33" stroke-width="3"/>')
    o.append(pix(NAME, nx, ny, sc, "#26232b"))
    # monitor with scrolling commits
    R(36, 10, 25, 15, "#3b4058")
    R(37, 11, 23, 13, "#0b1424")
    R(47, 25, 3, 2, "#3b4058")
    R(44, 26.5, 9, .75, "#2c3044")
    lines = []
    for r in u["repos"]["nodes"][:3]:
        hist = ((r.get("defaultBranchRef") or {}).get("target") or {}).get("history", {}).get("nodes", [])
        lines += [("$ git log " + r["name"], DIM)] + [("> " + h["messageHeadline"][:30], GREEN) for h in hist[:2]]
    lines = lines or [("no recent public commits", GREEN)]
    lh = 12
    block = len(lines) * lh
    o.append(f'<clipPath id="scr"><rect x="{37*P+4}" y="{11*P+4}" width="{23*P-8}" height="{13*P-8}"/></clipPath><g clip-path="url(#scr)" font-family="{MONO}" font-size="9">')
    o.append(f'<g><animateTransform attributeName="transform" type="translate" from="0 0" to="0 {-block}" dur="{len(lines)*1.6:.1f}s" repeatCount="indefinite"/>')
    for k in range(2):
        for i, (t, c) in enumerate(lines):
            o.append(f'<text x="{37*P+8}" y="{11*P+16 + k*block + i*lh}" fill="{c}">{escape(t)}</text>')
    o.append("</g></g>")
    # desk, lamp, mug, chair
    R(43, 32, 11, 1.5, "#2f3344")
    R(48, 33.5, 1, 4, "#2f3344")
    R(45, 37.5, 7, .75, "#2f3344")
    R(30, 27, 38, 1.5, "#7a5236")
    R(30, 28.5, 38, .5, "#5e3e28")
    R(31, 29, 1.5, 11, "#5e3e28")
    R(65.5, 29, 1.5, 11, "#5e3e28")
    o.append(f'<polygon points="{31.5*P},{16*P} {35.5*P},{16*P} {38*P},{27*P} {29*P},{27*P}" fill="#f6d34a" opacity=".12"/>')
    R(32, 26, 3, 1, "#4a4f63")
    R(33, 16, 1, 10, "#5c6178")
    R(31, 13, 5, 3, "#f2c14e")
    R(32, 13, 3, 1, "#f7d77a")
    R(61, 24.5, 2, 2.5, "#e8e2d0")
    R(63, 25, .75, 1.5, "#e8e2d0")
    for i in range(2):
        R(61.5 + i, 22.5 - i, .4, 1, "#c9d1d9", f' opacity="0"' + anim(f'<animate attributeName="opacity" values="0;.7;0" dur="2s" begin="{i*0.7}s" repeatCount="indefinite"/>'))
    # plant
    R(22.5, 29, 1, 6.5, "#2f8f3a")
    for lx, ly in ((20, 30), (23.5, 31), (20.5, 32.5), (23.5, 28.5)):
        R(lx, ly, 2.5, 1, "#3fb950")
    R(20.5, 35, 5, 1, "#c8693d")
    R(21, 36, 4, 4, "#b5562e")
    # shelves: one book per language, trophies below
    R(70, 18, 20, .75, "#6b4a32")
    R(70, 27, 20, .75, "#6b4a32")
    for i, (n, col, _) in enumerate(langs[:8]):
        h = 3 + (i * 7 % 3) * .5
        R(71 + i * 2.2, 18 - h, 1.8, h, col or "#8b949e", anim(f"<title>{escape(n)}</title>"))
    for i in range(3):
        R(72 + i * 2.6, 24.5, 1.6, 1.3, "#f2c14e")
        R(72.5 + i * 2.6, 25.8, .6, 1.2, "#d9a632")
    # clock, local time at build
    now = dt.datetime.now(dt.timezone(dt.timedelta(hours=5, minutes=30)))
    R(83, 4, 4, 6, "#f4ecd0")
    R(82, 5, 6, 4, "#f4ecd0")
    cx, cy = 85 * P, 7 * P
    for ang, ln in (((now.hour % 12 + now.minute / 60) * 30, 10), (now.minute * 6, 15)):
        a = math.radians(ang - 90)
        o.append(f'<line x1="{cx}" y1="{cy}" x2="{cx + ln*math.cos(a):.1f}" y2="{cy + ln*math.sin(a):.1f}" stroke="#26232b" stroke-width="3"/>')
    # sleeping cat
    R(74, 37.5, 7, 2.5, "#e08a3c")
    R(80, 36.5, 3, 2.5, "#e08a3c")
    R(80, 36, .75, .75, "#e08a3c")
    R(82.25, 36, .75, .75, "#e08a3c")
    R(72, 38.75, 2, .75, "#e08a3c")
    for sx in (75.5, 77.5):
        R(sx, 37.5, .75, 2.5, "#c46f28")
    o.append(f'<g opacity="0">{pix("Z", 84*P, 32*P, 2, "#c9d1d9")}<animate attributeName="opacity" values="0;1;0" dur="3s" repeatCount="indefinite"/>'
             f'<animateTransform attributeName="transform" type="translate" values="0 8;0 -8" dur="3s" repeatCount="indefinite"/></g>')
    return svg(880, 448, "".join(o), f"{NAME}'s pixel studio")


def about(u):
    W, H = 880, 230
    o = [card(W, H), pix("> ABOUT", 24, 24, 2, GREEN),
         f'<text x="24" y="80" font-family="{SANS}" font-size="26" font-weight="700" fill="{TXT}">{escape(NAME)}</text>']
    for i, ln in enumerate(wrap(u["bio"], 72)[:3]):
        o.append(f'<text x="24" y="{112 + i*21}" font-family="{SANS}" font-size="15" fill="#c9d1d9">{escape(ln)}</text>')
    meta = f'{u["location"]} · {u["company"]} | {u["followers"]["totalCount"]} followers · {u["all"]["totalCount"]} repositories'
    o.append(f'<text x="24" y="200" font-family="{MONO}" font-size="11" fill="{DIM}">{escape(meta)}</text>')
    o.append(f'<rect x="712" y="44" width="142" height="142" fill="none" stroke="{TXT}" stroke-width="3"/>'
             f'<image x="717" y="49" width="132" height="132" href="{u["avatar"]}" image-rendering="pixelated" style="image-rendering:pixelated"/>')
    return svg(W, H, "".join(o), f"About {NAME}")


def hud(u, best):
    c = u["contributionsCollection"]
    stars = sum(r["stargazerCount"] for r in u["repos"]["nodes"] if not r["isFork"])
    third = (short(stars), "STARS") if stars else (short(c["contributionCalendar"]["totalContributions"]), "CONTRIBUTIONS")
    items = [(short(c["totalCommitContributions"] + c["restrictedContributionsCount"]), "COMMITS"),
             (short(c["totalPullRequestContributions"]), "PULL REQS"), third, (f"{best}D", "BEST STREAK")]
    o = [card(880, 84)]
    for i, (v, lab) in enumerate(items):
        x = 24 + i * 215
        o += [pix(v, x, 16, 4, TXT), pix(lab, x, 56, 2, DIM)]
    return svg(880, 84, "".join(o), "Commits, pull requests, " + third[1].lower() + " and best streak")


def header(t):
    w = pix_w(t, 3)
    return svg(880, 44, pix(t, 4, 12, 3, GREEN) + f'<path d="M{w+20} 22H876" stroke="{LINE}" stroke-width="2" stroke-dasharray="4 6"/>', t)


# GitHub language / tool name -> skillicons.dev id
ICON_IDS = {"Python": "py", "Go": "go", "TypeScript": "ts", "JavaScript": "js", "CSS": "css", "R": "r", "HTML": "html",
            "PLpgSQL": "postgres", "PostgreSQL": "postgres", "Kubernetes": "kubernetes", "Docker": "docker", "Dockerfile": "docker",
            "Kafka": "kafka", "Nix": "nix", "Linux": "linux", "Rust": "rust", "Shell": "bash", "Svelte": "svelte", "TeX": "latex",
            "QML": "qt", "Java": "java", "C": "c", "C++": "cpp", "HCL": "terraform"}


def icon(name):
    """Real logo as a data URI, or None so the caller falls back to a lettered tile."""
    if name not in ICON_IDS:
        return None
    try:
        body, _ = http(f"https://skillicons.dev/icons?i={ICON_IDS[name]}&theme=dark")
    except Exception:  # logos are decoration; never fail the build over them
        return None
    return f"data:image/svg+xml;base64,{base64.b64encode(body).decode()}" if len(body) > 256 else None


def stack(langs):
    """Wow-profile style tools grid: tile, name, share of public code, animated bar."""
    items = [(n, c, f"{p:.0f}% of public code", p) for n, c, p in langs[:8]] + [(n, c, "infra · daily driver", None) for n, c in TOOLS]
    W, cw, rh, top = 880, 210, 56, 62
    H = top + -(-len(items) // 4) * rh + 10
    o = [card(W, H, "#0a0e1a")]
    o += [f'<path d="M1 {y}H{W-1}" stroke="#ffffff" stroke-opacity=".03"/>' for y in range(20, H, 20)]
    o += [pix("> THE TOOLS", 24, 22, 2, GREEN),
          f'<text x="{W-24}" y="34" text-anchor="end" font-family="{MONO}" font-size="9" letter-spacing="2" fill="{DIM}">CHOSEN FOR THE WORK, NOT THE TREND</text>']
    for i, (n, col, sub, p) in enumerate(items):
        x, y = 24 + i % 4 * cw, top + i // 4 * rh
        col = col or DIM
        lum = sum(int(col[k:k+2], 16) * f for k, f in ((1, .299), (3, .587), (5, .114))) if len(col) == 7 else 0
        logo = icon(n)
        if logo:
            o.append(f'<image x="{x}" y="{y}" width="30" height="30" href="{logo}"/>')
        else:  # no logo known: lettered tile in the language colour
            ab = {"Kubernetes": "K8", "HTML": "H5", "PostgreSQL": "PG", "TypeScript": "TS", "JavaScript": "JS", "Shell": "SH"}.get(n, n[:2].upper())
            o.append(f'<rect x="{x+2}" y="{y+2}" width="26" height="26" rx="4" fill="{col}"/><text x="{x+15}" y="{y+19}" text-anchor="middle" font-family="{SANS}" font-size="9" font-weight="700" fill="{"#111" if lum > 150 else "#fff"}">{ab}</text>')
        o.append(f'<text x="{x+40}" y="{y+13}" font-family="{SANS}" font-size="13" fill="{TXT}">{escape(n)}</text><text x="{x+40}" y="{y+27}" font-family="{MONO}" font-size="9" fill="{DIM}">{sub}</text>')
        o.append(f'<rect x="{x}" y="{y+38}" width="170" height="2" fill="{LINE}"/>')
        if p is not None:
            bw = f"{max(170*p/100, 3):.1f}"
            o.append(f'<rect x="{x}" y="{y+38}" width="{bw}" height="2" fill="{col}"><animate attributeName="width" from="0" to="{bw}" dur="1.4s" begin="{i*0.12:.2f}s" fill="freeze"/></rect>')
    return svg(W, H, "".join(o), "Languages and tools")


def project(r):
    """One pixel card per repo, so each can link to its own repository."""
    cw, ch = 430, 168
    lang = r["primaryLanguage"] or {"name": "-", "color": DIM}
    col = lang["color"] or DIM
    o = [card(cw, ch), '<rect x="12" y="24" width="68" height="68" rx="4" fill="#1a2233"/>',
         pix(r["name"][0], 26, 30, 8, col)]  # first letter as a 5x7 pixel block, centred in the tile
    o.append(f'<text x="96" y="34" font-family="{MONO}" font-size="13" font-weight="700" fill="{TXT}">{escape(r["name"])}</text>')
    desc = r["description"] or DESCRIPTIONS.get(r["name"], "")
    lines = wrap(desc, 50)
    if len(lines) > 4:
        lines = lines[:3] + [lines[3][:47] + "..."]
    for k, ln in enumerate(lines):
        o.append(f'<text x="96" y="{56+k*15}" font-family="{SANS}" font-size="11" fill="#9198a1">{escape(ln)}</text>')
    if r["stargazerCount"]:
        o.append(pix(f"* {short(r['stargazerCount'])}", 96, 136, 2, GREEN))
    o.append(f'<rect x="{cw-110}" y="137" width="10" height="10" rx="2" fill="{col}"/><text x="{cw-94}" y="146" font-family="{MONO}" font-size="10" fill="{DIM}">{escape(lang["name"])}</text>')
    return svg(cw, ch, "".join(o), f'{r["name"]}: {desc}')


def activity(u, cur, best):
    cal = u["contributionsCollection"]["contributionCalendar"]
    weeks = cal["weeks"][-26:]
    lv = {"NONE": "#161b22", "FIRST_QUARTILE": "#0e4429", "SECOND_QUARTILE": "#006d32", "THIRD_QUARTILE": "#26a641", "FOURTH_QUARTILE": "#39d353"}
    o = [card(880, 200), pix("> ACTIVITY", 24, 24, 2, GREEN)]
    for wi, w in enumerate(weeks):
        for d in w["contributionDays"]:
            dow = dt.date.fromisoformat(d["date"]).isoweekday() % 7
            o.append(f'<rect x="{24+wi*13}" y="{58+dow*13}" width="11" height="11" fill="{lv[d["contributionLevel"]]}" opacity="0">'
                     f'<animate attributeName="opacity" from="0" to="1" dur=".3s" begin="{wi*0.04:.2f}s" fill="freeze"/></rect>')
    for k, (lab, val) in enumerate((("CURRENT STREAK", f"{cur} days"), ("BEST STREAK", f"{best} days"), ("LAST 12 MONTHS", f'{cal["totalContributions"]:,}'))):
        o.append(f'<text x="420" y="{66+k*44}" font-family="{MONO}" font-size="9" letter-spacing="1" fill="{DIM}">{lab}</text>'
                 f'<text x="420" y="{86+k*44}" font-family="{SANS}" font-size="18" font-weight="700" fill="{TXT}">{val}</text>')
    return svg(880, 200, "".join(o), "The last 26 weeks of contributions and streaks")


def main():
    u = fetch()
    sizes = {}
    for r in u["repos"]["nodes"]:
        if r["isFork"]:
            continue
        for e in r["languages"]["edges"]:
            s = sizes.setdefault(e["node"]["name"], [e["node"]["color"], 0])
            s[1] += e["size"]
    total = sum(v[1] for v in sizes.values()) or 1
    langs = sorted(((n, c, 100 * s / total) for n, (c, s) in sizes.items()), key=lambda t: -t[2])
    days = [d["contributionCount"] for w in u["contributionsCollection"]["contributionCalendar"]["weeks"] for d in w["contributionDays"]]
    cur, best = streaks(days)
    files = {"wordmark.svg": wordmark(), "room.svg": room(u, langs), "about.svg": about(u), "hud.svg": hud(u, best),
             "stack.svg": stack(langs), "projects-header.svg": header("> PROJECTS"),
             "activity.svg": activity(u, cur, best)}
    by = {r["name"]: r for r in u["repos"]["nodes"]}
    files.update({f"project-{n}.svg": project(by[n]) for n in PROJECTS if n in by})
    files["portfolio.svg"] = project({"name": "portfolio", "stargazerCount": 0, "primaryLanguage": {"name": "Website", "color": GREEN},
                                      "description": "My personal site: projects, experience and how to reach me. portfolio.daskartkik2004.workers.dev"})
    os.makedirs(OUT, exist_ok=True)
    for name, content in files.items():
        ET.fromstring(content)  # self-check: a malformed file would show as a broken image on GitHub
        with open(os.path.join(OUT, name), "w") as f:
            f.write(content)
    print("wrote", ", ".join(files))


if __name__ == "__main__":
    main()
