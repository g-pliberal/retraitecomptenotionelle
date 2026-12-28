#!/bin/bash
# Joue les essais, puis compile les règles en moteur/js/droit/minimum-compile.js : OCaml produit
# par clerk, bytecode, js_of_ocaml. À relancer après tout changement de src/ ou de pont_js.ml ;
# tests/test_catala.py refuse un fichier compilé plus vieux que ses sources.
set -e
RACINE_OPAM=${OPAMROOT:-$HOME/.opam}
eval "$(OPAMROOTISOK=1 opam env --switch=catala --set-switch 2>/dev/null)"
L=$RACINE_OPAM/catala/lib
export PATH=$RACINE_OPAM/catala/bin:$PATH CAML_LD_LIBRARY_PATH=$L/stublibs:$L/zarith
ICI=$(cd "$(dirname "$0")/.." && pwd); S=$ICI/_build; O=$ICI/js/obj
SORTIE=$ICI/../../moteur/js/droit/minimum-compile.js
cd "$ICI" && clerk test tests/
rm -rf "$O" && mkdir -p "$O" && cd "$O"
cp "$S"/libcatala/ocaml/*.ml "$S"/src/ocaml/*.ml .
cp "$S"/libcatala/ocaml/*.mli "$S"/src/ocaml/*.mli . 2>/dev/null || true
rm -f catala_runtime.ml* dates_calc.ml*
cp ../pont_js.ml .
P="-package catala.runtime_ocaml,catala.dates_calc,zarith,zarith_stubs_js,js_of_ocaml-compiler.runtime"
ORDRE=$(ocamlfind ocamldep $P -sort *.ml *.mli)
ocamlfind ocamlc $P -linkpkg -w -a $ORDRE -o regle.byte
js_of_ocaml --opt=3 --target-env browser "$L"/zarith_stubs_js/biginteger.js "$L"/zarith_stubs_js/runtime.js \
  regle.byte -o regle.js
{
  echo "// Fabriqué par catala/minimum_contributif/js/faire.sh : ne pas modifier."
  echo "// Sources : $(cd "$ICI" && cat src/*.catala_fr js/pont_js.ml | sha256sum | cut -d' ' -f1)"
  cat regle.js
  echo
  echo "const regle = globalThis.regleCatala;"
  echo "delete globalThis.regleCatala;"
  echo "export default regle;"
} > "$SORTIE"
ls -la "$SORTIE"; gzip -9 -c "$SORTIE" | wc -c
