# Decks of size

Every deck here is one of a family that a single number scales, from about 10 devices up. `sized.py` writes them all; nested
subcircuits keep each file small. `tools/scaling.py` draws what they cost.

**The rule by which the families were chosen, written down before any program ran one (28 December 2026):**

1. One family for each analysis that at least two of ESPice, ngspice, Xyce and VACASK have: the circuit a textbook uses to introduce that
   analysis, in the form that grows by repetition.
2. Its devices are transistors where the analysis is about them, with a model card written here: BSIM4, or MOS1 where the programs' BSIM4
   answers differ by more than the tolerance.
3. The sizes are the family's nearest to 10, 100, 1,000, 10,000 and 100,000 devices, up to the largest that some program answers in about a minute.
4. A deck stays whatever a program makes of it. It goes only where its answer has no oracle, which is said below.

| Family | Analysis | The circuit |
|---|---|---|
| `power_grid` | `.op` | the voltage drop on a mesh of wires fed at one corner, a transistor drawing current at every node |
| `clock_tree` | `.dc`, `.tran` | CMOS inverters, each driving ten through a wire: the transfer curve, and a clock pulse on its way to every leaf |
| `amplifier` | `.ac`, `.noise`, `.sp`, `.tf`, `.hb`, `.four` | common-source stages side by side, their input split and their output combined by trees of ten |
| `rc_line` | `.pz` | a wire as a ladder of equal sections, whose poles have a formula |
| `divider` | `.sens` | a chain of equal resistors with a tap |

**Unlike twins.** Each family with transistors has a second line, `<name>_unlike_<size>`: the same circuit written out flat, the width of every transistor
and the value of every capacitor off by up to 2%, from one stream of random numbers with one seed. The cells of the first line are equal, and a program that
computes equal ones together gains there what it will not gain on an extracted netlist. The rule was added on 28 December 2026, after the first measured run and
because of it: circuit-spice, by the authors of this suite, ran the equal circuits of 10,000 devices many times faster than their unlike twins, where the other
programs took about as long for both. The twins stand at 1,000 and 10,000 devices.

The device counts are those the families' own steps give: 12, 108, 1,068, 10,668 and 106,668 for the amplifier. The name of a deck
holds the round number. The leaves of a tree are equal, as the cells of a library are; no wire, node or branch is.

**Where a family ends below 100,000.** `.pz` at 1,000: the deck asks for every pole, and at 10,000 no program tried gives them all (ESPice the
20 slowest, ngspice none in 200 s). A few of the poles asked for count as a wrong answer. `.sens` at 10,000: no program tried ends at 100,000 within a minute.

**The stored answers.** `sized.py answers` writes them, and each `.expected.json` says from what:

- `.pz` and `.sens` from a formula.
- The rest from ngspice 47, run far past the deck's tolerances (`reltol=1e-6`; in time `1e-5` and steps of 1 ps), and stored only where
  Xyce 7.10, run as tightly, agrees to a tenth of the deck's tolerance. For `.tf`, which Xyce has not, VACASK confirms.
- `.hb` from VACASK with 15 harmonics, confirmed by ngspice's `.tran` and `.four` of the same circuit, another method.

The tolerances were set before any answer was judged: 0.1% where nothing moves in time, 2% of the supply for a wave, at instants when it
stands still. So a wrong operating point, a lost device or a delay of a tenth of a nanosecond fails, and a default run's error of a step does not.
