# Sourced by ci.sh and scaling.sh, from the repository root: fetch TOOL at its
# latest version. Sets `version` and `in_shell`, the command before `-c` that
# has the tool and Python on its PATH, and exports what the tool's config reads.
#   . tools/fetch.sh vera|openvaf|iverilog|verilator|ngspice|espice|xyce|vacask|circuit-spice
#
# "Latest" means: VerA, ESPice, VACASK and circuit-spice at their default
# branch's HEAD, OpenVAF-Reloaded and SPRack at their newest GitHub release,
# ngspice at its newest release on SourceForge, the rest at nixpkgs-unstable.
tool=${1:?which tool}
unstable=github:NixOS/nixpkgs/nixpkgs-unstable
in_shell=(nix shell "$unstable#python3")

newest() { # the tag of the newest GitHub release of a repository
  curl -sSfL ${GITHUB_TOKEN:+-H "Authorization: Bearer $GITHUB_TOKEN"} "https://api.github.com/repos/$1/releases/latest" | sed -n 's/^ *"tag_name": *"\(.*\)".*/\1/p'
}

openvaf() { # the flake's openvaf-r, with its source swapped for the newest release
  tag=$(newest OpenVAF/OpenVAF-Reloaded)
  openvaf="((builtins.getFlake \"path:$PWD\").packages.x86_64-linux.openvaf-r.overrideAttrs (_: { version = \"$tag\"; src = builtins.fetchurl \"https://github.com/OpenVAF/OpenVAF-Reloaded/releases/download/$tag/openvaf-r-$tag-linux-x86_64.tar.gz\"; }))"
}

sprack() { # writes the netlists of Xyce and VACASK: a wheel, unpacked
  local tag
  tag=$(newest Scouren/SPRack)
  [ -d "result-sprack/$tag" ] || { curl -sSfL -o result-sprack.whl "https://github.com/Scouren/SPRack/releases/download/$tag/sprack-${tag#v}-cp310-abi3-manylinux_2_28_x86_64.whl" &&
    nix shell "$unstable#python3" -c python3 -m zipfile -e result-sprack.whl "result-sprack/$tag"; }
  export PYTHONPATH=$PWD/result-sprack/$tag
  version="$version, netlists by SPRack ${tag#v}"
}

case $tool in
vera)
  nix build github:OpenFAT/VerA -o result-vera
  export VERA=$PWD/result-vera/bin/vera
  # vera drives Zig at run time: run inside VerA's own dev shell.
  in_shell=(nix develop github:OpenFAT/VerA)
  version=$("$VERA" --version)
  ;;
espice)
  nix build github:OpenFAT/EGSpice -o result-espice
  export ESPICE=$PWD/result-espice/bin/espice
  version="espice $("$ESPICE" --version 2>&1 | head -1)"
  ;;
openvaf)
  openvaf
  nix build --impure -o result-openvaf --expr "$openvaf"
  in_shell=(nix shell "$unstable#python3" "$unstable#ngspice" "$PWD/result-openvaf")
  version="openvaf-r $tag"
  ;;
vacask)
  # As openvaf-r: the flake's, with its source at the newest commit, which
  # reads the OSDI version of the newest openvaf-r alone.
  openvaf
  url=https://codeberg.org/arpadbuermen/VACASK
  rev=$(git ls-remote "$url" HEAD | cut -f1)
  nix build --impure -o result-vacask --expr "((builtins.getFlake \"path:$PWD\").packages.x86_64-linux.vacask.override { openvaf-r = $openvaf; }).overrideAttrs (_: { version = \"${rev:0:7}\"; src = builtins.fetchGit { url = \"$url\"; rev = \"$rev\"; }; })"
  in_shell=(nix shell "$unstable#python3" "$PWD/result-vacask")
  version="VACASK ${rev:0:7}, models by openvaf-r $tag"
  sprack
  ;;
ngspice)
  # nixpkgs' recipe with the newest release's source, which nixpkgs may be two
  # releases behind. Its one patch is for what 47 has mended.
  file=$(curl -sSfL https://sourceforge.net/projects/ngspice/best_release.json | python3 -c 'import json, sys; print(json.load(sys.stdin)["platform_releases"]["linux"]["filename"])')
  release=$(basename "$file" .tar.gz)
  nix build --impure -o result-ngspice --expr "(builtins.getFlake \"$unstable\").legacyPackages.x86_64-linux.ngspice.overrideAttrs (_: { version = \"${release#ngspice-}\"; src = builtins.fetchurl \"https://downloads.sourceforge.net/project/ngspice$file\"; patches = [ ]; })"
  in_shell=(nix shell "$unstable#python3" "$PWD/result-ngspice")
  version=$("${in_shell[@]}" -c ngspice --version | sed -n 's/^\** *\(ngspice-[^ ]*\).*/\1/p' | head -1)
  ;;
circuit-spice)
  # Its own workflow's build: a Zig from pip, the CPU pinned to x86-64-v3, the
  # models by name. These are the ones the decks of tests/netlist/ name.
  models=b3soidd,b3soifd,bsim1,bsim2,bsim3,bsim4va,bsource,bsource_i,bsource_q,cccs,ccvs,diode,gummel_poon,hfet1,hfet2,hicumL2_va,hisim2_va,ideal_switch,jfet,jfet2,mes,mesa,mos1,mos2,mos3,mos6,mos9,psp103,resistor,vbic13_4t,vccs,vcvs,vdmos
  url=https://github.com/OmarSiwy/SPICE_Research
  rev=$(git ls-remote "$url" refs/heads/main | cut -f1)
  if [ "$(cat result-circuit-spice/commit 2>/dev/null)" != "$rev" ]; then
    git init -q result-circuit-spice-source # the workflow may have put the caches of the last build there
    git -C result-circuit-spice-source fetch -q --depth 1 "$url" "$rev"
    git -C result-circuit-spice-source checkout -q FETCH_HEAD
    [ -d result-circuit-spice-zig ] || python3 -m pip install --quiet --target result-circuit-spice-zig ziglang==0.17.1
    (cd result-circuit-spice-source && PYTHONPATH=../result-circuit-spice-zig python3 -m ziglang build programs -Dcpu=x86_64_v3 "-Dmodels=$models" --prefix ../result-circuit-spice)
    echo "$rev" > result-circuit-spice/commit
  fi
  chmod +x result-circuit-spice/bin/circuit-spice # a build handed over as an artifact has lost this
  export CIRCUIT_SPICE=$PWD/result-circuit-spice/bin/circuit-spice
  version="circuit-spice ${rev:0:8}, built for x86-64-v3"
  ;;
iverilog | verilator | xyce)
  in_shell=(nix shell "$unstable#python3" "$unstable#$tool")
  case $tool in
  iverilog) version=$("${in_shell[@]}" -c iverilog -V 2>/dev/null | head -1) ;;
  verilator) version=$("${in_shell[@]}" -c verilator --version) ;;
  xyce) version=$("${in_shell[@]}" -c Xyce -v | head -1) && sprack ;;
  esac
  ;;
*)
  echo "unknown tool $tool" >&2
  false
  ;;
esac
