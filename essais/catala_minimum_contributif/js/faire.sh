#!/bin/bash
# Compile la règle Catala en un fichier JavaScript : OCaml produit par clerk, bytecode, js_of_ocaml.
set -e
export PATH=/root/.opam/catala/bin:$PATH OPAMROOTISOK=1 OPAM_SWITCH_PREFIX=/root/.opam/catala
export CAML_LD_LIBRARY_PATH=/root/.opam/catala/lib/stublibs:/root/.opam/catala/lib/zarith
ICI=$(cd "$(dirname "$0")/.." && pwd); S=$ICI/_build; O=$ICI/js/obj; L=/root/.opam/catala/lib
rm -rf $O && mkdir -p $O && cd $O
# L'ordre des modules de la bibliothèque de Catala, par ocamldep.
cp $S/libcatala/ocaml/*.ml $S/src/ocaml/*.ml . ; cp $S/libcatala/ocaml/*.mli $S/src/ocaml/*.mli . 2>/dev/null || true
rm -f catala_runtime.ml* dates_calc.ml*
cp ../pont_js.ml .
P="-package catala.runtime_ocaml,catala.dates_calc,zarith,zarith_stubs_js,js_of_ocaml-compiler.runtime"
ORDRE=$(ocamlfind ocamldep $P -sort *.ml *.mli)
ocamlfind ocamlc $P -linkpkg -w -a $ORDRE -o regle.byte
js_of_ocaml --opt=3 $L/zarith_stubs_js/biginteger.js $L/zarith_stubs_js/runtime.js regle.byte -o ../regle.js
ls -la ../regle.js; gzip -9 -c ../regle.js | wc -c
