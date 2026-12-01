#!/bin/bash
# Installation de Catala 1.3.2 et de son module de preuve (Z3), hors du dépôt.
# Reprend la recette de l'essai du 21 novembre 2026
# (/mnt/project-files/essais/2026-11-21-essai-catala/LISEZ-MOI.md).
set -u
export OPAMROOT=/home/user/catala-jo/outils/opam
export OPAMYES=1
export OPAMCOLOR=never
export OPAMJOBS=4
etape() { echo; echo "=== $(date -u +%H:%M:%S) $* ==="; }

etape "opam init"
opam init --bare --disable-sandboxing --no-setup -y 2>&1 | tail -n 5 || exit 11

etape "switch ocaml 5.2.1"
opam switch create catala ocaml-base-compiler.5.2.1 2>&1 | tail -n 5 || exit 12
eval "$(opam env --switch=catala --set-switch)"

etape "catala 1.3.2"
opam install catala.1.3.2 2>&1 | tail -n 15
which catala clerk || exit 13
catala --version

etape "z3"
opam install z3 2>&1 | tail -n 15
ocamlfind list 2>/dev/null | grep -i '^z3' || exit 14

etape "sources de catala"
cd /home/user/catala-jo/outils
opam source catala.1.3.2 --dir=catala-src 2>&1 | tail -n 3 || exit 15

etape "module de preuve"
cd catala-src && dune build compiler/plugins/proof.cmxs 2>&1 | tail -n 20
ls -la _build/default/compiler/plugins/proof.cmxs || exit 16

etape "fini"
