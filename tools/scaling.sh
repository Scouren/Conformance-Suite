#!/usr/bin/env bash
# Measure what tools/scaling.py draws: every netlist of the suite in ESPice,
# ngspice, Xyce, VACASK and circuit-spice, on this machine, one program after
# another and one run at a time. Leaves results/scaling/. Needs Nix with flakes;
# run from the repository root, with nothing else running.
#   tools/scaling.sh && python3 tools/scaling.py results/scaling
#
# ROUNDS (1) of all, PROGRAMS (all five), LIMIT (120) seconds a deck. A program
# that cannot be fetched or built stops no other; <program>.missing says why.
set -uo pipefail
out=results/scaling
rm -rf "$out"
mkdir -p "$out"
nix build .#conform -o result-conform || exit 1
export PATH=$PWD/result-conform/bin:$PATH
echo "$(sed -n 's/^model name[^:]*: *//p' /proc/cpuinfo | head -1), $(nproc) processors, $(awk '/^MemTotal/ {printf "%.0f", $2 / 1048576}' /proc/meminfo) GB" > "$out/machine"

measure() { # RESULTS PATH...: one program over decks, by the config and the shell its caller has set
  local tsv=$1
  shift
  "${in_shell[@]}" -c conform -t "$conf" -j 1 -T "${LIMIT:-120}" -M 12000 -o "$out/$tsv.tsv" "$@" > "$out/$tsv.log" || true
  echo "$tsv: $(grep ' tests: ' "$out/$tsv.log")"
}

for round in $(seq "${ROUNDS:-1}"); do
  for program in ${PROGRAMS:-espice ngspice xyce vacask circuit-spice}; do
    [ ! -f "$out/$program.missing" ] || continue
    (
      set -e
      . tools/fetch.sh "$program"
      echo "$version" > "$out/$program.version"
      conf=tools/$program-axis.conf
      [ -f "$conf" ] || conf=tools/$program.conf
      measure "$program.$round" tests/netlist
      # ngspice's other solver, where size makes the choice matter; the faster right answer counts.
      if [ "$program" = ngspice ]; then KLU=1 measure "$program.$round-klu" tests/netlist/sized tests/netlist/stress; fi
    ) 2>&1 | tee "$out/$program.fetch.log"
    if [ "${PIPESTATUS[0]}" != 0 ]; then # a set -e before `||` would hold for nothing
      grep -i -m1 'error' "$out/$program.fetch.log" > "$out/$program.missing" || tail -1 "$out/$program.fetch.log" > "$out/$program.missing"
      echo "$program: not measured: $(cat "$out/$program.missing")"
    fi
  done
done
