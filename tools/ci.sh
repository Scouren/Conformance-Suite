#!/usr/bin/env bash
# Fetch the latest TOOL (tools/fetch.sh says what that is), run it over every
# test and manifest, and leave results/TOOL.tsv and results/TOOL.version, or
# results/TOOL.missing where it could not be fetched or does not start. Needs
# Nix with flakes; run from the repository root with submodules checked out.
#   tools/ci.sh vera|openvaf|iverilog|verilator|ngspice|espice|xyce|vacask|circuit-spice
set -uo pipefail
tool=${1:?usage: tools/ci.sh TOOL}
mkdir -p results
rm -f "results/$tool".*
nix build .#conform -o result-conform || exit 1
export PATH=$PWD/result-conform/bin:$PATH
(
  set -e
  . tools/fetch.sh "$tool"
  echo "$version" > "results/$tool.version"
  starts "tools/$tool.conf"
  # conform exits 1 on any FAIL: that is the measurement, not an error here, and
  # 2 where the harness itself stops, which is one. The
  # decks of 100,000 devices are left to scaling.sh: several at once would fail by
  # the limits of the machine, not by their answers.
  "${in_shell[@]}" -c conform -t "tools/$tool.conf" -j "$(nproc)" -T 120 -X 'netlist/sized/*_100000.sp' -o "results/$tool.tsv" tests external/*.manifest > "results/$tool.log" || [ $? = 1 ]
  [ -s "results/$tool.tsv" ]
  tail -3 "results/$tool.log"
) 2>&1 | tee "results/$tool.fetch.log"
[ "${PIPESTATUS[0]}" = 0 ] || { tools/missing.sh "results/$tool"; exit 1; }
