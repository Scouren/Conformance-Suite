#!/usr/bin/env bash
# Write RESULTS/TOOL.missing, one line that says why a tool has no results this
# week, from its .fetch.log and, once it was fetched, its .version.
#   tools/missing.sh RESULTS/TOOL
if [ -f "$1.version" ] && ! grep -q '^FAIL' "$1.fetch.log"; then
  echo "was not run to the end this week ($(cat "$1.version")): $(tail -1 "$1.fetch.log")"
elif [ -f "$1.version" ]; then
  echo "did not start this week ($(cat "$1.version")): $(grep '^FAIL' "$1.fetch.log" | tail -1)"
else
  echo "could not be fetched or built this week: $(grep -i -m1 'error' "$1.fetch.log" || tail -1 "$1.fetch.log")"
fi | cut -c1-300 | tee "$1.missing"
