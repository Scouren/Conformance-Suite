#!/usr/bin/env python3
"""Run a deck in any of several simulators and judge the answer along its axis,
one `ok=` line per check: rawcheck.py's twin for programs that take steps of
their own, or read another dialect.

    python3 axischeck.py PROGRAM 'COMMAND' ['COMMAND without RAW']
    python3 axischeck.py --selftest

PROGRAM is ngspice, espice, xyce, vacask, or any other that reads the deck as
it stands. Where it does not read the deck's dialect, SPRack
(https://github.com/Scouren/SPRack, `import sprack`) writes the netlist first;
a deck it cannot write is not supported by this program: exit 77. The command
runs under `sh` in a scratch copy of the deck's directory, with DECK, RAW and
TOKENIZER as in rawcheck.py, behind `conform -u`, so the time and the memory
in conform's results are the simulator's alone: neither SPRack's nor this
script's. RELTOL in the environment takes the place of the deck's own `reltol`,
to compare programs at one accuracy. RAW is unset where Xyce prints what is compared to a file of its own.

What is compared: every stored value of a plot the program writes under a
name known here, at the stored point of the axis, by a straight line between
the program's own points, to atol + rtol |value|. In a transient the tolerance
is of the wave's highest value, and a value may stand within a hundredth of the
run beside its time: the stored tolerances were made for one program at its own
steps. Never compared: the total of a noise, which is each program's own rule
between the points. Where nothing can be compared the test is skipped, and so
is a deck that must be refused, a fault no translation keeps.
"""
import bisect, glob, json, math, os, re, struct, subprocess, sys

import rawcheck

PLOTS = {  # Xyce's and VACASK's names of a plot -> the suite's
    "ac small signal analysis": "ac analysis", "small-signal noise analysis": "noise spectral density curves",
    "noise analysis": "noise spectral density curves", "harmonic balance analysis": "harmonic balance",
    "periodic steady state trap": "periodic steady state", "pss periodic noise analysis": "periodic noise analysis",
    "pac small signal analysis": "periodic ac analysis", "ac stability analysis": "loop stability analysis",
    "dc transfer function analysis": "transfer function"}
COLUMNS = {"onoise": "onoise_spectrum", "pnoise_density": "onoise_spectrum", "hbnoise_density": "onoise_spectrum",
           "loop_gain": "w", "loop_gain_forward": "wf", "loop_gain_reverse": "wr"}
SWEEP = re.compile(r"sweep\d*|v\(v-sweep\)|i\(i-sweep\)|(temp|res|param)-sweep")
RANDOM = re.compile(r"\b(trnoise|trrandom|a?gauss|a?unif|limit)\b", re.I)  # another draw each run
XYCE_PRINTS = re.compile(r"(?im)^\.(noise|hb|lin|print)\b")


def spelt(name):
    """A column's name, one for all programs: v(out), i(v1), v(onoise_spectrum)."""
    n = name.lower().replace(":", ".")
    if n in ("time", "frequency") or SWEEP.fullmatch(n):
        return "sweep" if SWEEP.fullmatch(n) else n
    n = re.sub(r"^(?:v\()?(.+?)(?:#branch|\.flow\(br\))\)?$", r"i(\1)", n)
    n = re.sub(r"^v\((.*)\)$", r"\1", n)
    if "output_impedance" in n:
        n = "output_resistance"
    n = COLUMNS.get(n, n)
    return n if re.match(r"i\(|tf\(|zin\(", n) else f"v({n})"


def titled(name):
    """A plot's name, the values of its steps as numbers in one order: `operating point (rv=1000)`."""
    base, _, steps = name.lower().partition(" (")
    base = PLOTS.get(base, base)

    def number(v):
        try:
            return f"{float(v):g}"
        except ValueError:
            return v
    pairs = sorted(re.findall(r"([^\s=,]+)=([^\s,)]+)", steps))
    return base + (" (" + ", ".join(f"{k}={number(v)}" for k, v in pairs) + ")" if pairs else "")


def folded(plots):
    """rawcheck's plots of any program under the suite's names, the axis first. A `.tf` names its source: a deck may have two."""
    out = []
    for name, cols, rows, cplx, tab in plots:
        low = [c.lower() for c in cols]
        step = re.match(r"(?i)step analysis: step \d+ of \d+ params:((?:\s+name = \S+ value = \S+)+)\s+(.*)", name)  # Xyce's
        if step:
            name = step[2] + " (" + ", ".join("=".join(p) for p in re.findall(r"name = (\S+) value = (\S+)", step[1])) + ")"
        name = titled(name)
        if name.startswith(("dc transfer characteristic", "operating point")):
            # Xyce writes .op as a sweep of one point, a sweep of a parameter under the parameter's name; VACASK a .dc as an operating point over `sweep1`.
            if name.startswith("dc") and rows > 1 and "(" not in cols[0]:
                low[0] = "sweep"
            swept = [i for i, c in enumerate(low) if SWEEP.fullmatch(c)]
            steps = name.partition(" (")[1:]
            if swept and (rows > 1 or re.fullmatch(r"sweep\d+", low[swept[0]])):
                name = "dc transfer characteristic" + "".join(steps)
            else:
                name = "operating point" + "".join(steps)
                keep = [i for i in range(len(low)) if i not in swept]
                low, tab = [low[i] for i in keep], [[r[i] for i in keep] for r in tab]
        if "onoise" in low and "gain" in low:  # VACASK: power densities and the power gain
            o, g = low.index("onoise"), low.index("gain")
            tab = [r[:o] + [abs(r[o]) ** 0.5] + r[o + 1:] + [abs(r[o] / r[g]) ** 0.5 if r[g] else math.inf] for r in tab]
            low = low + ["inoise_spectrum"]
        if name == "transfer function":
            source = next((m[1] for c in low if (m := re.fullmatch(r"(?:v\()?(.+?)#input_impedance\)?", c))), "")
            tf = {f"tf({source})" if "transfer_function" in c else f"zin({source})" if "#input" in c else spelt(c): i for i, c in enumerate(low)}
            out.append((name, low[0], tf, tab))
            continue
        out.append((name, spelt(low[0]), {n: i for i, c in enumerate(low) if not re.search(r"_int\d+$|#", (n := spelt(c))[2:-1])}, tab))
    return out


def printed(path, row=r"\s*\d+\s"):
    """(the header's names, the rows) of a table Xyce prints."""
    lines = open(path, encoding="utf-8").read().splitlines()
    return re.split(r"\s{2,}", lines[0].strip()), [[float(x) for x in l.split()] for l in lines if re.match(row, l)]


def xyce_tables(folder):
    """What Xyce writes to no raw file: noise, harmonic balance, S-parameters and Fourier tables."""
    out = []
    for path in sorted(glob.glob(folder + "/*")):
        if path.endswith("/noise.txt"):  # mean squares
            out.append(("noise spectral density curves", "frequency", {"v(onoise_spectrum)": 1, "v(inoise_spectrum)": 2},
                        [[complex(r[1]), complex(r[2] ** 0.5), complex(r[3] ** 0.5)] for r in printed(path)[1]]))
        elif path.endswith(".HB.FD.prn"):  # two-sided: the amplitudes of the others are twice as large
            names, rows = printed(path)
            names = [spelt(m[1]) for n in names if (m := re.fullmatch(r"Re\((.+)\)", n))]
            out.append(("harmonic balance", "frequency", {n: i + 1 for i, n in enumerate(names)},
                        [[complex(r[1])] + [abs(complex(*r[k:k + 2])) * (2 if r[1] > 0 else 1) + 0j for k in range(2, len(r), 2)] for r in rows if r[1] >= 0]))
        elif re.search(r"\.s\d+p$", path):
            rows = printed(path, r"\s*[\d.]+e")[1]
            n = round(((len(rows[0]) - 1) / 2) ** 0.5)
            out.append(("sp analysis", "frequency", {f"v(s_{i + 1}_{j + 1})": 1 + n * i + j for i in range(n) for j in range(n)},
                        [[complex(r[0])] + [complex(*r[k:k + 2]) for k in range(1, len(r), 2)] for r in rows]))
        elif re.search(r"\.four\d+$", path):
            out += fourier(open(path, encoding="utf-8").read())
    return out


def fourier(text):
    """The tables `.four` prints, ngspice's and Xyce's; the first also as `fourier analysis`, the name in a deck that has one."""
    out = []
    for of, table in re.findall(r"Fourier analysis for (\S+):(.*?)(?=Fourier analysis for|\Z)", text, re.S):
        rows = [[complex(float(x)) for x in l.split()] for l in table.splitlines() if re.fullmatch(r"\s*\d+(\s+[-+.\de]+){5}\s*", l)]
        if rows:
            out.append((f"fourier analysis {of.lower()}", "v(harmonic)", {"v(harmonic)": 0, "v(frequency)": 1, "v(magnitude)": 2, "v(phase_deg)": 3}, rows))
    return [("fourier analysis", *p[1:]) for p in out[:1]] + out


def sample(rows, xs, i, t):
    """Column i at t of the axis xs."""
    if not xs[0] <= t <= xs[-1]:
        end = 0 if t < xs[0] else -1
        if abs(xs[end] - t) <= 1e-6 * max(abs(t), 1e-9):
            return rows[end][i]
        raise ValueError(f"the axis does not reach {t:.6g}")
    k = min(max(bisect.bisect_right(xs, t), 1), len(xs) - 1)
    a, b = rows[k - 1][i], rows[k][i]
    return a if xs[k] == xs[k - 1] else a + (t - xs[k - 1]) / (xs[k] - xs[k - 1]) * (b - a)


def beside(want, rows, xs, i, t, span):
    """How far `want` is from the curve of column i within `span` of t."""
    ends = [sample(rows, xs, i, min(max(s, xs[0]), xs[-1])).real for s in (t - span, t + span)]
    ys = ends + [r[i].real for r in rows[bisect.bisect_left(xs, t - span):bisect.bisect_right(xs, t + span)]]
    return max(min(ys) - want.real, want.real - max(ys), 0)


def roots(want, plot):
    """Poles or zeros in any order, each stored one matched to the nearest left."""
    out = []
    for kind in ("pole", "zero"):
        stored = [(rawcheck.scalar(v), c) for n, c in want["columns"].items() if kind in n.lower() for v in c["values"]]
        if not any(kind in n.lower() for n in want["columns"]):
            continue
        had = [row[i] for n, i in plot[2].items() if kind in n for row in plot[3]]
        if len(had) != len(stored):
            out.append((f"{kind}s", False, f"got={len(had)} want={len(stored)}"))
            continue
        off, same = [], {(c["rtol"], c["atol"]) for _, c in stored}
        if len(same) == 1 and all(rawcheck.close(g, w, *next(iter(same))) for g, w in rawcheck.paired(had, [z for z, _ in stored])):
            stored, had = [], []
        for z, c in stored:
            near = min(had, key=lambda y: abs(y - z))
            had.remove(near)
            if not rawcheck.close(near, z, c["rtol"], c["atol"]):
                off.append(f"got={near:.6g} want={z:.6g}")
        out.append((f"{kind}s", not off, off[0] if off else "got=every root"))
    return out


def along(want, plot):
    """[(label, ok, detail)] of one stored plot against the program's."""
    name, axis = titled(want["name"]), want.get("axis") or {}
    if name == "integrated noise":
        return []
    if want["match"] == "unordered":
        return roots(want, plot)
    _, of, cols, rows = plot
    at = axis.get("values")
    if not want["columns"]:  # an oscillator: its frequency
        got = [rows[r][0].real for r in want.get("row_indices") or range(len(at or []))]
        bad = [(g, w) for g, w in zip(got, at or []) if not rawcheck.close(g, w, axis["rtol"], axis["atol"])]
        return [(f"{name}:{of}", not bad, f"got={bad[0][0]:.9g} want={bad[0][1]:.9g}" if bad else "")] if at else []
    xs = [r[0].real for r in rows]
    # A sweep of as many points is the same sweep, compared point by point: it may fall, or be nested.
    rising = bool(at) and len(xs) > 1 and all(a <= b for a, b in zip(xs, xs[1:])) and \
        not (name.startswith("dc ") and len(rows) == (want.get("row_count") or len(at)))
    timed, spectral = axis.get("name") == "time", axis.get("name") == "frequency"
    out = []
    for column, c in want["columns"].items():
        side = re.fullmatch(r"tf_h(-?\d+)", column)  # a sideband of the output, which is `out` in every deck here
        i = next((cols[n] for n in ((f"v(out)_h{side[1]}", f"v(out;{side[1]})") if side else (spelt(column),)) if n in cols), None)
        if i is None or None in c["values"]:
            continue
        stored = [rawcheck.scalar(v) for v in c["values"]]
        if not (at or want.get("row_indices")) and not name.startswith("operating point") and len(rows) != len(stored):
            continue
        size = c.get("magnitude") or name.startswith("harmonic balance")  # the suite stores the amplitude
        peak = max(map(abs, stored)) if timed else 0
        met, bad, off, most = 0, None, 0.0, max(map(abs, stored)) or 1.0
        for k, w in enumerate(stored):
            if rising and timed and at[k] < xs[0] <= at[k] + (xs[-1] - xs[0]) / 100:
                continue  # ngspice writes no row at 0 under UIC
            if rising and spectral:
                n = bisect.bisect_left(xs, at[k])
                if not any(abs(x - at[k]) <= 1e-6 * abs(at[k]) for x in xs[max(n - 1, 0):n + 1]):
                    continue  # a grid of its own
            met += 1
            try:
                got = sample(rows, xs, i, at[k]) if rising else rows[(want.get("row_indices") or range(len(rows)))[k]][i]
            except (ValueError, IndexError) as e:
                bad = f"got={e or 'too few rows'}"
                break
            got = got * got if column.endswith("noise_density") else got  # stored in V^2/Hz
            got, w = (complex(abs(got)), complex(abs(w))) if size else (got, w)
            tolerance = c["atol"] + c["rtol"] * max(peak, abs(w))
            far = abs(got - w)
            off = max(off, far / most)
            if rising and timed and far > tolerance:
                far = beside(w, rows, xs, i, at[k], (xs[-1] - xs[0]) / 100)
            if not far <= tolerance:
                bad = f"[{at[k] if at else k}] got={got:.9g} want={w:.9g}"
                break
        if met:
            out.append((f"{name}:{column}", bad is None, bad or f"got={met} points, the farthest {off:.1e} of the greatest value off"))
    return out


def judge(oracle, plots, said, deck):
    """[(label, ok, detail)] of all that can be compared. The first plot of a name counts, as in ngspice's raw file."""
    exp, found, out = oracle["expect"], {}, []
    for p in plots:
        if p[3] and p[0] != "transfer function":
            found.setdefault(p[0], p)
    sources = iter(re.findall(r"(?im)^\.tf\s+(?:v\([^)]*\)|\S+)\s+(\S+)", deck))
    wanted = list(exp.get("plots") or [])
    for c in exp.get("checks") or []:
        if c["kind"] == "pole_zero_sets":
            kinds = ("pole",) if re.search(r"(?im)^\.pz\b.*\bpol\s*$", deck) else ("pole", "zero")
            wanted.append({"name": c["plot"], "match": "unordered", "columns": {k: {"values": c[k + "s"], "rtol": c["rtol"], "atol": c["atol"]} for k in kinds}})
    for want in wanted:
        name = titled(want["name"])
        have = found.get(name)
        if not have and name.startswith("dc ") and len((want.get("axis") or {}).get("values") or [0]) == 1:
            have = found.get("operating point")
        if name == "transfer function":
            of = next(sources, "").lower()
            have = next((p for p in plots if p[0] == name and (f"tf({of})" in p[2] or "tf()" in p[2])), None)
            if have:
                plots = [p for p in plots if p is not have or f"tf({of})" in p[2]]  # ESPice names no source: its plots stand in the order of the cards
                named = {f"tf({of})": "v(transfer_function)", "tf()": "v(transfer_function)", f"zin({of})": "v(input_resistance)"}
                have = (*have[:2], {named.get(n, n): i for n, i in have[2].items()}, have[3])
                want = dict(want, columns={re.sub(r"(?i)^.*#input_impedance.*$", "input_resistance", n): c for n, c in want["columns"].items()})
        if have:
            out += along(want, have)
        elif want["match"] == "unordered" and not any(c["values"] for c in want["columns"].values()):
            out.append((f"{name} rows (unordered)", True, "got=none"))
    for c in exp.get("checks") or []:
        label = f"{c['kind']} {c.get('name') or c.get('column') or ''}".strip()
        if c["kind"] == "measure" and re.search(rf"(?im)^\s*{re.escape(c['name'])}\s*=", said):
            out.append((label, *rawcheck.measure(said, c)))
        elif c["kind"] in rawcheck.PLOT_CHECKS and c["kind"] not in ("pole_zero_sets", "axis_bounds"):  # the bounds hold for one program's steps
            p = found.get(titled(c.get("plot") or "Fourier Analysis"))
            need = {spelt(c[k]) for k in ("column", "axis") if k in c}
            if p and need <= {p[1], *p[2]}:
                table = (c.get("plot") or "Fourier Analysis", [p[1]] + [n for n in p[2] if n != p[1]], len(p[3]), False,
                         [[r[0]] + [r[i] for n, i in p[2].items() if n != p[1]] for r in p[3]])
                bare = {k: spelt(c[k]) for k in ("column", "axis") if k in c}
                if c["kind"] == "fourier_thd":
                    table = (table[0], [n[2:-1] if n.startswith("v(") else n for n in table[1]], *table[2:])
                try:
                    out.append((label, *rawcheck.PLOT_CHECKS[c["kind"]](dict(c, **bare), [table])))
                except (KeyError, ValueError, TypeError, ZeroDivisionError) as e:
                    out.append((label, False, f"got={e}"))
    return out


def translated(text, own, to):
    """SPRack's netlist of a deck, or the reason why there is none (exit 77). The suite's ngspice decks hold cards that only
    HSPICE has (`.hb`, `.alter`): a deck whose unread lines are all cards is read as HSPICE's, at ngspice's 27 degrees."""
    import sprack

    def read(text, frm):
        netlist = sprack.translate(text, frm=frm, to=to, strict=False)
        return netlist, [" ".join(e.message.split()) for e in netlist.report if e.severity == "error"]
    netlist, wrong = read(text, own)
    if own == "ngspice" and wrong and all("comment: ." in w for w in wrong):
        title, _, body = text.partition("\n")
        again = read(f"{title}\n.temp 27\n.options tnom=27\n{body}", "hspice")
        netlist, wrong = again if not again[1] else (netlist, wrong)
    return skip(f"SPRack: {wrong[0]}") if wrong else str(netlist)


def fewer(text, oracle):
    """A netlist of VACASK that saves the stored columns alone, for without a `save` it writes every inner node: 2 GB for 4,000 inverters."""
    names = [m for p in oracle["expect"].get("plots") or [] for c in p["columns"] if (m := re.fullmatch(r"([vi])\((.+)\)", spelt(c)))]
    where = {"i": r"(?im)^(%s) \(", "v": r"(?im)^\S+ \((?:[^()\n]* )?(%s)(?: [^()\n]*)?\)"}  # as it is written there: a source Vdd may stand on a node vdd
    said = [f"{m[1]}({s[1]})" for m in names if (s := re.search(where[m[1]] % re.escape(m[2]), text))]
    return re.sub(r"(?m)^control$", "control\nsave " + " ".join(dict.fromkeys(said)), text, count=1) if said else text  # a spectrum is no node


def skip(why):
    print(why, file=sys.stderr)
    sys.exit(77)


def scratch(src, work):
    """A folder with links to all that lies beside the deck, among links to its neighbours: a deck may include `../x`."""
    here, kind = os.path.dirname(src), os.path.basename(os.path.dirname(src))
    tree = os.path.join(work, "tree")
    os.makedirs(os.path.join(tree, kind))
    for folder, to in ((os.path.dirname(here), tree), (here, os.path.join(tree, kind))):
        for e in os.listdir(folder):
            if not os.path.lexists(os.path.join(to, e)) and os.path.join(folder, e) != src:
                os.symlink(os.path.join(folder, e), os.path.join(to, e))
    return os.path.join(tree, kind)


def answer(program, command, plain, text, folder, env):
    """Run COMMAND on a netlist in `folder`: (exit status, what it said, its plots under the suite's names)."""
    env = dict(env, DECK="deck.x." + ("sim" if program == "vacask" else "sp"), RAW=os.path.join(folder, "result.raw"))
    if program == "xyce" and XYCE_PRINTS.search(text):
        del env["RAW"]
        text = re.sub(r"(?im)^\.print (tran|dc|ac)\b(?! *format)", r".print \1 format=raw file=result.raw", text)
        text = re.sub(r"(?im)^\.print noise\b.*\n", "", text)
        end = text.lower().rindex("\n.end") + 1
        more = [p for k, p in (("noise", ".print noise file=noise.txt onoise inoise\n"), ("hb", ".print hb file=hb.txt v(*)\n")) if re.search(rf"(?im)^\.{k}\b", text)]
        text = text[:end] + "".join(more) + text[end:]
    with open(os.path.join(folder, env["DECK"]), "w", encoding="utf-8") as f:
        f.write(text)

    def run(args):
        p = subprocess.run(args, cwd=folder, env=env, stdin=subprocess.DEVNULL, capture_output=True)
        return p.returncode, p.stdout.decode(errors="replace") + p.stderr.decode(errors="replace")
    before = set(os.listdir(folder))
    rc, said = run([env["CONFORM_EXE"], "-u", command] if "CONFORM_EXE" in env else ["sh", "-c", command])
    raws = sorted(f for f in set(os.listdir(folder)) - before if f.endswith(".raw"))
    raw = b"".join(open(os.path.join(folder, f), "rb").read() for f in raws)
    if rc:
        return rc, said, []
    if plain:
        env.pop("RAW", None)
        said += run(["sh", "-c", plain])[1]
    if program == "xyce":  # it titles the first plot of a file alone
        raw = re.sub(rb"(?<!\d\n)Plotname:", b"Title: deck\nDate: today\nPlotname:", raw)
    return rc, said, (folded(rawcheck.parse_raw(raw)) if raw else []) + (xyce_tables(folder) if program == "xyce" else fourier(said))


def main():
    program, command, plain = sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None
    if program in ("ngspice", "xyce", "vacask"):
        import sprack  # noqa: F401  here and not where it is first needed: without it the smallest test fails, and not some decks in silence
    src, work = os.environ["CONFORM_SRC"], os.environ["CONFORM_WORK"]
    expected = os.path.splitext(src)[0] + ".expected.json"
    deck = open(src, encoding="utf-8", errors="replace").read()
    if not os.path.exists(expected):
        skip("no stored values")
    oracle = json.load(open(expected))
    if oracle["expect"]["status"] == "error":
        skip("a deck that must be refused")
    if re.search(r"(?m)^\*\s*VPI FIXTURE", deck):
        skip("VPI fixture: an ESPice extension")
    if os.environ.get("RELTOL"):
        deck = re.sub(r"(?i)\breltol=\S+", "reltol=" + os.environ["RELTOL"], deck)
    own, text = oracle.get("tokenizer") or "ngspice", deck
    if program in ("xyce", "vacask") or (program == "ngspice" and own != "ngspice"):
        os.chdir(os.path.dirname(src))  # SPRack reads what a deck includes
        text = translated(deck, own, program)
        if program == "vacask" and text.count("\n") > 5000 and not re.search(r"(?m)^save ", text):
            text = fewer(text, oracle)
    try:
        rc, said, plots = answer(program, command, plain if rawcheck.reads_stdout(oracle["expect"]) else None, text, scratch(src, work), dict(os.environ, TOKENIZER=own))
    except (ValueError, KeyError, IndexError, struct.error) as e:
        print(f"no raw file to read: {e}", file=sys.stderr)
        sys.exit(1)
    if rc:
        told = [l.strip() for l in said.splitlines() if re.search(r"rror\b(?! Test)|abort|NOT COMPLETE|refused|not supported|not found|not defined|ingular|failed", l)]
        print(" | ".join(told[:2] or said.splitlines()[-1:])[:300] + "\n" + said, file=sys.stderr)  # the first line is conform's reason, the rest its pattern's
        sys.exit(rc if rc != 77 else 1)
    checks = judge(oracle, plots, said, deck)
    if not checks:
        skip("nothing stored can be compared: " + ", ".join(sorted({p[0] for p in plots}))[:200] if plots else "it writes nothing that is stored")
    if not all(ok for _, ok, _ in checks) and RANDOM.search(re.sub(r"(?m)^\*.*$", "", deck.partition("\n")[2])):
        skip("random values: another draw each run")
    for label, ok, detail in checks:
        print(f"{label} {detail} ok={int(ok)}")


def selftest():
    tol = {"rtol": 1e-3, "atol": 1e-9}
    c = lambda *v: [complex(x) for x in v]
    wave = ("Transient Analysis", ["TIME", "V(OUT)", "V1#branch"], 3, False, [c(0, 0, 1), c(1, 2, 1), c(4, 2, 1)])
    def said(name, plot, match="samples", deck="", **want):
        plots = folded([plot]) if plot[0] != "folded" else plot[1]
        return [ok for _, ok, _ in judge({"expect": {"status": "success", "plots": [dict(name=name, match=match, **want)]}}, plots, "", deck)]
    # The line 0,0 to 1,2 is 1 at 0.5; 1.05 there is 0.025 of the axis away, within a hundredth of 4 (0.04), and 1.2 is not.
    for value, ok in ((1, True), (1.05, True), (1.2, False)):
        assert said("transient analysis", wave, axis=dict(name="time", values=[0.5, 3], **tol), columns={"v(out)": dict(values=[value, 2], **tol)}) == [ok]
    assert said("transient analysis", wave, axis=dict(name="time", values=[2], **tol), columns={"v1#branch": dict(values=[1], **tol)}) == [True]
    assert said("transient analysis", wave, axis=dict(name="time", values=[5], **tol), columns={"v(out)": dict(values=[2], **tol)}) == [False]
    # Xyce's operating point is a sweep of one point; VACASK's sweep an operating point over sweep1.
    assert folded([("DC transfer characteristic", ["sweep", "A"], 1, False, [c(0, 7)])])[0][:3] == ("operating point", "v(a)", {"v(a)": 0})
    assert folded([("Operating Point", ["sweep1", "a", "v1:flow(br)"], 2, False, [c(0, 7, 1), c(1, 8, 1)])])[0][:3] == \
        ("dc transfer characteristic", "sweep", {"sweep": 0, "v(a)": 1, "i(v1)": 2})
    # VACASK's noise: 4e-18 V^2/Hz and a power gain of 4 are 2 nV/rtHz out and 1 nV/rtHz in.
    noise = folded([("Noise Analysis", ["frequency", "onoise", "gain"], 1, False, [c(1, 4e-18, 4)])])[0]
    assert abs(noise[3][0][noise[2]["v(onoise_spectrum)"]] - 2e-9) < 1e-20 and abs(noise[3][0][noise[2]["v(inoise_spectrum)"]] - 1e-9) < 1e-20
    # Two .tf in one deck, each its own source's.
    two = [("Transfer Function", ["transfer_function", "output_impedance_at_v(o)", f"{s}#input_impedance"], 1, False, [c(g, 5, 9)]) for s, g in (("va", 1), ("vb", 2))]
    want = [dict(name="transfer function", match="exact", columns={"transfer_function": dict(values=[g], **tol)}) for g in (1, 2)]
    deck = "t\n.tf v(o) va\n.tf v(o) vb\n"
    assert [ok for _, ok, _ in judge({"expect": {"plots": want}}, folded(two[::-1]), "", deck)] == [True, True]
    assert [ok for _, ok, _ in judge({"expect": {"plots": want[::-1]}}, folded(two), "", deck)] == [False, False]
    # What VACASK saves of a large deck: the stored nodes as they are written there; no empty line where a spectrum is stored.
    sim = "r1 (In out) resistor r=1\ncontrol\nanalysis op1 op\n"
    one = lambda column: fewer(sim, {"expect": {"plots": [{"columns": {column: {}}}]}})
    assert "control\nsave v(In)\nanalysis" in one("v(in)") and one("onoise_spectrum") == sim
    # Poles in any order.
    pz = ("Pole-Zero Analysis", ["pole(1)", "pole(2)"], 1, True, [c(-1, -5)])
    for poles, ok in (([-5, -1], True), ([-5, -2], False)):
        assert said("pole-zero analysis", pz, "unordered", columns={"pole": dict(values=poles, **tol)}) == [ok]
    print("axischeck selftest: ok")


if __name__ == "__main__":
    selftest() if sys.argv[1:] == ["--selftest"] else main()
