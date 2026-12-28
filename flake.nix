{
  description = "Verilog-AMS conformance suite: tests, the conform harness, and the reference simulators it compares against";

  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/nixpkgs-unstable";
    flake-utils.url = "github:numtide/flake-utils";
  };

  outputs =
    {
      self,
      nixpkgs,
      flake-utils,
    }:
    let
      lib = nixpkgs.lib;

      conform =
        { stdenv }:
        stdenv.mkDerivation {
          pname = "conform";
          version = "0.1.0";
          src = ./harness;
          buildPhase = "$CC -std=c99 -O2 -Wall -Wextra -o conform conform.c -lm";
          installPhase = "install -Dm755 conform $out/bin/conform";
          meta.mainProgram = "conform";
        };

      # OpenVAF-Reloaded: a Verilog-A compiler to OSDI, not in nixpkgs. The
      # release is an x86_64-linux binary.
      openvaf-r =
        {
          stdenv,
          fetchurl,
          autoPatchelfHook,
          llvmPackages_18,
        }:
        stdenv.mkDerivation rec {
          pname = "openvaf-reloaded";
          version = "24.0.2mob";
          src = fetchurl {
            url = "https://github.com/OpenVAF/OpenVAF-Reloaded/releases/download/v${version}/openvaf-r-v${version}-linux-x86_64.tar.gz";
            hash = "sha256-sSt7FybRA+GMJYjDofkfhHXPA9+KO94U2Rl5fSIeMRA=";
          };
          nativeBuildInputs = [ autoPatchelfHook ];
          buildInputs = [
            llvmPackages_18.libllvm
            stdenv.cc.cc.lib
          ];
          # From 24.0.3mob on the release registers two experimental targets that
          # nixpkgs' LLVM is built without, and stops at its start. It compiles
          # for neither, so functions that do nothing stand in for them.
          installPhase = ''
            install -Dm755 bin/openvaf-r $out/bin/openvaf-r
            ln -s openvaf-r $out/bin/openvaf
            mkdir -p $out/lib
            for t in M68k Xtensa; do for f in TargetInfo Target TargetMC AsmPrinter AsmParser; do
              echo "void LLVMInitialize$t$f(void) {}"
            done; done | $CC -shared -fPIC -x c - -o $out/lib/libllvm-experimental.so
            patchelf --add-needed libllvm-experimental.so $out/bin/openvaf-r
          '';
          meta = {
            homepage = "https://github.com/OpenVAF/OpenVAF-Reloaded";
            platforms = [ "x86_64-linux" ];
            mainProgram = "openvaf-r";
          };
        };

      # VACASK: a Verilog-A circuit simulator, not in nixpkgs, built from
      # source with its OSDI device models compiled by OpenVAF-Reloaded, for the
      # CPU it is built on. tools/fetch.sh swaps the source for the newest.
      vacask =
        {
          stdenv,
          lib,
          fetchgit,
          cmake,
          ninja,
          pkg-config,
          python3,
          bison,
          flex,
          suitesparse,
          openblas,
          boost,
          tomlplusplus,
          fftw,
          openvaf-r,
        }:
        stdenv.mkDerivation {
          pname = "vacask";
          version = "b2c1551";
          src = fetchgit {
            url = "https://codeberg.org/arpadbuermen/VACASK";
            rev = "b2c15511a1a7c6246cca6bcfd8d38bfb3c750d7a";
            hash = "sha256-Y1ApTXMwgv4z664q7YaM1xIDIiRH5DiLwp6FKR6UPlI=";
          };
          nativeBuildInputs = [
            cmake
            ninja
            pkg-config
            python3
            bison
            flex
          ];
          buildInputs = [
            suitesparse
            boost
            tomlplusplus
            fftw
            # include/blaslapack.h declares BLAS with 32-bit ints.
            (openblas.override { blas64 = false; })
          ];
          # nixpkgs ships boost shared only, and suitesparse's klu.h directly
          # in include/; the source has no .git for the version banner.
          postPatch = ''
            sed -i -e 's/set(Boost_USE_STATIC_LIBS ON)//' -e 's/set(Boost_NO_SYSTEM_PATHS TRUE)//' \
              -e "s/set(PROGRAM_VERSION \"unknown\")/set(PROGRAM_VERSION \"$version\")/" CMakeLists.txt
            sed -i 's|<suitesparse/klu.h>|<klu.h>|' include/*.h
          '';
          # Upstream's install() stages the OSDI models in lib/vacask/mod, the
          # only place `load "spice/resistor.osdi"` resolves from.
          cmakeFlags = [
            "-DCMAKE_BUILD_TYPE=Release"
            "-DOPENVAF_DIR=${openvaf-r}/bin"
            "-DTOMLPP_DIR=${tomlplusplus}"
            "-DSuiteSparse_DIR=${suitesparse}"
          ];
          meta = {
            description = "VACASK, the Verilog-A Circuit Analysis Kernel";
            homepage = "https://codeberg.org/arpadbuermen/VACASK";
            license = lib.licenses.agpl3Plus;
            platforms = [ "x86_64-linux" ];
            mainProgram = "vacask";
          };
        };

      packagesFor =
        pkgs:
        let
          openvaf-r' = pkgs.callPackage openvaf-r { };
        in
        {
          conform = pkgs.callPackage conform { };
          openvaf-r = openvaf-r';
          vacask = pkgs.callPackage vacask { openvaf-r = openvaf-r'; };
        };
    in
    {
      overlays.default = final: _: packagesFor final;
    }
    // flake-utils.lib.eachDefaultSystem (
      system:
      let
        pkgs = nixpkgs.legacyPackages.${system};
        built = packagesFor pkgs;
        available = lib.filter (p: lib.meta.availableOn pkgs.stdenv.hostPlatform p);
      in
      {
        packages = lib.filterAttrs (_: p: lib.meta.availableOn pkgs.stdenv.hostPlatform p) built // {
          default = built.conform;
        };

        devShells.default = pkgs.mkShell {
          packages = available [
            built.conform
            built.openvaf-r
            built.vacask
            pkgs.ngspice
            pkgs.iverilog
            pkgs.verilator
            pkgs.python3
          ];
        };

        checks.selftest = pkgs.runCommandCC "conform-selftest" { nativeBuildInputs = [ built.conform ]; } ''
          sh ${./harness/selftest.sh} conform
          touch $out
        '';

        formatter = pkgs.nixfmt;
      }
    );
}
