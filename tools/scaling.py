#!/usr/bin/env python3
"""Draw what a SPICE deck costs against its size: for each analysis two charts,
seconds and peak of memory over the number of devices, one mark a deck and a
colour a program, and the table of the decks of size.

    python3 tools/scaling.py RESULTS [OUT]

RESULTS holds what tools/scaling.sh measured: <program>.<round>.tsv (conform -o,
of which columns 5 and 6 are the simulator's own milliseconds and KiB),
<program>.<round>-<variant>.tsv, where the better of the two counts deck by deck,
<program>.version or <program>.missing, which says why there is none, and
`machine`. What is not measured this time is not drawn; where nothing is, the
section stays and says of which day it is. Without OUT the charts go to docs/scaling/ and
the section to README.md between `<!-- scaling:start -->` and
`<!-- scaling:end -->`; with OUT all goes there, the section as scaling.md.

The time of a deck is the median of its rounds. A wrong answer is no speed: its
mark is hollow and no line goes through it. Devices are counted in the text of
the deck, every subcircuit written out; .include is followed, a .lib section and
the loops of a script are not. A deck of several analyses counts under the last
of them in KINDS.
"""
import collections, datetime, html, math, re, statistics, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAMES = {"espice": "ESPice", "ngspice": "ngspice", "xyce": "Xyce", "vacask": "VACASK", "circuit-spice": "circuit-spice"}
KINDS = {"op": "op", "dc": "dc", "tf": "tf", "sens": "sens", "ac": "ac", "pz": "pz", "noise": "noise", "disto": "disto", "stb": "stb", "sp": "sp", "lin": "sp",
         "tran": "tran", "four": "four", "fft": "fft", "hb": "periodic", "pss": "periodic", "pac": "pac", "pnoise": "pnoise", "mc": "mc"}
TITLES = {"periodic": ".hb and .pss"}
LIGHT, DARK = ("#257de0", "#00b894", "#f2a600", "#ec4647", "#191919"), ("#338ced", "#00a888", "#d28e05", "#d9434f", "#efefef")  # no fifth hue is told from these four by every eye
SIZED = "netlist/sized/"


def lines(path, seen=()):
    """The statements of a deck and of what it includes, the title left out."""
    out = []
    for raw in path.read_text(errors="replace").split("\n")[0 if seen else 1:] if path.is_file() else []:
        if raw.startswith("+") and out:
            out[-1] += " " + raw[1:]
        elif raw.strip() and raw[0] not in "*$":
            out.append(raw.strip())
    full = []
    for line in out:
        m = re.match(r"\.inc(?:lude)?\s+[\"']?([^\"'\s]+)", line, re.I)
        full += lines(path.parent / m[1], (*seen, path)) if m and len(seen) < 6 else [line]
    return full


def count(path):
    """(devices, the words of its analyses)."""
    bodies, stack, kinds, control = {"": []}, [""], [], False
    for line in lines(path):
        words = line.lower().split()
        word = words[0]
        if word in (".control", ".endc"):
            control = word == ".control"
        elif word == ".subckt":
            stack.append(words[1])
            bodies[stack[-1]] = []
        elif word == ".ends" and len(stack) > 1:
            stack.pop()
        elif word.lstrip(".") in KINDS and (control or word[0] == "."):
            kinds.append(word.lstrip("."))
        elif not control and word[0].isalpha():
            bodies[stack[-1]].append(re.sub(r"\s*=\s*", "=", line.lower()).split())
    known = {}

    def size(name, deep=0):
        if name not in known:
            total = 0
            for words in bodies[name]:
                sub = next((w for w in reversed(words[1:]) if w in bodies), None) if words[0][0] == "x" and deep < 40 else None
                total += size(sub, deep + 1) if sub else 1
            known[name] = total
        return known[name]
    return size(""), kinds


RANK = ["right", "wrong", "none", "unsupported"]


def measured(results):
    """{program: {deck: (state, seconds, MiB)}}, state one of RANK; none: no answer. Over the rounds the median and the worst state, then the best variant."""
    rounds = {p: collections.defaultdict(lambda: collections.defaultdict(list)) for p in NAMES}
    for path in sorted(results.glob("*.*.tsv")):
        program, turn, _ = path.name.split(".")
        for line in path.read_text().splitlines():
            status, name, _, why, ms, kib = line.split("\t")
            state = "right" if status == "PASS" else "unsupported" if status == "SKIP" else "wrong" if "reported ok=0" in why else "none"
            rounds[program][name][turn.partition("-")[2]].append((state, float(ms) / 1e3, int(kib) / 1024))
    one = lambda r: (max((s for s, *_ in r), key=RANK.index), statistics.median(t for _, t, _ in r), statistics.median(m for *_, m in r))
    return {p: {n: min(map(one, variants.values()), key=lambda v: (RANK.index(v[0]), v[1])) for n, variants in decks.items()} for p, decks in rounds.items() if decks}


def ticks(low, high):
    """The powers of ten between them."""
    return [10.0 ** e for e in range(math.ceil(math.log10(low)), math.floor(math.log10(high)) + 1)]


def short(v):
    return f"{v:g}" if v < 1000 else f"{v / 1000:g}k"


def mark(shape, x, y, r):
    """A circle, a square, a triangle, a diamond or a cross: the program is told by more than its colour."""
    if shape == 0:
        return f"M{x - r:.1f} {y:.1f}a{r} {r} 0 1 0 {2 * r} 0a{r} {r} 0 1 0 {-2 * r} 0z"
    if shape == 1:
        return f"M{x - .9 * r:.1f} {y - .9 * r:.1f}h{1.8 * r:.1f}v{1.8 * r:.1f}h{-1.8 * r:.1f}z"
    if shape == 2:
        return f"M{x:.1f} {y - 1.1 * r:.1f}l{1.1 * r:.1f} {2 * r:.1f}h{-2.2 * r:.1f}z"
    if shape == 4:
        a, b = .38 * r, .72 * r
        return f"M{x - a:.1f} {y - a - b:.1f}h{2 * a:.1f}v{b:.1f}h{b:.1f}v{2 * a:.1f}h{-b:.1f}v{b:.1f}h{-2 * a:.1f}v{-b:.1f}h{-b:.1f}v{-2 * a:.1f}h{b:.1f}z"
    return f"M{x:.1f} {y - 1.25 * r:.1f}l{1.25 * r:.1f} {1.25 * r:.1f}l{-1.25 * r:.1f} {1.25 * r:.1f}l{-1.25 * r:.1f} {-1.25 * r:.1f}z"


def chart(title, unit, programs, points, column, span):
    """One panel, small enough to be read on a phone. points: {program: [(deck, devices, state, seconds, MiB)]}; span: the most devices in both panels of a pair."""
    w, h, left, right, top, bottom = 390, 330, 46, 12, 62, 40
    values = [p[column] for ps in points.values() for p in ps]
    x0, x1, y0, y1 = 0.8, 1.3 * max(10, span), min(values) / 1.5, 1.5 * max(20 * min(values), *values)
    X = lambda v: left + (w - left - right) * math.log(v / x0) / math.log(x1 / x0)
    Y = lambda v: h - bottom - (h - bottom - top) * math.log(v / y0) / math.log(y1 / y0)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-labelledby="t"><title id="t">{html.escape(title)}, {unit} against devices</title>',
           '<style>text{font:13px system-ui,-apple-system,"Segoe UI",sans-serif;fill:#0b0b0b}.m{fill:#52514e}.h{font-size:15px;font-weight:600}.bg{fill:#fcfcfb}.g{stroke:#e4e3df}'
           + "".join(f".f{i}{{fill:{c}}}.s{i}{{stroke:{c}}}" for i, c in enumerate(LIGHT))
           + ".s0,.s1,.s2,.s3,.s4{fill:none}.r{stroke:#fcfcfb;stroke-width:1.5}.d{opacity:.28}"
           "@media (prefers-color-scheme:dark){text{fill:#fff}.m{fill:#c3c2b7}.bg{fill:#1a1a19}.g{stroke:#33332f}.r{stroke:#1a1a19}"
           + "".join(f".f{i}{{fill:{c}}}.s{i}{{stroke:{c}}}" for i, c in enumerate(DARK)) + ".s0,.s1,.s2,.s3,.s4{fill:none}}</style>",
           f'<rect class="bg" width="{w}" height="{h}" rx="8"/><text class="h" x="14" y="24">{html.escape(title)}: {unit}</text>']
    at = 14
    for i, name in programs.values():
        out.append(f'<path class="f{i}" d="{mark(i, at + 5, 42, 4.5)}"/><text class="m" x="{at + 15}" y="47">{html.escape(name)}</text>')
        at += 22 + 6.8 * len(name) + 1.7 * sum(c.isupper() for c in name)
    for v in ticks(y0, y1):
        out.append(f'<path class="g" d="M{left} {Y(v):.1f}H{w - right}"/><text class="m" x="{left - 6}" y="{Y(v) + 4:.1f}" text-anchor="end">{short(v)}</text>')
    for v in ticks(x0, x1):
        out.append(f'<path class="g" d="M{X(v):.1f} {top}V{h - bottom}"/><text class="m" x="{X(v):.1f}" y="{h - bottom + 17}" text-anchor="middle">{short(v)}</text>')
    out.append(f'<text class="m" x="{(left + w - right) / 2}" y="{h - 7}" text-anchor="middle">devices</text>')
    middle, front = [], []
    for program, (i, name) in programs.items():
        aside, families = (i - 2) * 1.4, collections.defaultdict(list)  # the marks of one deck side by side
        for deck, devices, state, *cost in points.get(program, ()):
            x, y, sized = X(devices), Y(cost[column - 3]), deck.startswith(SIZED)
            tip = f"<title>{html.escape(name)}, {html.escape(deck[8:-3])}: {devices:,} devices, {cost[0]:.3g} s, {cost[1]:.0f} MiB{'' if state == 'right' else ', wrong answer'}</title>"
            kind = f"f{i} r" if state == "right" else f"s{i}"
            shape = f'd="{mark(i, x, y, 4 if "_unlike_" in deck else 5.5)}" stroke-width="2"' if sized else f'd="{mark(i, x + aside, y, 1.8)}" stroke-width="1"'
            (front if sized else out).append(f'<path class="{kind if sized else kind.replace(" r", "") + " d"}" {shape}>{tip}</path>')
            if sized and state == "right":
                families[re.sub(r"_\d+\.sp$", "", deck)].append((x, y))
        for family, line in families.items():
            if len(line) > 1:
                dash = ' stroke-dasharray="5 4"' if family.endswith("_unlike") else ""  # the circuit without equal cells
                middle.append(f'<path class="s{i}" stroke-width="2.5" stroke-linejoin="round"{dash} d="M{"L".join(f"{x:.1f} {y:.1f}" for x, y in sorted(line))}"/>')
    return "\n".join(out + middle + front) + "\n</svg>\n"


def told(seconds):
    return f"{seconds:.3f}" if seconds < 1 else f"{seconds:.2f}" if seconds < 10 else f"{seconds:.0f}"


def main():
    if len(sys.argv) < 2 or sys.argv[1].startswith("-"):
        sys.exit(__doc__)
    results, target = Path(sys.argv[1]), Path(sys.argv[2]) if len(sys.argv) > 2 else None
    today, found = datetime.date.today().isoformat(), measured(results)
    missing = {NAMES.get(p.stem, p.stem): " ".join(p.read_text().split())[:200] or "no reason told" for p in results.glob("*.missing")}
    if not found:
        why = "; ".join(f"{name} {w}" for name, w in missing.items()) or "the job ended before its first program"
        return section(None, f"**The run of {today} measured nothing ({why}). What follows is an older run's, of the day it names.**")
    programs = {p: (list(NAMES).index(p), NAMES[p]) for p in found}
    decks = {n: count(ROOT / "tests" / n) for n in sorted(set().union(*found.values())) if n.startswith("netlist/")}
    order = list(dict.fromkeys(KINDS.values()))
    groups = collections.defaultdict(list)
    for n, (devices, kinds) in decks.items():
        if kinds and devices:
            groups[max((KINDS[k] for k in kinds), key=order.index)].append(n)
    folder = target or ROOT / "docs/scaling"
    folder.mkdir(parents=True, exist_ok=True)
    for old in folder.glob("*.svg"):
        old.unlink()
    sections, left_out = [], []
    for kind in ["op", "dc", "ac", "tran"] + [k for k in order if k not in ("op", "dc", "ac", "tran")]:
        points = {p: [(n, decks[n][0], *found[p][n]) for n in groups[kind] if n in found[p] and found[p][n][0] in ("right", "wrong")] for p in programs}
        title = TITLES.get(kind, "." + kind)
        if sum(any(q[2] == "right" for q in ps) for ps in points.values()) < 2:
            left_out += [title] * bool(groups[kind])
            continue
        sizes = [q[1] for ps in points.values() for q in ps]
        for column, unit, name in ((3, "seconds", "time"), (4, "peak of memory, MiB", "memory")):
            (folder / f"{kind}-{name}.svg").write_text(chart(title, unit, programs, points, column, max(sizes)))
        tally = {p: collections.Counter(found[p][n][0] for n in groups[kind] if n in found[p]) for p in programs}
        at = "" if target else "docs/scaling/"
        said = "; ".join(f"{name} ran {t['right'] + t['wrong'] + t['none']}, {t['wrong']} wrong, {t['none']} without an answer, {t['unsupported']} not supported"
                         for t, name in ((tally[p], name) for p, (_, name) in programs.items()))
        floor = "The floor is the program itself, loaded: " + ", ".join(f"{name} {min(q[4] for q in points[p] if q[2] == 'right'):.0f} MiB" for p, (_, name) in programs.items() if any(q[2] == "right" for q in points[p]))
        text = [f"![{title}: seconds against devices]({at}{kind}-time.svg)", "", f"*{title}, seconds, {len(groups[kind])} decks. {said}.*", "",
                f"![{title}: peak of memory against devices]({at}{kind}-memory.svg)", "", f"*{title}, memory, the same decks. {said}. {floor}.*", ""]
        rows = [f"| `{n[len(SIZED):-3]}` | {decks[n][0]:,} | " + " | ".join(
            {"right": "{}, {:.0f}", "wrong": "wrong ({}, {:.0f})", "none": "no answer", "unsupported": "-"}[s[0]].format(told(s[1]), s[2]) for s in (found[p].get(n, ("unsupported", 0, 0)) for p in programs)) + " |"
            for n in sorted(groups[kind], key=lambda n: decks[n][0]) if n.startswith(SIZED)]
        if rows:
            text += ["<details><summary>The decks of size: seconds, MiB</summary>", "", "| Deck | Devices | " + " | ".join(name for _, name in programs.values()) + " |",
                     "|---|---:|" + "---:|" * len(programs), *rows, "", "</details>", ""]
        sections += text
    start = {name: [found[p][n][1] for n in groups["op"] if decks[n][0] < 10 and found[p].get(n, "x")[0] == "right"] for p, (_, name) in programs.items()}
    version = lambda p: (results / f"{p}.version").read_text().strip() if (results / f"{p}.version").is_file() else "version not told"
    machine = (results / "machine").read_text().strip() if (results / "machine").is_file() else "an unnamed machine"
    rounds = len({p.name.split(".")[1].partition("-")[0] for p in results.glob("*.*.tsv")})
    block = "\n".join([
        f"Measured {today} on {machine}: every program on the same machine, one after another, one run at a time"
        + (f", the median of {rounds} runs" if rounds > 1 else ", one run each") + ".", "",
        *[f"- {name}: {version(p)}" for p, (_, name) in programs.items()],
        *[f"- **{name} is missing in the run of {today}**: {why}" for name, why in missing.items()], "",
        "Seconds are the whole process, the reading of the deck too. A start alone costs, by the median `.op` of under 10 devices, "
        + ", ".join(f"{name} {1000 * statistics.median(v):.0f} ms" for name, v in start.items() if v) + ": to the left of 100 devices that is what one sees. "
        "Memory is the peak resident set. A full mark is a right answer, a hollow one a wrong answer, which is no speed; a deck without an answer has no mark and is counted under each picture. "
        "The large marks on a line are one circuit in several sizes (`tests/netlist/sized/`), the faint ones the rest of the suite. "
        "The dashed line is the same circuit with no two transistors alike: equal cells flatter whoever computes them together, and a real netlist has few.", "",
        *sections, *([f"No chart, for fewer than two of these programs have a right answer there: {', '.join(left_out)}."] if left_out else [])])
    if target:
        (folder / "scaling.md").write_text(block + "\n")
    else:
        section(block)


def section(block, note=None):
    """The README's section as `block`, or the one that stands with `note` on top."""
    text = (ROOT / "README.md").read_text()
    head, start, rest = text.partition("<!-- scaling:start -->\n")
    stands, end, tail = rest.partition("\n<!-- scaling:end -->")
    assert start and end, "README.md has no scaling marks"
    (ROOT / "README.md").write_text(head + start + (block or note + "\n\n" + re.sub(r"\A\*\*The run of .*?\*\*\n\n", "", stands)) + end + tail)


if __name__ == "__main__":
    main()
