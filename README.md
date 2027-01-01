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
Measured 2027-01-01 by `.github/workflows/conformance.yml`, each tool at its latest version (`tools/fetch.sh` says which).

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
| Verilog (IEEE 1364-2005) | VerA | vera 0.23.0 | 3567 | 3 | 0 | 99.9% | 22.6 s (2250) |
| Verilog (IEEE 1364-2005) | Icarus Verilog | Icarus Verilog version 13.0 (stable) (v13_0) | 2978 | 550 | 42 | 83.4% | 45.6 s (2250) |
| Verilog (IEEE 1364-2005) | Verilator | Verilator 5.054 2026-11-01 rev v5.054 | 2437 | 1091 | 42 | 68.3% | 23349.0 s (2250) |
| Verilog-A | VerA | vera 0.23.0 | 2386 | 8 | 0 | 99.7% | 492.3 s (1306) |
| Verilog-A | OpenVAF-Reloaded | openvaf-r v24.0.3mob | 1308 | 787 | 299 | 54.6% | 832.2 s (1306) |
| Verilog-AMS | VerA | vera 0.23.0 | 753 | 3 | 0 | 99.6% | 3.4 s (18) |
| Verilog-AMS | OpenVAF-Reloaded | openvaf-r v24.0.3mob | 18 | 66 | 672 | 2.4% | 1.7 s (18) |
| SPICE | ESPice | espice 0.20.0 (VerA 0.23.0 0bc0092b345e7b87977e7240660ce6767ea78367; backends: cpu) | 1035 | 217 | 31 | 80.7% | 44.6 s (341) |
| SPICE | ngspice | ngspice-47, netlists by SPRack 0.9.3 | 719 | 251 | 313 | 56.0% | 46.7 s (341) |
| SPICE | Xyce | Xyce Release 7.10.0-opensource, netlists by SPRack 0.9.3 | 498 | 74 | 711 | 38.8% | 101.2 s (341) |
| SPICE | VACASK | VACASK d43049e, models by openvaf-r v24.0.3mob, netlists by SPRack 0.9.3 | 464 | 38 | 781 | 36.2% | 77.2 s (341) |
| SPICE | circuit-spice | could not be fetched or built this week: error: no model compiler at '/home/runner/work/Conformance-Suite/Conformance-Suite/result-circuit-spice-source/core-models' | - | - | - | - | - |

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
Measured 2027-01-01 on AMD EPYC 7763 64-Core Processor, 4 processors, 16 GB: every program on the same machine, one after another, one run at a time, one run each.

- ESPice: espice 0.20.0 (VerA 0.23.0 0bc0092b345e7b87977e7240660ce6767ea78367; backends: cpu)
- ngspice: ngspice-47, netlists by SPRack 0.9.3
- Xyce: Xyce Release 7.10.0-opensource, netlists by SPRack 0.9.3
- VACASK: VACASK d43049e, models by openvaf-r v24.0.3mob, netlists by SPRack 0.9.3
- **circuit-spice is missing in the run of 2027-01-01**: could not be fetched or built this week: error: no model compiler at '/home/runner/work/Conformance-Suite/Conformance-Suite/result-circuit-spice-source/core-models'

Seconds are the whole process, the reading of the deck too. A start alone costs, by the median `.op` of under 10 devices, ESPice 7 ms, ngspice 9 ms, Xyce 63 ms, VACASK 18 ms: to the left of 100 devices that is what one sees. Memory is the peak resident set. A full mark is a right answer, a hollow one a wrong answer, which is no speed; a deck without an answer has no mark and is counted under each picture. The large marks on a line are one circuit in several sizes (`tests/netlist/sized/`), the faint ones the rest of the suite. The dashed line is the same circuit with no two transistors alike: equal cells flatter whoever computes them together, and a real netlist has few.

![.op: seconds against devices](docs/scaling/op-time.svg)

*.op, seconds, 222 decks. ESPice ran 190, 15 wrong, 1 without an answer, 32 not supported; ngspice ran 163, 2 wrong, 1 without an answer, 59 not supported; Xyce ran 145, 18 wrong, 0 without an answer, 77 not supported; VACASK ran 135, 5 wrong, 0 without an answer, 87 not supported.*

![.op: peak of memory against devices](docs/scaling/op-memory.svg)

*.op, memory, the same decks. ESPice ran 190, 15 wrong, 1 without an answer, 32 not supported; ngspice ran 163, 2 wrong, 1 without an answer, 59 not supported; Xyce ran 145, 18 wrong, 0 without an answer, 77 not supported; VACASK ran 135, 5 wrong, 0 without an answer, 87 not supported. The floor is the program itself, loaded: ESPice 14 MiB, ngspice 14 MiB, Xyce 59 MiB, VACASK 19 MiB.*

<details><summary>The decks of size: seconds, MiB</summary>

| Deck | Devices | ESPice | ngspice | Xyce | VACASK |
|---|---:|---:|---:|---:|---:|
| `op_power_grid_10` | 12 | 0.007, 16 | 0.010, 14 | 0.085, 61 | 0.018, 20 |
| `op_power_grid_100` | 94 | 0.008, 16 | 0.011, 14 | 0.093, 62 | 0.020, 20 |
| `op_power_grid_1000` | 946 | 0.014, 18 | 0.020, 17 | 0.125, 65 | 0.028, 24 |
| `op_power_grid_unlike_1000` | 946 | 0.025, 21 | 0.021, 17 | 0.106, 67 | 0.033, 24 |
| `op_power_grid_10000` | 9,922 | 0.081, 50 | 0.117, 40 | 0.602, 129 | 0.158, 63 |
| `op_power_grid_unlike_10000` | 9,922 | 0.180, 76 | 0.141, 47 | 0.699, 128 | 0.202, 64 |
| `op_power_grid_100000` | 98,178 | 0.987, 464 | 1.56, 273 | 6.40, 772 | 2.25, 450 |

</details>

![.dc: seconds against devices](docs/scaling/dc-time.svg)

*.dc, seconds, 161 decks. ESPice ran 155, 9 wrong, 7 without an answer, 6 not supported; ngspice ran 136, 3 wrong, 9 without an answer, 25 not supported; Xyce ran 107, 17 wrong, 0 without an answer, 54 not supported; VACASK ran 103, 3 wrong, 0 without an answer, 58 not supported.*

![.dc: peak of memory against devices](docs/scaling/dc-memory.svg)

*.dc, memory, the same decks. ESPice ran 155, 9 wrong, 7 without an answer, 6 not supported; ngspice ran 136, 3 wrong, 9 without an answer, 25 not supported; Xyce ran 107, 17 wrong, 0 without an answer, 54 not supported; VACASK ran 103, 3 wrong, 0 without an answer, 58 not supported. The floor is the program itself, loaded: ESPice 14 MiB, ngspice 14 MiB, Xyce 59 MiB, VACASK 19 MiB.*

<details><summary>The decks of size: seconds, MiB</summary>

| Deck | Devices | ESPice | ngspice | Xyce | VACASK |
|---|---:|---:|---:|---:|---:|
| `dc_clock_tree_10` | 11 | 0.008, 16 | 0.013, 14 | 0.068, 61 | 0.018, 20 |
| `dc_clock_tree_100` | 104 | 0.014, 17 | 0.015, 15 | 0.078, 61 | 0.025, 20 |
| `dc_clock_tree_1000` | 1,034 | 0.066, 20 | 0.041, 18 | 0.164, 68 | 0.090, 27 |
| `dc_clock_tree_unlike_1000` | 1,034 | 0.092, 30 | 0.045, 19 | 0.161, 71 | 0.092, 27 |
| `dc_clock_tree_10000` | 10,334 | 0.626, 65 | 0.347, 57 | 1.35, 155 | 1.01, 98 |
| `dc_clock_tree_unlike_10000` | 10,334 | 0.737, 137 | 0.403, 69 | 1.77, 158 | 1.03, 98 |
| `dc_clock_tree_100000` | 103,334 | 4.97, 502 | 3.94, 438 | 15, 1035 | 12, 805 |

</details>

![.ac: seconds against devices](docs/scaling/ac-time.svg)

*.ac, seconds, 154 decks. ESPice ran 150, 16 wrong, 7 without an answer, 4 not supported; ngspice ran 125, 4 wrong, 5 without an answer, 29 not supported; Xyce ran 99, 7 wrong, 2 without an answer, 55 not supported; VACASK ran 96, 5 wrong, 0 without an answer, 58 not supported.*

![.ac: peak of memory against devices](docs/scaling/ac-memory.svg)

*.ac, memory, the same decks. ESPice ran 150, 16 wrong, 7 without an answer, 4 not supported; ngspice ran 125, 4 wrong, 5 without an answer, 29 not supported; Xyce ran 99, 7 wrong, 2 without an answer, 55 not supported; VACASK ran 96, 5 wrong, 0 without an answer, 58 not supported. The floor is the program itself, loaded: ESPice 14 MiB, ngspice 14 MiB, Xyce 59 MiB, VACASK 19 MiB.*

<details><summary>The decks of size: seconds, MiB</summary>

| Deck | Devices | ESPice | ngspice | Xyce | VACASK |
|---|---:|---:|---:|---:|---:|
| `ac_amplifier_10` | 12 | 0.008, 16 | 0.010, 14 | 0.064, 61 | 0.018, 20 |
| `ac_amplifier_100` | 108 | 0.009, 17 | 0.011, 14 | 0.068, 61 | 0.020, 20 |
| `ac_amplifier_1000` | 1,068 | 0.016, 19 | 0.018, 16 | 0.108, 66 | 0.032, 23 |
| `ac_amplifier_unlike_1000` | 1,068 | 0.023, 20 | 0.020, 17 | 0.116, 67 | 0.034, 24 |
| `ac_amplifier_10000` | 10,668 | 0.108, 45 | 0.099, 30 | 0.642, 250 | 0.180, 56 |
| `ac_amplifier_unlike_10000` | 10,668 | 0.145, 61 | 0.126, 36 | 0.786, 252 | 0.196, 56 |
| `ac_amplifier_100000` | 106,668 | 0.738, 286 | 1.44, 208 | no answer | 2.39, 378 |

</details>

![.tran: seconds against devices](docs/scaling/tran-time.svg)

*.tran, seconds, 249 decks. ESPice ran 231, 11 wrong, 17 without an answer, 18 not supported; ngspice ran 176, 12 wrong, 6 without an answer, 73 not supported; Xyce ran 120, 12 wrong, 9 without an answer, 129 not supported; VACASK ran 86, 9 wrong, 0 without an answer, 163 not supported.*

![.tran: peak of memory against devices](docs/scaling/tran-memory.svg)

*.tran, memory, the same decks. ESPice ran 231, 11 wrong, 17 without an answer, 18 not supported; ngspice ran 176, 12 wrong, 6 without an answer, 73 not supported; Xyce ran 120, 12 wrong, 9 without an answer, 129 not supported; VACASK ran 86, 9 wrong, 0 without an answer, 163 not supported. The floor is the program itself, loaded: ESPice 14 MiB, ngspice 14 MiB, Xyce 58 MiB, VACASK 19 MiB.*

<details><summary>The decks of size: seconds, MiB</summary>

| Deck | Devices | ESPice | ngspice | Xyce | VACASK |
|---|---:|---:|---:|---:|---:|
| `tran_clock_tree_10` | 11 | 0.015, 16 | 0.050, 14 | 0.076, 61 | 0.025, 20 |
| `tran_clock_tree_100` | 104 | 0.074, 17 | 0.077, 15 | 0.135, 62 | 0.081, 21 |
| `tran_clock_tree_1000` | 1,034 | 0.674, 20 | 0.346, 18 | 0.630, 68 | 0.708, 28 |
| `tran_clock_tree_unlike_1000` | 1,034 | 0.688, 30 | 0.351, 20 | 0.651, 71 | 0.713, 28 |
| `tran_clock_tree_10000` | 10,334 | 6.36, 67 | 3.29, 56 | 7.17, 154 | 11, 103 |
| `tran_clock_tree_unlike_10000` | 10,334 | 5.13, 137 | 3.81, 68 | 11, 158 | 11, 103 |
| `tran_clock_tree_100000` | 103,334 | 51, 511 | 43, 439 | 86, 1038 | 115, 850 |

</details>

![.tf: seconds against devices](docs/scaling/tf-time.svg)

*.tf, seconds, 23 decks. ESPice ran 22, 0 wrong, 0 without an answer, 1 not supported; ngspice ran 22, 1 wrong, 0 without an answer, 1 not supported; Xyce ran 0, 0 wrong, 0 without an answer, 23 not supported; VACASK ran 22, 1 wrong, 0 without an answer, 1 not supported.*

![.tf: peak of memory against devices](docs/scaling/tf-memory.svg)

*.tf, memory, the same decks. ESPice ran 22, 0 wrong, 0 without an answer, 1 not supported; ngspice ran 22, 1 wrong, 0 without an answer, 1 not supported; Xyce ran 0, 0 wrong, 0 without an answer, 23 not supported; VACASK ran 22, 1 wrong, 0 without an answer, 1 not supported. The floor is the program itself, loaded: ESPice 14 MiB, ngspice 14 MiB, VACASK 19 MiB.*

<details><summary>The decks of size: seconds, MiB</summary>

| Deck | Devices | ESPice | ngspice | Xyce | VACASK |
|---|---:|---:|---:|---:|---:|
| `tf_amplifier_10` | 12 | 0.007, 16 | 0.010, 14 | - | 0.019, 20 |
| `tf_amplifier_100` | 108 | 0.008, 16 | 0.011, 14 | - | 0.020, 20 |
| `tf_amplifier_1000` | 1,068 | 0.013, 18 | 0.016, 16 | - | 0.028, 23 |
| `tf_amplifier_unlike_1000` | 1,068 | 0.020, 19 | 0.018, 17 | - | 0.031, 23 |
| `tf_amplifier_10000` | 10,668 | 0.091, 35 | 0.079, 33 | - | 0.135, 52 |
| `tf_amplifier_unlike_10000` | 10,668 | 0.117, 56 | 0.100, 36 | - | 0.155, 52 |
| `tf_amplifier_100000` | 106,668 | 0.491, 205 | 0.863, 205 | - | 1.86, 335 |

</details>

![.sens: seconds against devices](docs/scaling/sens-time.svg)

*.sens, seconds, 15 decks. ESPice ran 15, 0 wrong, 2 without an answer, 0 not supported; ngspice ran 15, 2 wrong, 0 without an answer, 0 not supported; Xyce ran 0, 0 wrong, 0 without an answer, 15 not supported; VACASK ran 0, 0 wrong, 0 without an answer, 15 not supported.*

![.sens: peak of memory against devices](docs/scaling/sens-memory.svg)

*.sens, memory, the same decks. ESPice ran 15, 0 wrong, 2 without an answer, 0 not supported; ngspice ran 15, 2 wrong, 0 without an answer, 0 not supported; Xyce ran 0, 0 wrong, 0 without an answer, 15 not supported; VACASK ran 0, 0 wrong, 0 without an answer, 15 not supported. The floor is the program itself, loaded: ESPice 14 MiB, ngspice 14 MiB.*

<details><summary>The decks of size: seconds, MiB</summary>

| Deck | Devices | ESPice | ngspice | Xyce | VACASK |
|---|---:|---:|---:|---:|---:|
| `sens_divider_10` | 13 | 0.007, 14 | 0.009, 14 | - | - |
| `sens_divider_100` | 103 | 0.009, 14 | 0.017, 15 | - | - |
| `sens_divider_1000` | 1,003 | 0.095, 16 | 0.405, 19 | - | - |
| `sens_divider_10000` | 10,003 | 8.24, 33 | 36, 71 | - | - |

</details>

![.pz: seconds against devices](docs/scaling/pz-time.svg)

*.pz, seconds, 29 decks. ESPice ran 29, 0 wrong, 0 without an answer, 0 not supported; ngspice ran 29, 2 wrong, 18 without an answer, 0 not supported; Xyce ran 0, 0 wrong, 0 without an answer, 29 not supported; VACASK ran 0, 0 wrong, 0 without an answer, 29 not supported.*

![.pz: peak of memory against devices](docs/scaling/pz-memory.svg)

*.pz, memory, the same decks. ESPice ran 29, 0 wrong, 0 without an answer, 0 not supported; ngspice ran 29, 2 wrong, 18 without an answer, 0 not supported; Xyce ran 0, 0 wrong, 0 without an answer, 29 not supported; VACASK ran 0, 0 wrong, 0 without an answer, 29 not supported. The floor is the program itself, loaded: ESPice 14 MiB, ngspice 14 MiB.*

<details><summary>The decks of size: seconds, MiB</summary>

| Deck | Devices | ESPice | ngspice | Xyce | VACASK |
|---|---:|---:|---:|---:|---:|
| `pz_rc_line_10` | 11 | 0.007, 15 | 0.009, 14 | - | - |
| `pz_rc_line_100` | 101 | 0.007, 15 | 0.013, 14 | - | - |
| `pz_rc_line_1000` | 1,001 | 0.180, 23 | wrong (0.105, 15) | - | - |

</details>

![.noise: seconds against devices](docs/scaling/noise-time.svg)

*.noise, seconds, 75 decks. ESPice ran 70, 5 wrong, 2 without an answer, 5 not supported; ngspice ran 57, 2 wrong, 0 without an answer, 18 not supported; Xyce ran 44, 6 wrong, 1 without an answer, 31 not supported; VACASK ran 50, 13 wrong, 0 without an answer, 25 not supported.*

![.noise: peak of memory against devices](docs/scaling/noise-memory.svg)

*.noise, memory, the same decks. ESPice ran 70, 5 wrong, 2 without an answer, 5 not supported; ngspice ran 57, 2 wrong, 0 without an answer, 18 not supported; Xyce ran 44, 6 wrong, 1 without an answer, 31 not supported; VACASK ran 50, 13 wrong, 0 without an answer, 25 not supported. The floor is the program itself, loaded: ESPice 14 MiB, ngspice 14 MiB, Xyce 60 MiB, VACASK 19 MiB.*

<details><summary>The decks of size: seconds, MiB</summary>

| Deck | Devices | ESPice | ngspice | Xyce | VACASK |
|---|---:|---:|---:|---:|---:|
| `noise_amplifier_10` | 12 | 0.008, 16 | 0.010, 14 | 0.065, 60 | 0.018, 20 |
| `noise_amplifier_100` | 108 | 0.010, 17 | 0.012, 14 | 0.071, 61 | 0.020, 20 |
| `noise_amplifier_1000` | 1,068 | 0.026, 22 | 0.024, 16 | 0.128, 67 | 0.036, 24 |
| `noise_amplifier_unlike_1000` | 1,068 | 0.036, 28 | 0.026, 17 | 0.136, 67 | 0.039, 24 |
| `noise_amplifier_10000` | 10,668 | 0.197, 77 | 0.159, 31 | 0.967, 259 | 0.224, 58 |
| `noise_amplifier_unlike_10000` | 10,668 | 0.253, 127 | 0.182, 36 | 1.10, 262 | 0.240, 59 |
| `noise_amplifier_100000` | 106,668 | 1.62, 608 | 4.07, 184 | no answer | 3.64, 398 |

</details>

![.disto: seconds against devices](docs/scaling/disto-time.svg)

*.disto, seconds, 17 decks. ESPice ran 16, 0 wrong, 0 without an answer, 1 not supported; ngspice ran 10, 0 wrong, 0 without an answer, 7 not supported; Xyce ran 0, 0 wrong, 0 without an answer, 17 not supported; VACASK ran 0, 0 wrong, 0 without an answer, 17 not supported.*

![.disto: peak of memory against devices](docs/scaling/disto-memory.svg)

*.disto, memory, the same decks. ESPice ran 16, 0 wrong, 0 without an answer, 1 not supported; ngspice ran 10, 0 wrong, 0 without an answer, 7 not supported; Xyce ran 0, 0 wrong, 0 without an answer, 17 not supported; VACASK ran 0, 0 wrong, 0 without an answer, 17 not supported. The floor is the program itself, loaded: ESPice 14 MiB, ngspice 14 MiB.*

![.sp: seconds against devices](docs/scaling/sp-time.svg)

*.sp, seconds, 41 decks. ESPice ran 41, 0 wrong, 5 without an answer, 0 not supported; ngspice ran 32, 0 wrong, 14 without an answer, 9 not supported; Xyce ran 30, 1 wrong, 2 without an answer, 11 not supported; VACASK ran 0, 0 wrong, 0 without an answer, 41 not supported.*

![.sp: peak of memory against devices](docs/scaling/sp-memory.svg)

*.sp, memory, the same decks. ESPice ran 41, 0 wrong, 5 without an answer, 0 not supported; ngspice ran 32, 0 wrong, 14 without an answer, 9 not supported; Xyce ran 30, 1 wrong, 2 without an answer, 11 not supported; VACASK ran 0, 0 wrong, 0 without an answer, 41 not supported. The floor is the program itself, loaded: ESPice 14 MiB, ngspice 14 MiB, Xyce 60 MiB.*

<details><summary>The decks of size: seconds, MiB</summary>

| Deck | Devices | ESPice | ngspice | Xyce | VACASK |
|---|---:|---:|---:|---:|---:|
| `sp_amplifier_10` | 14 | 0.007, 16 | 0.010, 14 | 0.068, 61 | - |
| `sp_amplifier_100` | 110 | 0.009, 17 | 0.011, 15 | 0.071, 62 | - |
| `sp_amplifier_1000` | 1,070 | 0.016, 19 | 0.018, 16 | 0.113, 67 | - |
| `sp_amplifier_unlike_1000` | 1,070 | 0.023, 21 | 0.021, 17 | 0.125, 67 | - |
| `sp_amplifier_10000` | 10,670 | 0.108, 45 | 0.105, 31 | 0.710, 250 | - |
| `sp_amplifier_unlike_10000` | 10,670 | 0.145, 61 | 0.127, 37 | 0.812, 252 | - |
| `sp_amplifier_100000` | 106,670 | 0.749, 288 | 1.78, 210 | no answer | - |

</details>

![.four: seconds against devices](docs/scaling/four-time.svg)

*.four, seconds, 22 decks. ESPice ran 22, 0 wrong, 0 without an answer, 0 not supported; ngspice ran 22, 1 wrong, 1 without an answer, 0 not supported; Xyce ran 19, 0 wrong, 1 without an answer, 3 not supported; VACASK ran 0, 0 wrong, 0 without an answer, 22 not supported.*

![.four: peak of memory against devices](docs/scaling/four-memory.svg)

*.four, memory, the same decks. ESPice ran 22, 0 wrong, 0 without an answer, 0 not supported; ngspice ran 22, 1 wrong, 1 without an answer, 0 not supported; Xyce ran 19, 0 wrong, 1 without an answer, 3 not supported; VACASK ran 0, 0 wrong, 0 without an answer, 22 not supported. The floor is the program itself, loaded: ESPice 14 MiB, ngspice 14 MiB, Xyce 60 MiB.*

<details><summary>The decks of size: seconds, MiB</summary>

| Deck | Devices | ESPice | ngspice | Xyce | VACASK |
|---|---:|---:|---:|---:|---:|
| `four_amplifier_10` | 12 | 0.017, 16 | 0.140, 14 | 0.110, 61 | - |
| `four_amplifier_100` | 108 | 0.092, 17 | 0.179, 14 | 0.189, 61 | - |
| `four_amplifier_1000` | 1,068 | 0.848, 19 | 0.554, 16 | 0.971, 66 | - |
| `four_amplifier_unlike_1000` | 1,068 | 0.781, 23 | 0.555, 16 | 1.00, 64 | - |
| `four_amplifier_10000` | 10,668 | 24, 48 | 4.14, 33 | 9.43, 114 | - |
| `four_amplifier_unlike_10000` | 10,668 | 4.80, 80 | 4.17, 39 | 10, 116 | - |
| `four_amplifier_100000` | 106,668 | 50, 307 | no answer | no answer | - |

</details>

![.hb and .pss: seconds against devices](docs/scaling/periodic-time.svg)

*.hb and .pss, seconds, 69 decks. ESPice ran 62, 3 wrong, 4 without an answer, 7 not supported; ngspice ran 0, 0 wrong, 0 without an answer, 69 not supported; Xyce ran 16, 3 wrong, 0 without an answer, 53 not supported; VACASK ran 16, 2 wrong, 0 without an answer, 53 not supported.*

![.hb and .pss: peak of memory against devices](docs/scaling/periodic-memory.svg)

*.hb and .pss, memory, the same decks. ESPice ran 62, 3 wrong, 4 without an answer, 7 not supported; ngspice ran 0, 0 wrong, 0 without an answer, 69 not supported; Xyce ran 16, 3 wrong, 0 without an answer, 53 not supported; VACASK ran 16, 2 wrong, 0 without an answer, 53 not supported. The floor is the program itself, loaded: ESPice 14 MiB, Xyce 62 MiB, VACASK 20 MiB.*

<details><summary>The decks of size: seconds, MiB</summary>

| Deck | Devices | ESPice | ngspice | Xyce | VACASK |
|---|---:|---:|---:|---:|---:|
| `hb_amplifier_10` | 12 | 0.008, 16 | - | 0.079, 64 | 0.019, 21 |
| `hb_amplifier_100` | 108 | 0.014, 17 | - | 0.112, 69 | 0.042, 23 |
| `hb_amplifier_1000` | 1,068 | 0.063, 25 | - | 0.533, 115 | 0.285, 48 |
| `hb_amplifier_unlike_1000` | 1,068 | 0.068, 27 | - | 0.520, 115 | 0.292, 48 |
| `hb_amplifier_10000` | 10,668 | 0.458, 107 | - | 4.48, 596 | 4.21, 314 |
| `hb_amplifier_unlike_10000` | 10,668 | 0.483, 124 | - | 4.34, 596 | 6.58, 371 |
| `hb_amplifier_100000` | 106,668 | 4.21, 912 | - | wrong (57, 5435) | 52, 3156 |

</details>

No chart, for fewer than two of these programs have a right answer there: .stb, .fft, .pac, .pnoise, .mc.
<!-- scaling:end -->

## License

The tests imported from VerA and ESPice are Apache-2.0. Each submodule keeps its own
license; nothing of theirs is copied into this tree.
