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
git clone --recurse-submodules --shallow-submodules https://github.com/OpenFAT/VAMS-Conformance-Suite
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
(issue #1); the gold files it adds live in `external/gold/`. A name there that
no manifest has stops `manifests.py`.

| Manifest | Upstream | Selected | Rule |
|---|---|---:|---|
| `ivtest` | Icarus Verilog `ivtest` | 1854 | `regress-vlg.list` ("any simulator that supports standard Verilog") and the vvp JSON tests, without Icarus-only options or non-1364 system tasks |
| `sv-tests` | chipsalliance/sv-tests | 131 | tests whose text is IEEE 1364-2005 |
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
| Verilog (IEEE 1364-2005) | VerA | vera 0.23.0 | 3585 | 0 | 0 | 100.0% | 49.0 s (2248) |
| Verilog (IEEE 1364-2005) | Icarus Verilog | unpacking 'github:NixOS/nixpkgs/dc6ea0273c338051f4e9a3cbfc6f6525e1a04aa0' into the tarball cache... | 2990 | 553 | 42 | 83.4% | 71.4 s (2248) |
| Verilog (IEEE 1364-2005) | Verilator | Verilator 5.054 2026-11-01 rev v5.054 | 2434 | 1109 | 42 | 67.9% | 15053.1 s (2248) |
| Verilog-A | VerA | vera 0.23.0 | 2402 | 1 | 0 | 100.0% | - |
| Verilog-A | OpenVAF-Reloaded | openvaf-r v24.0.3mob | 0 | 2403 | 0 | 0.0% | - |
| Verilog-AMS | VerA | vera 0.23.0 | 753 | 0 | 0 | 100.0% | - |
| Verilog-AMS | OpenVAF-Reloaded | openvaf-r v24.0.3mob | 0 | 91 | 662 | 0.0% | - |
| SPICE | ESPice | espice espice 0.20.0 (VerA 0.23.0 0bc0092b345e7b87977e7240660ce6767ea78367; backends: cpu) | 973 | 247 | 2 | 79.6% | 479.9 s (583) |
| SPICE | ngspice | ** ngspice-45 : Circuit level simulation program | 717 | 503 | 2 | 58.7% | 254.5 s (583) |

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
faster for being nearer to it. Times on a shared runner move by some 20%. The
small decks that cost ESPice ten seconds and more hold Verilog-A, which it
compiles at each run; the others do not take them.
To measure again, with Nix and nothing else running:

```sh
tools/scaling.sh && python3 tools/scaling.py results/scaling
```

<!-- scaling:start -->
Not measured yet: the next run of `.github/workflows/conformance.yml` writes this.
<!-- scaling:end -->

## License

The tests imported from VerA and ESPice are Apache-2.0. Each submodule keeps its own
license; nothing of theirs is copied into this tree.
