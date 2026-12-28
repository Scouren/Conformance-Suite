#!/usr/bin/env bash
# Fetch the latest TOOL (tools/fetch.sh says what that is), run it over every
# test and manifest, and leave results/TOOL.tsv and results/TOOL.version.
# Needs Nix with flakes; run from the repository root with submodules checked out.
#   tools/ci.sh vera|openvaf|iverilog|verilator|ngspice|espice|xyce|vacask
set -euo pipefail
tool=${1:?usage: tools/ci.sh TOOL}
mkdir -p results
nix build .#conform -o result-conform
export PATH=$PWD/result-conform/bin:$PATH
. tools/fetch.sh "$tool"

echo "$version" > "results/$tool.version"
# conform exits 1 on any FAIL: that is the measurement, not an error here. The
# decks of 100,000 devices are left to scaling.sh: several at once would fail by
# the limits of the machine, not by their answers.
"${in_shell[@]}" -c conform -t "tools/$tool.conf" -j "$(nproc)" -T 120 -X 'netlist/sized/*_100000.sp' -o "results/$tool.tsv" tests external/*.manifest > "results/$tool.log" || true
tail -3 "results/$tool.log"
