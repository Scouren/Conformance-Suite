# VAMS Conformance Suite

A conformance and torture suite for Verilog-AMS and its three sublanguages:
Verilog-A (Annex C), IEEE 1364-2005 Verilog, and the SPICE compatibility of
Annex E. It holds hand-written tests that cite the clause they check, pins
larger upstream suites as git submodules, and runs any tool against both with
one C harness, `conform`.

The harness knows no tool. A tool is a config file of shell commands, so
VerA, OpenVAF-Reloaded, Icarus Verilog, Verilator and ngspice run the same
tests and are judged by the same rules.

## Quick start

```sh
git clone --recurse-submodules --shallow-submodules https://github.com/Scouren/Conformance-Suite
cd VAMS-Conformance-Suite
nix develop                       # conform, openvaf-r, ngspice, iverilog, verilator
conform -t tools/iverilog.conf -j 16 tests/verilog external/ivtest.manifest
conform -t tools/openvaf.conf  -j 16 tests/verilog-a external/va-models.manifest
```

Without Nix, build the harness with `cc -O2 -o conform harness/conform.c -lm`
and put the tools on `PATH`.

Every non-passing test prints one line, then a summary:

```
FAIL  verilog-a/ch05_analog_behavior/slew_rate.va: compile exited 65
XPASS verilog/09_behavioral_modeling/case_default.v: expected to fail, passed

2215 tests: 955 passed, 0 compile-only, 1063 failed, 197 skipped, 0 xfail, 0 xpass
```

`conform` exits 1 on any FAIL or XPASS. `-o results.tsv` writes every
verdict, a line `STATUS name ms detail tool-ms tool-KiB`: the whole test's wall
time, then the tool's own and the peak resident memory of its processes (its
stages', or the command an adapter ran behind `conform -u`); `-x tools/<tool>.xfail` turns known failures into XFAIL, so a CI gate
fails only when something changes. A stage gets `-T` seconds (default 120),
and its process group `-M` MiB resident (default 4096, sampled every
100 ms; address space reserved and never touched does not count); a stage
past either limit is killed and fails its test
(`compile exceeded 4096 MiB resident`), never a skip or a pass, so one
runaway tool cannot take the machine. `harness/selftest.sh` feeds the harness a
scripted fake tool and checks every verdict (`nix flake check` runs it).

## Layout

| Path | Contents |
|---|---|
| `tests/verilog-a/` | Analog-only tests: the Annex C subset. A Verilog-A compiler must handle all of them. |
| `tests/verilog-ams/` | Tests needing the full language: digital and mixed-signal constructs, VPI. |
| `tests/verilog/` | IEEE 1364-2005 tests by clause (`03_lexical_conventions` ... `A_formal_syntax`, `pli`). |
| `tests/spice/` | Annex E: SPICE primitives, model cards and netlists seen from Verilog-AMS. |
| `tests/netlist/` | SPICE decks by analysis (`op`, `dc`, `tran`, `ac`, `noise`, `pss`, `hb`, ...), each with a `.expected.json` oracle. |
| `tests/include/` | `check.vh`, the `CHECK` assertion macros, and `erfc.vh`. |
| `external/` | Upstream suites as submodules, one `<suite>.manifest` each, and `manifests.py`, which writes them. |
| `spec/` | The rules tests are counted against: `vams.tsv`, the Verilog-AMS LRM's normative sentences, and `ieee1364.tsv`, IEEE 1364-2005's headings. |
| `harness/` | `conform.c` and its selftest. |
| `tools/` | One `<tool>.conf` per tool, adapters, and `<tool>.xfail` baselines. |

Chapter directories follow the Verilog-AMS LRM 2023 (`ch05_analog_behavior`,
`annex_a_syntax`, ...). A test is named after the behavior it checks; a test
of a prohibition ends in `_rejected`.

The `tests/` tree was imported from VerA's fixtures and split by language: a
source that uses anything Annex C excludes from Verilog-A (digital behavior,
`wreal`, `discrete`, `===`, x/z literals, ...) is Verilog-AMS. `tests/netlist/`
was imported from ESPice's fixtures. Both are Apache-2.0.

## Writing a test

A test is a `.va`, `.vams`, `.v` or `.c` file with at least one `//!` line, or
a `.v` with a `<stem>.expected.txt` beside it.

```verilog
// §4.5.7: absdelay(x, td) is x delayed by td, even when td is shorter than a step.
//! lrm 4.5.7
//! bias V(n) = 0
//! wave V(p) = 0, 1, 2, 3
//! time 0, 1n, 2n, 3n
//! analysis tran
`include "check.vh"
module absdelay_short(p, n);
  inout p, n; electrical p, n;
  analog begin
    `CHECK("output(t) == input(t - td)", absdelay(V(p, n), 0.5n) - max($abstime * 1e9 - 0.5, 0.0), 0.0, 1e-12);
    I(p, n) <+ absdelay(V(p, n), 0.5n) * 1.0e-3;
  end
endmodule
```

Two kinds of directive:

- **`//!` lines describe the test.** The tool reads the testbench ones
  (`bias`, `param`, `temp`, `analysis`, `time`, `wave`, `sweep`, `solve`,
  `noise`, `acdyn`, `spice`, ...: the vocabulary of VerA's `--run`) and drives
  the model with them. The harness reads only the verdict ones below.
- **`//@` lines say how to invoke the tool.** The harness exports them as
  environment variables and never interprets them further.

| Line | Read by | Meaning |
|---|---|---|
| `//! lrm 4.5.7`, `//! inherited IEEE 1364-2005 3.8` | nobody | the clause, or `clause:sentence`, the test checks |
| `//! lrm-reject 12.32`, `//! inherited-reject IEEE 1364-2005 9.2` | nobody | as `lrm`/`inherited`, naming the clause whose prohibition a rejection test checks |
| `//! reject <note>` | harness | the tool must refuse the source with a diagnostic (exit 1–125, not a crash or timeout). The note names the expected error, often as VerA's code; the harness does not match it. |
| `//! reject-run <note>` | harness | compiles, and the run must fail |
| `//! exit N` | harness | the run's exit status, 0–125 |
| `//! exit any` | harness | the run may exit with any status 0–125, for a clause that leaves it open (a crash, timeout or exit ≥ 126 still fails); the output checks below still apply |
| `//! checks N` | harness | exactly N `ok=` lines |
| `//! stdout TEXT` | harness | stdout contains TEXT |
| `//! diagnostic` | harness | stdout or stderr has a line that is not blank and holds no `//! stdout` TEXT: a message the tool printed, for a clause that requires one in no set words or stream (IEEE 1364 17.2.9's "an error message is issued") |
| `//! expect stdout GOLD` | harness | stdout equals GOLD (beside the test) instead of `<stem>.expected.txt`; a GOLD that is not there fails the test |
| `//! expect vcd OUT == GOLD` | harness | the VCD the run writes equals GOLD up to what IEEE 1364 18.2 leaves the writer: identifier codes (compared as the names they stand for), the order of `$scope`/`$var` lines and of the changes within one time or section, `1 ns` vs `1ns`, the case of `x`/`z`/`b`/`r`, an event's value, an integer's or time's range, and `$date`, `$version` and `$comment` text; a repeated `$scope`, an empty section or a time with no change counts for nothing. Values, times, sections, the scope tree, var types, sizes and declared ranges must match |
| `//! neighbour FILE` | nobody | the legal twin of a `_rejected` test |
| `//@ files A.v B.v` | tool | more sources (exported absolute as `CONFORM_FILES`) |
| `//@ libmap X.map`, `//@ liblist LIB`, `//@ std 1364-2001` | tool | IEEE 1364 clause 13 configuration and the `begin_keywords` set |
| `//@ protect-keys K.json` | tool | the key file that decrypts an IEEE 1364 clause 28 envelope |
| `//@ negative-timing` | tool | IEEE 1364 15.5.4's invocation option that enables negative `$setuphold` and `$recrem` limits (exported as `CONFORM_NEGATIVE_TIMING=1`); a tool without one leaves it unmapped and runs the test without it |

### The verdict

1. A test with only metadata (`lrm`, `reject`, ...) is an accept or reject
   test: the compile stage decides it.
2. Any other `//!` line, a `CHECK` macro, or an `.expected.txt` makes it a run
   test. The run must exit 0 (or `//! exit N`, or 0–125 under `//! exit any`), and then:
   - stdout must equal `<stem>.expected.txt` byte for byte;
   - stderr must contain `<stem>.expected.stderr.txt` (stderr also carries the
     tool's own diagnostics, so containment, not equality);
   - no line may say `ok=0`, and a test that uses `CHECK` must print at least
     one `ok=`: a check that never ran is a failure.

`check.vh`'s macros print `NAME got=X want=Y ok=1|0` with `$strobe`, so a
self-checking test needs nothing but a tool that runs `$strobe`.

## Tool configs

A config maps `stage.language` to a shell command; `#` starts a comment.

```
compile.verilog = iverilog -g2005 -o "$CONFORM_WORK/sim.vvp" "$CONFORM_SRC" $CONFORM_FILES
run.verilog     = vvp -n "$CONFORM_WORK/sim.vvp"
```

- **Stages:** `compile` then `run`. A tool may define either or both. With
  `compile` only, a run test that compiles counts as *compile-only*, and a
  `reject-run` test is skipped. With `run` only, the run does both; for an
  accept test (compiling is enough) it gets `CONFORM_COMPILE_ONLY=1` and may
  stop after compiling.
- **Languages:** the directory under `tests/` (`verilog-a`, `verilog-ams`,
  `verilog`, `spice`), `vpi` for a `.c` test, `netlist` for a `.sp` deck
  wherever it is filed, or a manifest row's first
  column (`netlist` for SPICE decks). `stage.*` is a fallback. A language with
  no command is skipped.
- **Exit 77** from a stage means the tool cannot express this test (an adapter
  without transient support, say): SKIP, not FAIL.
- **`unsupported.language`** is no command but an extended regular expression. A
  run that ends with an error and says a line on stderr that matches is SKIP too,
  with that line as its reason. One rule for all: the tool must name what the test
  holds (a card, an element, a model, a parameter, a function, an option) and say
  that it has no such thing. One that only says where it stopped, that a value is
  wrong, or that it did not converge, has failed.
- Each test runs in its own scratch directory, `CONFORM_WORK`. Files the test
  names that sit beside it are linked in, so a test that reads `x.hex` finds
  it and a test that writes `x.log` writes into scratch, not the tree.

| Variable | Value |
|---|---|
| `CONFORM_SRC` | the test source, absolute |
| `CONFORM_DIR`, `CONFORM_STEM` | its directory; its name without extension |
| `CONFORM_REL`, `CONFORM_LANG` | its path from the suite root; its language |
| `CONFORM_WORK` | the scratch directory, also the working directory |
| `CONFORM_INCLUDE` | `tests/include` (for a manifest test, the suite's root) |
| `CONFORM_TOOLDIR` | the config's directory, for adapters beside it |
| `CONFORM_FILES`, `CONFORM_LIBMAP`, `CONFORM_LIBLIST`, `CONFORM_STD`, `CONFORM_PROTECT_KEYS`, `CONFORM_NEGATIVE_TIMING` | from `//@` lines |
| `CONFORM_EXE` | `conform` itself. An adapter that translates or judges around the tool runs it as `"$CONFORM_EXE" -u COMMAND`: in the adapter's directory, on its streams, its exit status kept, and its time and memory alone counted |
| `CONFORM_COMPILE_ONLY` | `1` when only compiling is judged (see Stages) |
| `CONFORM_<KEY>` | from a manifest row's `KEY=VALUE` columns (a row sets these, not `//@` lines: `STD`, `INCDIR`, `DIRS` the directories its runner makes in the cwd, `DEFINES`, `SHIM` an include directory under `external/`). The harness reads `FILTER`, `RTOL`, `ATOL` and `DIFF=OUT:GOLD` (the file the run writes must equal GOLD, compared as `//! expect vcd`) |

| Config | Languages | Notes |
|---|---|---|
| `vera.conf` | all four | `vera --run`; run under VerA's own `nix develop`. Defaults to the sibling checkout `../Zig/VerA/zig-out/bin/vera` for now; `VERA=` overrides |
| `openvaf.conf` | `verilog-a`, `spice` | `openvaf-r` to OSDI, then `ngspice-osdi.py` runs the library in ngspice at the test's DC operating point and prints its `ok=` lines; transient, AC and noise testbenches SKIP |
| `iverilog.conf` | `verilog` | `iverilog` + `vvp` |
| `verilator.conf` | `verilog` | `verilator --binary --timing` |
| `ngspice.conf` | `netlist` | `tests/netlist/` through `rawcheck.py`, and the external decks |
| `ngspice-converged.conf` | `netlist` | as `ngspice.conf` at `reltol=1e-9`, `vntol=1e-15`, `abstol=1e-18`: a golden that passes `ngspice.conf` and fails here was recorded at a tolerance looser than its `rtol`. Decks without an `.expected.json` SKIP |
| `espice.conf` | `netlist` | as `ngspice.conf`; `ESPICE=` overrides the executable |
| `circuit-spice.conf` | `netlist` | [circuit-spice](https://github.com/OmarSiwy/SPICE_Research), the deck as it stands, judged by `axischeck.py`; `CIRCUIT_SPICE=` overrides the executable |
| `xyce.conf`, `vacask.conf` | `netlist` | SPRack (`import sprack`) writes the netlist, `axischeck.py` judges; a deck SPRack cannot write SKIPs |
| `ngspice-axis.conf`, `espice-axis.conf` | `netlist` | the same judge for these two, for `tools/scaling.sh`; `KLU=1` takes ngspice's other solver |

### SPICE decks

A `.sp` deck in `tests/netlist/` is a test when a `<stem>.expected.json`
oracle sits beside it. The oracle lists the plots the simulator's binary raw
file must hold, each column's values and its `rtol`/`atol`, how rows match
(`exact`, `selected_rows`, interpolated `samples`, `unordered`), `.meas`
results, or `status: error` for a deck that must be refused. The tool's run
stage calls `tools/rawcheck.py` with its simulator command; rawcheck runs it in
the deck's directory and prints one `ok=` line per check:

```
run.netlist = python3 "$CONFORM_TOOLDIR/rawcheck.py" 'ngspice --batch ${RAW:+-r "$RAW"} "$DECK"'
```

rawcheck judges every check kind tests/test_correctness.zig does, on what the
tool writes; a kind it does not know is an `ok=0` line, "unported check kind
X": unsupported fails, never skips. An optional second command reruns the
deck without RAW when its oracle reads stdout (`.meas` lines, `.four`
tables), which ngspice prints only without `-r`.
A deck in another dialect names it in its
oracle (`tokenizer: hspice`), passed on as `TOKENIZER`.

`tools/axischeck.py` is the judge for a program that takes steps of its own:
each stored value is compared at its point of the axis, by a straight line
between the program's points, not row by row. In a transient the tolerance is of
the wave's highest value, and a value may stand within a hundredth of the run
beside its time. Its docstring says what it leaves out.

`tests/netlist/sized/` holds the decks of size, from 10 to 100,000 devices, one
circuit an analysis; its README says how they were chosen. The conformance run
leaves out those of 100,000 (`conform -X`): they are for the charts of cost.

## Manifests

An upstream suite keeps its own files and its own idea of the right answer.
`external/manifests.py` reads that from each submodule and writes
`external/<suite>.manifest`, which `conform` takes like a directory:

```
#root iverilog/ivtest
verilog	ok	ivltests/always3.1.1A.v	gold/always3.1.1A.gold	STD=1364-2005	FILTER=grep -v '^VCD info'
```

Columns, tab-separated: language, want, source, gold (`-` for none), then
`KEY=VALUE` pairs exported as `CONFORM_KEY`. Paths are relative to `#root`.

| Want | Passes when |
|---|---|
| `ok` | compile and run exit 0; stdout equals the gold, if one is given |
| `passed` | as `ok`, and a line of stdout reads `PASSED` (ivtest's convention) |
| `compile` | the compile stage succeeds |
| `reject`, `reject-run` | as the `//!` directives |

Two keys change the gold comparison: `FILTER` is a shell command both stdout
and the gold pass through first (upstream's own filter, so a tool's banner
does not count), and `RTOL`/`ATOL` compare the numbers in them within
`atol + rtol·max(|a|, |b|)`. `STDERR` is text the run's stderr must contain (a reject-run's diagnostic). A test name is `<manifest>/<source>`, which is
also how an xfail file lists it.

Where the governing LRM (IEEE 1364-2005, VAMS-2023) decides a test
differently from its upstream suite, `external/expectations.tsv` overrides
the row's want and gold and names the clause, written into the row as
`LRM=`. Most are upstream tests of a construct the LRM forbids, now `reject`
(issue #1); the gold files it adds live in `external/gold/`. `drop` leaves a
test out that asks for one of several answers the LRM allows, or for a rule it
does not have, and says which clause is silent. `LANG=` runs a test as another
language. A name there that no manifest has stops `manifests.py`.

| Manifest | Upstream | Selected | Rule |
|---|---|---:|---|
| `ivtest` | Icarus Verilog `ivtest` | 1833 | `regress-vlg.list` ("any simulator that supports standard Verilog") and the vvp JSON tests, without Icarus-only options or non-1364 system tasks |
| `sv-tests` | chipsalliance/sv-tests | 130 | tests whose text is IEEE 1364-2005 |
| `ispras-1364` | ISP RAS `ieee-1364-2005` | 327 | the standard's own examples; POSITIVE compile, NEGATIVE reject, VARYING left out |
| `openvaf` | OpenVAF-Reloaded | 65 | diagnostic tests (an `error` in the expected log means reject) and the integration-test models |
| `gnucap-modelgen` | gnucap-modelgen-verilog | 195 | model tests; `.error.` names reject |
| `va-models` | dwarning/VA-Models | 92 | every compact model must compile |
| `ngspice` | ngspice `tests/` | 108 | `make check` decks against their `.out` |

`external/Xyce_Regression` is pinned but has no manifest yet: its oracle is
`xyce_verify.pl`'s per-column tolerances over `.prn` files.

## Coverage

`tools/coverage.py` counts the rules in `spec/` that the tests cite. A test
cites an LRM sentence as `//! lrm 4.5.7:2` (clause 4.5.7, its second
sentence with a modal verb) or a whole clause as `//! lrm 4.5.7`, and IEEE
1364-2005 as `//! inherited IEEE 1364-2005 9.7.4`. A rule is testable when a
test can observe it: an LRM sentence whose `pol` is not `0`, or a 1364 leaf
heading that is not non-normative, unspecified or a tool option. A rule with
nothing a source-and-run test can see (a report's format, help text, a
manual, an undefined convergence test) has kind `unobservable` and its
reason in the row's last column; for the LRM its `pol` is `0`. IEEE 1364's
public-key pragmas, used only by the encryption methods Table 28-3 lists as
Optional, have kind `optional-method`. Neither kind counts as testable.

```
python3 tools/coverage.py                      # rules cited, per language
python3 tools/coverage.py --uncovered vams     # the sentences no test cites exactly
python3 tools/coverage.py --uncovered ieee1364
```

With a results directory (`conform -o results/<tool>.tsv` per tool) it judges
each rule a language's tests cover, per tool: supported when every test that
cites it passes, partial when some do, unsupported when none do. A test the
tool skipped counts as not passing. `--list` prints each rule's pass count
per tool.

```
python3 tools/coverage.py --results results verilog-a
```

## Results

Every Monday `.github/workflows/conformance.yml` fetches each tool at its
latest version (`tools/fetch.sh`: VerA, ESPice, VACASK and circuit-spice at their default branch,
OpenVAF-Reloaded and ngspice at their newest release, the rest at nixpkgs-unstable), runs it
over every test and manifest, and redraws these charts with `tools/report.py`.
Each language gets two charts. Conformance is the tests a tool passes over
every test in the language: a test it cannot express counts against it, as
"not supported". Speed is the tool's own wall time per test (compile and run,
without the adapter that judges a netlist or writes it for Xyce and VACASK), summed over the tests every charted tool passes, so each tool is
timed on the same work. A tool first has to pass the smallest test of its kind:
one that could not be fetched or does not start has no row of 0%, but words that
say so, with its release. Each tool runs on its own GitHub-hosted runner of the
same class, with as many tests in parallel as it has CPUs; treat differences
under about 20% as noise.

<!-- conformance:start -->
Measured 2026-12-28 by `.github/workflows/conformance.yml`, each tool at its latest version (`tools/fetch.sh` says which).

![Verilog (IEEE 1364-2005) conformance](docs/conformance/verilog.svg)
![Verilog (IEEE 1364-2005) speed](docs/conformance/verilog-time.svg)

![Verilog-A conformance](docs/conformance/verilog-a.svg)
![Verilog-A speed](docs/conformance/verilog-a-time.svg)

![Verilog-AMS conformance](docs/conformance/verilog-ams.svg)
![Verilog-AMS speed](docs/conformance/verilog-ams-time.svg)

![SPICE conformance](docs/conformance/spice.svg)
![SPICE speed](docs/conformance/spice-time.svg)


<details><summary>The numbers</summary>

| Language | Tool | Version | Passed | Failed | Not supported | Conformance | Time on common tests |
|---|---|---|---:|---:|---:|---:|---:|
| Verilog (IEEE 1364-2005) | VerA | vera 0.23.0 | 3585 | 0 | 0 | 100.0% | 36.5 s (2248) |
| Verilog (IEEE 1364-2005) | Icarus Verilog | Icarus Verilog version 13.0 (stable) (v13_0) | 2990 | 553 | 42 | 83.4% | 36.4 s (2248) |
| Verilog (IEEE 1364-2005) | Verilator | Verilator 5.054 2026-11-01 rev v5.054 | 2434 | 1109 | 42 | 67.9% | 21206.4 s (2248) |
| Verilog-A | VerA | vera 0.23.0 | 2402 | 1 | 0 | 100.0% | 933.2 s (1317) |
| Verilog-A | OpenVAF-Reloaded | openvaf-r v24.0.3mob | 1318 | 787 | 298 | 54.8% | 708.8 s (1317) |
| Verilog-AMS | VerA | vera 0.23.0 | 753 | 0 | 0 | 100.0% | 5.8 s (18) |
| Verilog-AMS | OpenVAF-Reloaded | openvaf-r v24.0.3mob | 18 | 66 | 669 | 2.4% | 1.0 s (18) |
| SPICE | ESPice | espice 0.20.0 (VerA 0.23.0 0bc0092b345e7b87977e7240660ce6767ea78367; backends: cpu) | 1034 | 218 | 31 | 80.6% | 56.5 s (341) |
| SPICE | circuit-spice | circuit-spice f287cdca, built for x86-64-v3 | 751 | 110 | 422 | 58.5% | 18.7 s (341) |
| SPICE | ngspice | ngspice-47, netlists by SPRack 0.9.3 | 718 | 252 | 313 | 56.0% | 55.2 s (341) |
| SPICE | Xyce | Xyce Release 7.10.0-opensource, netlists by SPRack 0.9.3 | 498 | 74 | 711 | 38.8% | 121.0 s (341) |
| SPICE | VACASK | VACASK d43049e, models by openvaf-r v24.0.3mob, netlists by SPRack 0.9.3 | 464 | 38 | 781 | 36.2% | 59.8 s (341) |

</details>
<!-- conformance:end -->

## Cost against size

What a netlist costs in ESPice, ngspice, Xyce, VACASK and circuit-spice, by
analysis and by the number of devices: every deck of `tests/netlist/`, measured
every Monday on one machine by `tools/scaling.sh` and drawn by `tools/scaling.py`.
circuit-spice comes from the authors of this suite, and so does ESPice. Each
program is as it comes from its makers, with its own choice of threads; ngspice
runs the large decks with both its solvers and counts with the faster right
answer. circuit-spice and VACASK's models are compiled for the processor's vector
units, the others for any x86-64. All run at the deck's own tolerances (`reltol=1e-3` in the decks of size). One `reltol` is not one accuracy:
two right answers may still differ by the deck's tolerance, and a program may be
faster for being nearer to it. Since its commit 6951aa25 (28 December 2026)
circuit-spice finds the equal parts of a deck and computes each kind once. In the
decks of size nearly all cells are alike, so its full lines there show how fast it
reads and writes a deck more than how fast it solves one: compare it by the dashed
lines, where no two transistors are alike. Times on a shared runner move by some 20%. The
small decks that cost ESPice ten seconds and more hold Verilog-A, which it
compiles at each run; the others do not take them. A program that names a word
of a deck as unknown to it does not support that deck, and one that takes a deck
and does not end it is without an answer: one rule for all five, in their configs.
To measure again, with Nix and nothing else running:

```sh
tools/scaling.sh && python3 tools/scaling.py results/scaling
```

<!-- scaling:start -->
Measured 2026-12-28 on Intel(R) Xeon(R) 6975P-C, 4 processors, 15 GB: every program on the same machine, one after another, one run at a time, one run each.

- ESPice: espice 0.20.0 (VerA 0.23.0 0bc0092b345e7b87977e7240660ce6767ea78367; backends: cpu)
- ngspice: ngspice-47, netlists by SPRack 0.9.3
- Xyce: Xyce Release 7.10.0-opensource, netlists by SPRack 0.9.3
- VACASK: VACASK d43049e, models by openvaf-r v24.0.3mob, netlists by SPRack 0.9.3
- circuit-spice: circuit-spice 0d8e62a7, built for x86-64-v3

Seconds are the whole process, the reading of the deck too. A start alone costs, by the median `.op` of under 10 devices, ESPice 4 ms, ngspice 5 ms, Xyce 48 ms, VACASK 12 ms, circuit-spice 2 ms: to the left of 100 devices that is what one sees. Memory is the peak resident set. A full mark is a right answer, a hollow one a wrong answer, which is no speed; a deck without an answer has no mark and is counted under each picture. The large marks on a line are one circuit in several sizes (`tests/netlist/sized/`), the faint ones the rest of the suite. The dashed line is the same circuit with no two transistors alike: equal cells flatter whoever computes them together, and a real netlist has few.

![.op: seconds against devices](docs/scaling/op-time.svg)

*.op, seconds, 222 decks. ESPice ran 190, 15 wrong, 1 without an answer, 32 not supported; ngspice ran 163, 2 wrong, 1 without an answer, 59 not supported; Xyce ran 145, 18 wrong, 0 without an answer, 77 not supported; VACASK ran 135, 5 wrong, 0 without an answer, 87 not supported; circuit-spice ran 171, 3 wrong, 8 without an answer, 51 not supported.*

![.op: peak of memory against devices](docs/scaling/op-memory.svg)

*.op, memory, the same decks. ESPice ran 190, 15 wrong, 1 without an answer, 32 not supported; ngspice ran 163, 2 wrong, 1 without an answer, 59 not supported; Xyce ran 145, 18 wrong, 0 without an answer, 77 not supported; VACASK ran 135, 5 wrong, 0 without an answer, 87 not supported; circuit-spice ran 171, 3 wrong, 8 without an answer, 51 not supported. The floor is the program itself, loaded: ESPice 14 MiB, ngspice 14 MiB, Xyce 59 MiB, VACASK 19 MiB, circuit-spice 9 MiB.*

<details><summary>The decks of size: seconds, MiB</summary>

| Deck | Devices | ESPice | ngspice | Xyce | VACASK | circuit-spice |
|---|---:|---:|---:|---:|---:|---:|
| `op_power_grid_10` | 12 | 0.005, 16 | 0.007, 14 | 0.049, 61 | 0.014, 20 | 0.002, 11 |
| `op_power_grid_100` | 94 | 0.005, 16 | 0.007, 14 | 0.049, 62 | 0.014, 20 | 0.002, 11 |
| `op_power_grid_1000` | 946 | 0.008, 18 | 0.013, 17 | 0.073, 67 | 0.021, 24 | 0.003, 11 |
| `op_power_grid_unlike_1000` | 946 | 0.016, 21 | 0.015, 17 | 0.078, 68 | 0.023, 24 | 0.006, 17 |
| `op_power_grid_10000` | 9,922 | 0.055, 50 | 0.087, 40 | 0.374, 130 | 0.119, 63 | 0.012, 23 |
| `op_power_grid_unlike_10000` | 9,922 | 0.119, 76 | 0.111, 47 | 0.450, 129 | 0.145, 64 | 0.040, 65 |
| `op_power_grid_100000` | 98,178 | 0.726, 464 | 1.20, 274 | 4.35, 773 | 1.59, 450 | 0.125, 132 |

</details>

![.dc: seconds against devices](docs/scaling/dc-time.svg)

*.dc, seconds, 161 decks. ESPice ran 155, 9 wrong, 7 without an answer, 6 not supported; ngspice ran 136, 3 wrong, 9 without an answer, 25 not supported; Xyce ran 107, 17 wrong, 0 without an answer, 54 not supported; VACASK ran 103, 3 wrong, 0 without an answer, 58 not supported; circuit-spice ran 140, 3 wrong, 2 without an answer, 21 not supported.*

![.dc: peak of memory against devices](docs/scaling/dc-memory.svg)

*.dc, memory, the same decks. ESPice ran 155, 9 wrong, 7 without an answer, 6 not supported; ngspice ran 136, 3 wrong, 9 without an answer, 25 not supported; Xyce ran 107, 17 wrong, 0 without an answer, 54 not supported; VACASK ran 103, 3 wrong, 0 without an answer, 58 not supported; circuit-spice ran 140, 3 wrong, 2 without an answer, 21 not supported. The floor is the program itself, loaded: ESPice 14 MiB, ngspice 14 MiB, Xyce 60 MiB, VACASK 19 MiB, circuit-spice 9 MiB.*

<details><summary>The decks of size: seconds, MiB</summary>

| Deck | Devices | ESPice | ngspice | Xyce | VACASK | circuit-spice |
|---|---:|---:|---:|---:|---:|---:|
| `dc_clock_tree_10` | 11 | 0.005, 16 | 0.007, 14 | 0.051, 61 | 0.014, 20 | 0.002, 11 |
| `dc_clock_tree_100` | 104 | 0.008, 17 | 0.009, 15 | 0.054, 62 | 0.017, 20 | 0.002, 11 |
| `dc_clock_tree_1000` | 1,034 | 0.040, 20 | 0.028, 18 | 0.113, 68 | 0.061, 28 | 0.005, 11 |
| `dc_clock_tree_unlike_1000` | 1,034 | 0.059, 30 | 0.031, 19 | 0.121, 71 | 0.064, 27 | 0.017, 23 |
| `dc_clock_tree_10000` | 10,334 | 0.407, 65 | 0.230, 57 | 0.766, 155 | 0.572, 98 | 0.025, 26 |
| `dc_clock_tree_unlike_10000` | 10,334 | 0.434, 137 | 0.277, 69 | 0.934, 159 | 0.569, 98 | 0.117, 109 |
| `dc_clock_tree_100000` | 103,334 | 2.84, 502 | 2.83, 438 | 9.70, 1035 | 8.22, 805 | 0.223, 137 |

</details>

![.ac: seconds against devices](docs/scaling/ac-time.svg)

*.ac, seconds, 154 decks. ESPice ran 150, 16 wrong, 7 without an answer, 4 not supported; ngspice ran 125, 4 wrong, 5 without an answer, 29 not supported; Xyce ran 99, 7 wrong, 2 without an answer, 55 not supported; VACASK ran 96, 5 wrong, 0 without an answer, 58 not supported; circuit-spice ran 126, 3 wrong, 12 without an answer, 28 not supported.*

![.ac: peak of memory against devices](docs/scaling/ac-memory.svg)

*.ac, memory, the same decks. ESPice ran 150, 16 wrong, 7 without an answer, 4 not supported; ngspice ran 125, 4 wrong, 5 without an answer, 29 not supported; Xyce ran 99, 7 wrong, 2 without an answer, 55 not supported; VACASK ran 96, 5 wrong, 0 without an answer, 58 not supported; circuit-spice ran 126, 3 wrong, 12 without an answer, 28 not supported. The floor is the program itself, loaded: ESPice 14 MiB, ngspice 14 MiB, Xyce 60 MiB, VACASK 19 MiB, circuit-spice 9 MiB.*

<details><summary>The decks of size: seconds, MiB</summary>

| Deck | Devices | ESPice | ngspice | Xyce | VACASK | circuit-spice |
|---|---:|---:|---:|---:|---:|---:|
| `ac_amplifier_10` | 12 | 0.004, 16 | 0.006, 14 | 0.049, 61 | 0.014, 20 | 0.002, 11 |
| `ac_amplifier_100` | 108 | 0.005, 17 | 0.006, 14 | 0.050, 62 | 0.013, 20 | 0.002, 11 |
| `ac_amplifier_1000` | 1,068 | 0.009, 19 | 0.011, 16 | 0.073, 67 | 0.021, 24 | 0.003, 16 |
| `ac_amplifier_unlike_1000` | 1,068 | 0.014, 20 | 0.013, 17 | 0.080, 67 | 0.024, 24 | 0.006, 24 |
| `ac_amplifier_10000` | 10,668 | 0.073, 45 | 0.078, 30 | 0.436, 250 | 0.127, 56 | 0.014, 64 |
| `ac_amplifier_unlike_10000` | 10,668 | 0.096, 61 | 0.095, 36 | 0.477, 252 | 0.139, 57 | 0.033, 91 |
| `ac_amplifier_100000` | 106,668 | 0.491, 286 | 1.08, 208 | no answer | 1.58, 378 | 0.108, 406 |

</details>

![.tran: seconds against devices](docs/scaling/tran-time.svg)

*.tran, seconds, 249 decks. ESPice ran 231, 11 wrong, 17 without an answer, 18 not supported; ngspice ran 176, 12 wrong, 6 without an answer, 73 not supported; Xyce ran 120, 12 wrong, 9 without an answer, 129 not supported; VACASK ran 86, 9 wrong, 0 without an answer, 163 not supported; circuit-spice ran 170, 10 wrong, 30 without an answer, 79 not supported.*

![.tran: peak of memory against devices](docs/scaling/tran-memory.svg)

*.tran, memory, the same decks. ESPice ran 231, 11 wrong, 17 without an answer, 18 not supported; ngspice ran 176, 12 wrong, 6 without an answer, 73 not supported; Xyce ran 120, 12 wrong, 9 without an answer, 129 not supported; VACASK ran 86, 9 wrong, 0 without an answer, 163 not supported; circuit-spice ran 170, 10 wrong, 30 without an answer, 79 not supported. The floor is the program itself, loaded: ESPice 14 MiB, ngspice 14 MiB, Xyce 58 MiB, VACASK 20 MiB, circuit-spice 9 MiB.*

<details><summary>The decks of size: seconds, MiB</summary>

| Deck | Devices | ESPice | ngspice | Xyce | VACASK | circuit-spice |
|---|---:|---:|---:|---:|---:|---:|
| `tran_clock_tree_10` | 11 | 0.009, 16 | 0.024, 14 | 0.055, 61 | 0.016, 20 | 0.003, 11 |
| `tran_clock_tree_100` | 104 | 0.045, 17 | 0.051, 15 | 0.086, 62 | 0.047, 21 | 0.008, 11 |
| `tran_clock_tree_1000` | 1,034 | 0.408, 20 | 0.292, 18 | 0.479, 68 | 0.461, 28 | 0.048, 18 |
| `tran_clock_tree_unlike_1000` | 1,034 | 0.446, 30 | 0.283, 19 | 0.533, 71 | 0.463, 28 | 0.261, 28 |
| `tran_clock_tree_10000` | 10,334 | 4.44, 67 | 2.23, 57 | 4.14, 156 | 5.15, 103 | 0.326, 72 |
| `tran_clock_tree_unlike_10000` | 10,334 | 3.04, 137 | 2.33, 69 | 5.08, 159 | 5.20, 103 | 1.99, 154 |
| `tran_clock_tree_100000` | 103,334 | 32, 511 | 34, 439 | 56, 1038 | 75, 851 | 2.82, 525 |

</details>

![.tf: seconds against devices](docs/scaling/tf-time.svg)

*.tf, seconds, 23 decks. ESPice ran 22, 0 wrong, 0 without an answer, 1 not supported; ngspice ran 22, 1 wrong, 0 without an answer, 1 not supported; Xyce ran 0, 0 wrong, 0 without an answer, 23 not supported; VACASK ran 22, 1 wrong, 0 without an answer, 1 not supported; circuit-spice ran 22, 1 wrong, 0 without an answer, 1 not supported.*

![.tf: peak of memory against devices](docs/scaling/tf-memory.svg)

*.tf, memory, the same decks. ESPice ran 22, 0 wrong, 0 without an answer, 1 not supported; ngspice ran 22, 1 wrong, 0 without an answer, 1 not supported; Xyce ran 0, 0 wrong, 0 without an answer, 23 not supported; VACASK ran 22, 1 wrong, 0 without an answer, 1 not supported; circuit-spice ran 22, 1 wrong, 0 without an answer, 1 not supported. The floor is the program itself, loaded: ESPice 14 MiB, ngspice 14 MiB, VACASK 19 MiB, circuit-spice 9 MiB.*

<details><summary>The decks of size: seconds, MiB</summary>

| Deck | Devices | ESPice | ngspice | Xyce | VACASK | circuit-spice |
|---|---:|---:|---:|---:|---:|---:|
| `tf_amplifier_10` | 12 | 0.005, 16 | 0.007, 14 | - | 0.014, 20 | 0.002, 11 |
| `tf_amplifier_100` | 108 | 0.005, 16 | 0.007, 14 | - | 0.014, 20 | 0.002, 11 |
| `tf_amplifier_1000` | 1,068 | 0.007, 18 | 0.011, 16 | - | 0.020, 23 | 0.003, 11 |
| `tf_amplifier_unlike_1000` | 1,068 | 0.013, 19 | 0.012, 17 | - | 0.021, 23 | 0.005, 17 |
| `tf_amplifier_10000` | 10,668 | 0.066, 35 | 0.059, 33 | - | 0.093, 52 | 0.008, 21 |
| `tf_amplifier_unlike_10000` | 10,668 | 0.077, 56 | 0.076, 39 | - | 0.106, 52 | 0.027, 52 |
| `tf_amplifier_100000` | 106,668 | 0.335, 205 | 0.674, 205 | - | 1.28, 335 | 0.057, 101 |

</details>

![.sens: seconds against devices](docs/scaling/sens-time.svg)

*.sens, seconds, 15 decks. ESPice ran 15, 0 wrong, 2 without an answer, 0 not supported; ngspice ran 15, 2 wrong, 0 without an answer, 0 not supported; Xyce ran 0, 0 wrong, 0 without an answer, 15 not supported; VACASK ran 0, 0 wrong, 0 without an answer, 15 not supported; circuit-spice ran 14, 0 wrong, 1 without an answer, 1 not supported.*

![.sens: peak of memory against devices](docs/scaling/sens-memory.svg)

*.sens, memory, the same decks. ESPice ran 15, 0 wrong, 2 without an answer, 0 not supported; ngspice ran 15, 2 wrong, 0 without an answer, 0 not supported; Xyce ran 0, 0 wrong, 0 without an answer, 15 not supported; VACASK ran 0, 0 wrong, 0 without an answer, 15 not supported; circuit-spice ran 14, 0 wrong, 1 without an answer, 1 not supported. The floor is the program itself, loaded: ESPice 14 MiB, ngspice 14 MiB, circuit-spice 9 MiB.*

<details><summary>The decks of size: seconds, MiB</summary>

| Deck | Devices | ESPice | ngspice | Xyce | VACASK | circuit-spice |
|---|---:|---:|---:|---:|---:|---:|
| `sens_divider_10` | 13 | 0.005, 14 | 0.006, 14 | - | - | 0.002, 9 |
| `sens_divider_100` | 103 | 0.005, 15 | 0.012, 15 | - | - | 0.002, 9 |
| `sens_divider_1000` | 1,003 | 0.071, 16 | 0.279, 19 | - | - | 0.002, 9 |
| `sens_divider_10000` | 10,003 | 6.67, 33 | 32, 71 | - | - | 0.009, 26 |

</details>

![.pz: seconds against devices](docs/scaling/pz-time.svg)

*.pz, seconds, 29 decks. ESPice ran 29, 0 wrong, 0 without an answer, 0 not supported; ngspice ran 29, 2 wrong, 18 without an answer, 0 not supported; Xyce ran 0, 0 wrong, 0 without an answer, 29 not supported; VACASK ran 0, 0 wrong, 0 without an answer, 29 not supported; circuit-spice ran 29, 1 wrong, 5 without an answer, 0 not supported.*

![.pz: peak of memory against devices](docs/scaling/pz-memory.svg)

*.pz, memory, the same decks. ESPice ran 29, 0 wrong, 0 without an answer, 0 not supported; ngspice ran 29, 2 wrong, 18 without an answer, 0 not supported; Xyce ran 0, 0 wrong, 0 without an answer, 29 not supported; VACASK ran 0, 0 wrong, 0 without an answer, 29 not supported; circuit-spice ran 29, 1 wrong, 5 without an answer, 0 not supported. The floor is the program itself, loaded: ESPice 14 MiB, ngspice 14 MiB, circuit-spice 9 MiB.*

<details><summary>The decks of size: seconds, MiB</summary>

| Deck | Devices | ESPice | ngspice | Xyce | VACASK | circuit-spice |
|---|---:|---:|---:|---:|---:|---:|
| `pz_rc_line_10` | 11 | 0.005, 15 | 0.006, 14 | - | - | 0.002, 9 |
| `pz_rc_line_100` | 101 | 0.005, 15 | 0.009, 14 | - | - | 0.002, 9 |
| `pz_rc_line_1000` | 1,001 | 0.134, 23 | wrong (0.074, 15) | - | - | wrong (0.010, 15) |

</details>

![.noise: seconds against devices](docs/scaling/noise-time.svg)

*.noise, seconds, 75 decks. ESPice ran 70, 5 wrong, 2 without an answer, 5 not supported; ngspice ran 57, 2 wrong, 0 without an answer, 18 not supported; Xyce ran 44, 6 wrong, 1 without an answer, 31 not supported; VACASK ran 50, 13 wrong, 0 without an answer, 25 not supported; circuit-spice ran 60, 6 wrong, 2 without an answer, 15 not supported.*

![.noise: peak of memory against devices](docs/scaling/noise-memory.svg)

*.noise, memory, the same decks. ESPice ran 70, 5 wrong, 2 without an answer, 5 not supported; ngspice ran 57, 2 wrong, 0 without an answer, 18 not supported; Xyce ran 44, 6 wrong, 1 without an answer, 31 not supported; VACASK ran 50, 13 wrong, 0 without an answer, 25 not supported; circuit-spice ran 60, 6 wrong, 2 without an answer, 15 not supported. The floor is the program itself, loaded: ESPice 14 MiB, ngspice 14 MiB, Xyce 60 MiB, VACASK 19 MiB, circuit-spice 9 MiB.*

<details><summary>The decks of size: seconds, MiB</summary>

| Deck | Devices | ESPice | ngspice | Xyce | VACASK | circuit-spice |
|---|---:|---:|---:|---:|---:|---:|
| `noise_amplifier_10` | 12 | 0.005, 16 | 0.007, 15 | 0.050, 61 | 0.013, 20 | 0.002, 11 |
| `noise_amplifier_100` | 108 | 0.007, 17 | 0.007, 14 | 0.051, 62 | 0.014, 20 | 0.002, 11 |
| `noise_amplifier_1000` | 1,068 | 0.016, 22 | 0.015, 16 | 0.091, 68 | 0.024, 24 | 0.004, 17 |
| `noise_amplifier_unlike_1000` | 1,068 | 0.023, 28 | 0.017, 17 | 0.095, 68 | 0.027, 24 | 0.007, 23 |
| `noise_amplifier_10000` | 10,668 | 0.141, 77 | 0.135, 31 | 0.641, 260 | 0.164, 58 | 0.032, 66 |
| `noise_amplifier_unlike_10000` | 10,668 | 0.173, 127 | 0.158, 36 | 0.672, 262 | 0.180, 59 | 0.053, 97 |
| `noise_amplifier_100000` | 106,668 | 1.14, 608 | 4.11, 184 | no answer | 2.20, 398 | 0.388, 442 |

</details>

![.disto: seconds against devices](docs/scaling/disto-time.svg)

*.disto, seconds, 17 decks. ESPice ran 16, 0 wrong, 0 without an answer, 1 not supported; ngspice ran 10, 0 wrong, 0 without an answer, 7 not supported; Xyce ran 0, 0 wrong, 0 without an answer, 17 not supported; VACASK ran 0, 0 wrong, 0 without an answer, 17 not supported; circuit-spice ran 0, 0 wrong, 0 without an answer, 17 not supported.*

![.disto: peak of memory against devices](docs/scaling/disto-memory.svg)

*.disto, memory, the same decks. ESPice ran 16, 0 wrong, 0 without an answer, 1 not supported; ngspice ran 10, 0 wrong, 0 without an answer, 7 not supported; Xyce ran 0, 0 wrong, 0 without an answer, 17 not supported; VACASK ran 0, 0 wrong, 0 without an answer, 17 not supported; circuit-spice ran 0, 0 wrong, 0 without an answer, 17 not supported. The floor is the program itself, loaded: ESPice 14 MiB, ngspice 14 MiB.*

![.sp: seconds against devices](docs/scaling/sp-time.svg)

*.sp, seconds, 41 decks. ESPice ran 41, 0 wrong, 5 without an answer, 0 not supported; ngspice ran 32, 0 wrong, 14 without an answer, 9 not supported; Xyce ran 30, 1 wrong, 2 without an answer, 11 not supported; VACASK ran 0, 0 wrong, 0 without an answer, 41 not supported; circuit-spice ran 33, 0 wrong, 4 without an answer, 8 not supported.*

![.sp: peak of memory against devices](docs/scaling/sp-memory.svg)

*.sp, memory, the same decks. ESPice ran 41, 0 wrong, 5 without an answer, 0 not supported; ngspice ran 32, 0 wrong, 14 without an answer, 9 not supported; Xyce ran 30, 1 wrong, 2 without an answer, 11 not supported; VACASK ran 0, 0 wrong, 0 without an answer, 41 not supported; circuit-spice ran 33, 0 wrong, 4 without an answer, 8 not supported. The floor is the program itself, loaded: ESPice 14 MiB, ngspice 14 MiB, Xyce 61 MiB, circuit-spice 9 MiB.*

<details><summary>The decks of size: seconds, MiB</summary>

| Deck | Devices | ESPice | ngspice | Xyce | VACASK | circuit-spice |
|---|---:|---:|---:|---:|---:|---:|
| `sp_amplifier_10` | 14 | 0.005, 16 | 0.007, 14 | 0.052, 62 | - | 0.002, 11 |
| `sp_amplifier_100` | 110 | 0.005, 17 | 0.008, 14 | 0.052, 62 | - | 0.002, 11 |
| `sp_amplifier_1000` | 1,070 | 0.009, 19 | 0.012, 16 | 0.083, 67 | - | 0.004, 18 |
| `sp_amplifier_unlike_1000` | 1,070 | 0.015, 21 | 0.014, 17 | 0.084, 68 | - | 0.007, 24 |
| `sp_amplifier_10000` | 10,670 | 0.075, 45 | 0.086, 31 | 0.502, 250 | - | 0.019, 75 |
| `sp_amplifier_unlike_10000` | 10,670 | 0.098, 61 | 0.102, 37 | 0.525, 253 | - | 0.038, 107 |
| `sp_amplifier_100000` | 106,670 | 0.522, 288 | 1.29, 210 | no answer | - | 0.175, 476 |

</details>

![.four: seconds against devices](docs/scaling/four-time.svg)

*.four, seconds, 22 decks. ESPice ran 22, 0 wrong, 0 without an answer, 0 not supported; ngspice ran 22, 1 wrong, 0 without an answer, 0 not supported; Xyce ran 19, 0 wrong, 0 without an answer, 3 not supported; VACASK ran 0, 0 wrong, 0 without an answer, 22 not supported; circuit-spice ran 22, 0 wrong, 0 without an answer, 0 not supported.*

![.four: peak of memory against devices](docs/scaling/four-memory.svg)

*.four, memory, the same decks. ESPice ran 22, 0 wrong, 0 without an answer, 0 not supported; ngspice ran 22, 1 wrong, 0 without an answer, 0 not supported; Xyce ran 19, 0 wrong, 0 without an answer, 3 not supported; VACASK ran 0, 0 wrong, 0 without an answer, 22 not supported; circuit-spice ran 22, 0 wrong, 0 without an answer, 0 not supported. The floor is the program itself, loaded: ESPice 14 MiB, ngspice 14 MiB, Xyce 60 MiB, circuit-spice 9 MiB.*

<details><summary>The decks of size: seconds, MiB</summary>

| Deck | Devices | ESPice | ngspice | Xyce | VACASK | circuit-spice |
|---|---:|---:|---:|---:|---:|---:|
| `four_amplifier_10` | 12 | 0.011, 16 | 0.055, 14 | 0.070, 61 | - | 0.004, 11 |
| `four_amplifier_100` | 108 | 0.056, 17 | 0.119, 14 | 0.116, 62 | - | 0.012, 14 |
| `four_amplifier_1000` | 1,068 | 0.532, 19 | 0.407, 16 | 0.610, 67 | - | 0.071, 27 |
| `four_amplifier_unlike_1000` | 1,068 | 0.473, 23 | 0.412, 17 | 0.660, 67 | - | 0.124, 35 |
| `four_amplifier_10000` | 10,668 | 18, 48 | 3.69, 34 | 7.23, 115 | - | 0.558, 192 |
| `four_amplifier_unlike_10000` | 10,668 | 3.47, 80 | 3.65, 39 | 7.97, 117 | - | 3.04, 222 |
| `four_amplifier_100000` | 106,668 | 31, 307 | 52, 210 | 86, 641 | - | 5.20, 1630 |

</details>

![.fft: seconds against devices](docs/scaling/fft-time.svg)

*.fft, seconds, 8 decks. ESPice ran 8, 6 wrong, 0 without an answer, 0 not supported; ngspice ran 0, 0 wrong, 0 without an answer, 8 not supported; Xyce ran 0, 0 wrong, 0 without an answer, 8 not supported; VACASK ran 0, 0 wrong, 0 without an answer, 8 not supported; circuit-spice ran 8, 0 wrong, 2 without an answer, 0 not supported.*

![.fft: peak of memory against devices](docs/scaling/fft-memory.svg)

*.fft, memory, the same decks. ESPice ran 8, 6 wrong, 0 without an answer, 0 not supported; ngspice ran 0, 0 wrong, 0 without an answer, 8 not supported; Xyce ran 0, 0 wrong, 0 without an answer, 8 not supported; VACASK ran 0, 0 wrong, 0 without an answer, 8 not supported; circuit-spice ran 8, 0 wrong, 2 without an answer, 0 not supported. The floor is the program itself, loaded: ESPice 16 MiB, circuit-spice 9 MiB.*

![.hb and .pss: seconds against devices](docs/scaling/periodic-time.svg)

*.hb and .pss, seconds, 69 decks. ESPice ran 62, 3 wrong, 4 without an answer, 7 not supported; ngspice ran 0, 0 wrong, 0 without an answer, 69 not supported; Xyce ran 16, 3 wrong, 0 without an answer, 53 not supported; VACASK ran 16, 2 wrong, 0 without an answer, 53 not supported; circuit-spice ran 48, 0 wrong, 12 without an answer, 21 not supported.*

![.hb and .pss: peak of memory against devices](docs/scaling/periodic-memory.svg)

*.hb and .pss, memory, the same decks. ESPice ran 62, 3 wrong, 4 without an answer, 7 not supported; ngspice ran 0, 0 wrong, 0 without an answer, 69 not supported; Xyce ran 16, 3 wrong, 0 without an answer, 53 not supported; VACASK ran 16, 2 wrong, 0 without an answer, 53 not supported; circuit-spice ran 48, 0 wrong, 12 without an answer, 21 not supported. The floor is the program itself, loaded: ESPice 14 MiB, Xyce 62 MiB, VACASK 20 MiB, circuit-spice 9 MiB.*

<details><summary>The decks of size: seconds, MiB</summary>

| Deck | Devices | ESPice | ngspice | Xyce | VACASK | circuit-spice |
|---|---:|---:|---:|---:|---:|---:|
| `hb_amplifier_10` | 12 | 0.005, 16 | - | 0.057, 64 | 0.015, 21 | 0.003, 15 |
| `hb_amplifier_100` | 108 | 0.008, 17 | - | 0.076, 69 | 0.030, 24 | 0.006, 19 |
| `hb_amplifier_1000` | 1,068 | 0.038, 25 | - | 0.346, 116 | 0.214, 48 | 0.032, 36 |
| `hb_amplifier_unlike_1000` | 1,068 | 0.045, 27 | - | 0.359, 116 | 0.229, 48 | 0.052, 40 |
| `hb_amplifier_10000` | 10,668 | 0.336, 108 | - | 3.05, 596 | 2.97, 314 | 0.340, 183 |
| `hb_amplifier_unlike_10000` | 10,668 | 0.354, 124 | - | 3.24, 597 | 4.97, 371 | 0.424, 208 |
| `hb_amplifier_100000` | 106,668 | 3.22, 912 | - | wrong (42, 5435) | 43, 3156 | 3.59, 1465 |

</details>

![.pnoise: seconds against devices](docs/scaling/pnoise-time.svg)

*.pnoise, seconds, 8 decks. ESPice ran 8, 7 wrong, 0 without an answer, 0 not supported; ngspice ran 0, 0 wrong, 0 without an answer, 8 not supported; Xyce ran 0, 0 wrong, 0 without an answer, 8 not supported; VACASK ran 0, 0 wrong, 0 without an answer, 8 not supported; circuit-spice ran 8, 0 wrong, 0 without an answer, 0 not supported.*

![.pnoise: peak of memory against devices](docs/scaling/pnoise-memory.svg)

*.pnoise, memory, the same decks. ESPice ran 8, 7 wrong, 0 without an answer, 0 not supported; ngspice ran 0, 0 wrong, 0 without an answer, 8 not supported; Xyce ran 0, 0 wrong, 0 without an answer, 8 not supported; VACASK ran 0, 0 wrong, 0 without an answer, 8 not supported; circuit-spice ran 8, 0 wrong, 0 without an answer, 0 not supported. The floor is the program itself, loaded: ESPice 14 MiB, circuit-spice 13 MiB.*

![.mc: seconds against devices](docs/scaling/mc-time.svg)

*.mc, seconds, 10 decks. ESPice ran 10, 0 wrong, 0 without an answer, 0 not supported; ngspice ran 0, 0 wrong, 0 without an answer, 10 not supported; Xyce ran 0, 0 wrong, 0 without an answer, 10 not supported; VACASK ran 0, 0 wrong, 0 without an answer, 10 not supported; circuit-spice ran 10, 0 wrong, 0 without an answer, 0 not supported.*

![.mc: peak of memory against devices](docs/scaling/mc-memory.svg)

*.mc, memory, the same decks. ESPice ran 10, 0 wrong, 0 without an answer, 0 not supported; ngspice ran 0, 0 wrong, 0 without an answer, 10 not supported; Xyce ran 0, 0 wrong, 0 without an answer, 10 not supported; VACASK ran 0, 0 wrong, 0 without an answer, 10 not supported; circuit-spice ran 10, 0 wrong, 0 without an answer, 0 not supported. The floor is the program itself, loaded: ESPice 14 MiB, circuit-spice 9 MiB.*

No chart, for fewer than two of these programs have a right answer there: .stb, .pac.
<!-- scaling:end -->

## License

The tests imported from VerA and ESPice are Apache-2.0. Each submodule keeps its own
license; nothing of theirs is copied into this tree.
