#!/usr/bin/env python3
"""Write the decks of size and their stored answers.

    python3 sized.py decks                       every <analysis>_<family>_<size>.sp beside this script
    python3 sized.py answers [part of a name ...] their .expected.json, from the oracle of each

`answers` runs ngspice, Xyce and vacask from the PATH, the last two through SPRack (`import sprack`). A stored answer is a formula's
where FAMILIES names one, else that of the first program of ORACLES, run far past the deck's own tolerances, and it is written only
where the second, run as tightly, agrees to a tenth of the tolerance. No deck's own tolerance follows from what a program made of it:
0.1% for what has no steps in time, 2% of the swing for a wave, at instants when it stands still."""
import json, math, os, random, re, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "../../../tools"))
MODELS = """* a 100 nm process of no foundry, made up for this suite
.model nch nmos level={level} version=4.8 toxe=2.2n vth0=0.32 k1=0.35 k2=-0.0186 u0=0.028 vsat=1.1e5 ndep=2.5e17 xj=60n voff=-0.09 nfactor=1.3 eta0=0.03 cgso=0.25n cgdo=0.25n
.model pch pmos level={level} version=4.8 toxe=2.3n vth0=-0.33 k1=0.36 k2=-0.0186 u0=0.0095 vsat=0.9e5 ndep=2.3e17 xj=70n voff=-0.09 nfactor=1.4 eta0=0.03 cgso=0.25n cgdo=0.25n
"""


def power_grid(size):
    """A mesh of rows x cols nodes, each with a wire to the right, a wire down and a transistor to ground; the rows are doubled by subcircuits."""
    rows, cols = {10: (2, 2), 100: (4, 8), 1000: (16, 20), 10_000: (64, 52), 100_000: (128, 256)}[size]
    a, b, c = ([f"{x}{k}" for k in range(1, cols + 1)] for x in "abc")

    def fold(line):
        words, out = line.split(), [""]
        for w in words:
            if len(out[-1]) + len(w) > 150:
                out.append("+")
            out[-1] += " " * bool(out[-1]) + w
        return "\n".join(out) + "\n"
    text = fold(f".subckt row1 {' '.join(a)} {' '.join(b)} g")
    for k in range(cols):
        text += (f"rh{k + 1} {a[k]} {a[k + 1]} 0.2\n" if k + 1 < cols else "") + f"rv{k + 1} {a[k]} {b[k]} 0.2\nm{k + 1} {a[k]} g 0 0 nch w=1u l=0.1u\n"
    text += ".ends\n"
    n = 1
    while n < rows:
        text += fold(f".subckt row{2 * n} {' '.join(a)} {' '.join(c)} g") + fold(f"x1 {' '.join(a)} {' '.join(b)} g row{n}") + fold(f"x2 {' '.join(b)} {' '.join(c)} g row{n}") + ".ends\n"
        n *= 2
    text += "vdd a1 0 1.1\nvg g 0 0.45\n" + fold(f"x1 {' '.join(a)} {' '.join(c)} g row{rows}")
    return text, [f"v(a{cols})", f"v(c{cols})", "i(vdd)"], 0


def tree(size, top, leaf, branch, start):
    """`top` copies of a branch at the root, each branch ten of the next smaller, down to the leaves."""
    depth = round(math.log10(size)) - 1
    text = leaf
    for k in range(1, depth + 1):
        text += branch(k)
    return text + start + "".join(f"x{j} in {'out' if top == 2 else f'out{j}'} v b{depth}\n" for j in range(1, top + 1))


def clock_tree(size):
    """Inverters, each driving ten through a wire; three such trees behind the source. A branch hands its last leaf's output up."""
    pair = "mp {o} i v v pch w=2u l=0.1u\nmn {o} i 0 0 nch w=1u l=0.1u\n"
    leaf = ".subckt b0 i o v\n" + pair.format(o="o") + "cl o 0 5f\n.ends\n"
    branch = lambda k: f".subckt b{k} i o v\n" + pair.format(o="m") + "rw m w 100\ncw w 0 20f\n" + "".join(f"x{j} w {'o' if j == 10 else f'o{j}'} v b{k - 1}\n" for j in range(1, 11)) + ".ends\n"
    return tree(size, 3, leaf, branch, "vdd v 0 1.1\nvin in 0 0 pulse(0 1.1 0.1n 50p 50p 0.95n 2n)\n"), ["v(out1)", "v(out3)", "i(vdd)"], 0


def amplifier(size, source="vin in 0 0.5 ac 1 sin(0.5 0.1 100meg)\n"):
    """Common-source stages side by side: a tree of wires splits their input, another combines their outputs. A wire that feeds ten times as many is ten times as wide."""
    leaf = ".subckt b0 i o v\nrg i g 1k\nm d g 0 0 nch w=2u l=0.1u\nrl v d 5k\ncl d 0 5f\nro d o 5k\n.ends\n"
    branch = lambda k: f".subckt b{k} i o v\nrg i w {1000 / 10 ** k:g}\ncg w 0 {5 * 10 ** k:g}f\nro z o {5000 / 10 ** k:g}\n" + "".join(f"x{j} w z v b{k - 1}\n" for j in range(1, 11)) + ".ends\n"
    return tree(size, 2, leaf, branch, "vdd v 0 1.1\n" + source), ["v(out)"], 0


def rc_line(size):
    """A wire of size/2 equal sections of 1 kohm and 1 pF, ten of a kind in the next larger subcircuit; its last node stays open."""
    n, text = size // 2, ".subckt s1 a b\nr a b 1k\nc b 0 1p\n.ends\n"
    k = 1
    while k < n // 5:
        text += f".subckt s{10 * k} a b\n" + "".join(f"x{j} {'a' if j == 1 else f'n{j - 1}'} {'b' if j == 10 else f'n{j}'} s{k}\n" for j in range(1, 11)) + ".ends\n"
        k *= 10
    return text + "vin in 0 0 ac 1\n" + "".join(f"x{j} {'in' if j == 1 else f'n{j - 1}'} {'out' if j == 5 else f'n{j}'} s{k}\n" for j in range(1, 6)), ["v(out)"], None


def divider(size):
    """Equal resistors in a chain across 1 V: one, three tenths of `size`, the tap, seven tenths of it, one."""
    text, k = ".subckt s1 a b\nr a b 1k\n.ends\n", 1
    while k < size // 10:
        text += f".subckt s{10 * k} a b\n" + "".join(f"x{j} {'a' if j == 1 else f'n{j - 1}'} {'b' if j == 10 else f'n{j}'} s{k}\n" for j in range(1, 11)) + ".ends\n"
        k *= 10
    node = lambda j: "tap" if j == 3 else f"n{j}"
    return text + "vin in 0 1\nr1 in n0 1k\n" + "".join(f"x{j} {node(j - 1)} {node(j)} s{k}\n" for j in range(1, 11)) + "r2 n10 0 1k\n", ["v(tap)"], None


def unlike(text):
    """The same circuit written out flat, every transistor's width and every capacitor off by up to 2%: no two devices are alike, so nobody is helped by equal ones.
    One stream of random numbers from one seed, depth first, so that the deck is the same every time."""
    draw, bodies, top, at = random.Random(1), {}, [], None
    off = lambda value: re.sub(r"^([\d.]+)(\w*)$", lambda m: f"{float(m[1]) * (1 + 0.02 * draw.uniform(-1, 1)):.6g}{m[2]}", value)
    for line in text.replace("\n+ ", " ").splitlines():
        words = line.split()
        if words[0] == ".subckt":
            at = bodies[words[1]] = (words[2:], [])
        elif words[0] == ".ends":
            at = None
        else:
            (at[1] if at else top).append(words if at or words[0][0] == "x" else line)
    out = []

    def write(body, path, nodes):
        node = lambda n: n if n == "0" else nodes.get(n) or n + path
        for words in body:
            if isinstance(words, str):
                out.append(words)
            elif words[0][0] == "x":
                ports, inner = bodies[words[-1]]
                write(inner, f"{path}_{words[0][1:]}", dict(zip(ports, map(node, words[1:-1]))))
            else:
                pins = 4 if words[0][0] == "m" else 2
                values = [off(w) if words[0][0] == "c" else "w=" + off(w[2:]) if w.startswith("w=") else w for w in words[1 + pins:]]
                out.append(" ".join([words[0] + path, *map(node, words[1:1 + pins]), *values]))
    write(top, "", {})
    return "\n".join(out) + "\n"


TEN = (10, 100, 1000, 10_000, 100_000)
PORTS = "vp1 in 0 0.5 ac 1 portnum 1 z0 50\ncout out p2 1\nvp2 p2 0 0 ac 0 portnum 2 z0 50\n"
FAMILIES = {  # deck: (the family, its cards, the sizes)
    "op_power_grid": (power_grid, ".op", TEN),
    "dc_clock_tree": (clock_tree, ".dc vin 0 1.1 0.1", TEN),
    "tran_clock_tree": (clock_tree, ".tran 10p 2.4n", TEN),
    "ac_amplifier": (amplifier, ".ac dec 5 1meg 100g", TEN),
    "noise_amplifier": (amplifier, ".noise v(out) vin dec 5 1k 10g", TEN),
    "sp_amplifier": (lambda n: amplifier(n, PORTS), ".sp dec 5 1meg 100g", TEN),
    "tf_amplifier": (amplifier, ".tf v(out) vin", TEN),
    "hb_amplifier": (amplifier, ".hb tones=100meg nharms=7", TEN),
    "four_amplifier": (amplifier, ".tran 50p 50n 0 50p\n.four 100meg v(out)", TEN),
    "pz_rc_line": (rc_line, ".pz in 0 out 0 vol pol", TEN[:3]),
    "sens_divider": (divider, ".sens v(tap)", TEN[:4]),
}
FAMILIES.update({name + "_unlike": (family, cards, (1000, 10_000)) for name, (family, cards, _) in FAMILIES.items() if family not in (rc_line, divider)})


def deck(name, size):
    if name.endswith("_unlike"):
        same = deck(name.removesuffix("_unlike"), size).replace(f"{name.removesuffix('_unlike')}_{size}.", f"{name}_{size}.")
        return unlike(same.replace(f", about {size:,} devices", f", about {size:,} devices, no two transistors alike", 1))
    family, cards, _ = FAMILIES[name]
    body, saved, level = family(size)
    hspice = name.startswith("hb")
    models = "" if level is None else MODELS.format(level=54 if hspice else 14)
    return (f"* {name}, about {size:,} devices: {cards.splitlines()[-1]}\n* Written by sized.py; expected results: {name}_{size}.expected.json\n"
            + models + body + ".options reltol=1e-3 abstol=1e-12" + (" tnom=27\n.temp 27\n" if hspice else " vntol=1e-6\n")
            + (".save " + " ".join(saved) + "\n" if not hspice and name[:2] not in ("pz", "se", "tf", "sp", "no") else "") + cards + "\n.end\n")


tight = lambda name: "reltol=1e-5 abstol=1e-9 vntol=1e-7" if name[:4] in ("tran", "four") else "reltol=1e-6 abstol=1e-15 vntol=1e-9"  # tighter, Xyce stops in time: "time step too small"
COMMANDS = {"ngspice": 'ngspice -n --batch ${RAW:+-r "$RAW"} "$DECK"', "xyce": 'Xyce ${RAW:+-r "$RAW"} "$DECK"', "vacask": 'vacask -qp -sp "$DECK"'}
ORACLES = {"tf": ("ngspice", "vacask"), "hb": ("vacask", "ngspice")}  # the rest: ngspice and Xyce. ngspice has no .hb: it confirms by the Fourier table of the same circuit in time
PLOTS = {"op": ("Operating Point", None), "dc": ("DC transfer characteristic", "v(v-sweep)"), "ac": ("AC Analysis", "frequency"), "noise": ("Noise Spectral Density Curves", "frequency"),
         "sp": ("SP Analysis", "frequency"), "tran": ("Transient Analysis", "time"), "tf": ("Transfer Function", None), "hb": ("Harmonic Balance", "frequency"),
         "four": ("Fourier Analysis", "harmonic"), "pz": ("Pole-Zero Analysis", None), "sens": ("Sensitivity Analysis", None)}


def solved(program, name, size):
    """{column: [(axis, value)]} of the deck in one program, run tightly: a step of 1 ps, 15 harmonics."""
    import axischeck
    text = re.sub(r"(?m)^\.options.*?(?= tnom|$)", ".options " + tight(name), deck(name, size), count=1)
    text = text.replace(".tran 10p 2.4n", ".tran 1p 2.4n 0 1p").replace(".tran 50p 50n 0 50p", ".tran 10p 50n 0 10p").replace("nharms=7", "nharms=15")
    kind, own = name.split("_")[0], "hspice" if name.startswith("hb") else "ngspice"
    if program != "ngspice":
        text = axischeck.translated(text, own, program)
    with tempfile.TemporaryDirectory(prefix="sized-", dir=os.environ.get("TMPDIR")) as folder:
        rc, said, plots = axischeck.answer(program, COMMANDS[program], COMMANDS[program] if kind == "four" and program == "ngspice" else None, text, folder, dict(os.environ))
    if rc:
        raise SystemExit(f"{name}_{size}: {program} ends with {rc}: {said[-300:]}")
    plot = next(p for p in plots if p[0] == axischeck.titled(PLOTS[kind][0]))
    return {c: [(r[0].real, r[i]) for r in plot[3]] for c, i in plot[2].items()}


def quiet(wave):
    """Eight instants, a multiple of 0.1 ns each, when a wave stands still: within 24 ps it moves by under a hundredth of the supply."""
    import axischeck
    xs, rows = [t for t, _ in wave], [[t, v] for t, v in wave]
    at = lambda t: axischeck.sample(rows, xs, 1, min(max(t, 0), xs[-1])).real
    good = [t for t in (round(k * 1e-10, 11) for k in range(1, 25)) if max(abs(at(t + d) - at(t)) for d in (-24e-12, -12e-12, 12e-12, 24e-12)) < 0.011]
    return [good[round(k * (len(good) - 1) / 7)] for k in range(8)]


def formula(name, size):
    """({column: values}, how) of the two linear families."""
    n = size // 2
    if name == "pz_rc_line":
        return {"pole": [-4 / (1e3 * 1e-12) * math.sin((2 * k - 1) * math.pi / (2 * (2 * n + 1))) ** 2 for k in range(1, n + 1)]}, \
            f"n = {n} equal sections driven by a source, the far end open: p_k = -(4/RC) sin^2((2k - 1) pi / (2 (2n + 1))), k = 1..n, the eigenvalues of the second difference matrix with one end held and one free"
    above, below = 3 * size // 10 + 1, 7 * size // 10 + 1
    n = above + below
    return {"v(r1)": [-below / n ** 2 / 1e3], "v(r2)": [above / n ** 2 / 1e3], "v(vin)": [below / n]}, \
        f"v(tap) = S/(U + S), U the {above} resistors above the tap and S the {below} below: -S/(U + S)^2 by one above, U/(U + S)^2 by one below, S/(U + S) by the source"


def answers(name, size):
    """The .expected.json of a deck, or the reason why there is none."""
    import axischeck
    kind = name.split("_")[0]
    title, axis = PLOTS[kind]
    rtol, atol = (0, 0.022) if kind == "tran" else (1e-3, {"op": 1e-6, "dc": 1e-4, "hb": 1e-4, "four": 1e-4, "noise": 0, "sens": 0, "tf": 0}.get(kind, 1e-6))
    column = lambda values, atol=atol: {"values": [[v.real, v.imag] if isinstance(v, complex) and v.imag else v.real for v in values], "rtol": rtol, "atol": atol}
    plot = {"name": title, "match": "exact", "columns": {}}
    if kind in ("pz", "sens"):
        found, how = formula(name, size)
        plot.update(match="unordered" if kind == "pz" else "exact", row_count=max(map(len, found.values())), columns={c: column(v, 0) for c, v in found.items()})
        oracle = {"kind": "analytic", "derivation": how}
    else:
        first, second = ORACLES.get(kind, ("ngspice", "xyce"))
        a = solved(first, name, size)
        b = solved(second, name, size) if kind != "hb" else {"v(out)": solved(second, name.replace("hb", "four"), size)["v(magnitude)"]}
        saved = FAMILIES[name][0](size)[1]
        wanted = {"noise": ["onoise_spectrum", "inoise_spectrum"], "sp": [f"v(s_{i}_{j})" for i in (1, 2) for j in (1, 2)], "tf": ["v(transfer_function)"], "four": ["magnitude"]}.get(kind, saved)
        a = {c: a.get(axischeck.spelt(c)) or a["tf(vin)"] for c in wanted}
        b = {c: b.get(axischeck.spelt(c)) or b["tf(vin)"] for c in wanted}
        points, worst = {}, 0.0
        if kind == "tran":
            wanted = wanted[:2]
            at = quiet(a[wanted[0]])
            for c in wanted:
                (xa, xb) = ([t for t, _ in w[c]] for w in (a, b))
                points[c] = [(axischeck.sample(a[c], xa, 1, t), axischeck.sample(b[c], xb, 1, t)) for t in at]
        else:
            rows = range(len(a[wanted[0]])) if kind in ("op", "dc", "tf") else range(0, 26, 5) if kind in ("ac", "sp") else range(0, 36, 5) if kind == "noise" else range(4)
            at = [a[wanted[0]][k][0] for k in rows]
            for c in wanted:
                points[c] = [(a[c][k][1], b[c][k][1]) for k in rows]
                if kind in ("hb", "four"):
                    points[c] = [(complex(abs(x)), complex(abs(y))) for x, y in points[c]]
        for c, pairs in points.items():
            here = 1e-9 if c == "i(vdd)" else atol
            off, of = max((abs(x - y) / (here + rtol * abs(x)), k) for k, (x, y) in enumerate(pairs))
            worst = max(worst, off)
            if off > 0.1:
                return f"{name}_{size}: {c} at {at[of]:g}: {first} {pairs[of][0]:.7g}, {second} {pairs[of][1]:.7g}, {off:.2f} of the tolerance: no answer is stored"
            plot["columns"][c] = column([x for x, _ in pairs], here)
            if kind == "hb":
                plot["columns"][c]["magnitude"] = True
        if axis:
            plot["axis"] = {"name": axis, "values": at, "rtol": 1e-6, "atol": 1e-15}
            plot.update({"match": "samples"} if kind == "tran" else {"row_count": len(at)} if kind == "dc" else {"match": "selected_rows", "row_indices": list(rows)})
        else:
            plot["row_count"] = 1
        how = tight(name) + {"tran": ", a step of at most 1 ps", "four": ", a step of at most 10 ps", "hb": ", 15 harmonics"}.get(kind, "")
        oracle = {"kind": first + "-converged", "tool": f"{VERSIONS[first]} at {how}", "command": f"python3 sized.py answers {name}_{size}",
                  "confirmed": {"tool": f"{VERSIONS[second]} " + ("at the same" + ", its netlist by SPRack" * (second != "ngspice") if kind != "hb" else "in time, .tran and .four of four_amplifier"), "max_tolerance_ratio": float(f"{worst:.2g}")}}
    said = {"schema_version": 1, "analysis": kind, **({"tokenizer": "hspice"} if kind == "hb" else {}), "purpose": f"{name.partition('_')[2].replace('_', ' ')}, about {size:,} devices", "oracle": oracle,
            "expect": {"status": "success", "plots": [plot]}}
    with open(os.path.join(HERE, f"{name}_{size}.expected.json"), "w", encoding="utf-8") as f:
        f.write(re.sub(r"\n\s+(?=[-\d\]])|(?<=\[)\n\s+", "", json.dumps(said, indent=1)) + "\n")
    return f"{name}_{size}: stored" + (f", {second} within {worst:.2g} of the tolerance" if "confirmed" in oracle else "")


VERSIONS = {"ngspice": "ngspice 47", "xyce": "Xyce 7.10", "vacask": "VACASK b2c1551"}


def main():
    every = [(name, size) for name, (_, _, sizes) in FAMILIES.items() for size in sizes]
    if sys.argv[1:] == ["decks"]:
        for name, size in every:
            with open(os.path.join(HERE, f"{name}_{size}.sp"), "w", encoding="utf-8") as f:
                f.write(deck(name, size))
    else:
        assert sys.argv[1] == "answers"
        for name, size in every:
            if not sys.argv[2:] or any(p in f"{name}_{size}.sp" for p in sys.argv[2:]):
                print(answers(name, size), flush=True)


if __name__ == "__main__":
    main()
