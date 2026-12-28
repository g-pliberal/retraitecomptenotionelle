"""Le minimum contributif s'écrit en Catala et se compile en JavaScript.

GitHub n'a pas le compilateur : ce que le site appelle, ``minimum-compile.js``,
est commité avec l'empreinte des sources dont il sort. Qui change une source sans
relancer ``catala/minimum_contributif/js/faire.sh``, qui joue aussi les exemples
des circulaires, est arrêté ici.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
CATALA = RACINE / "catala" / "minimum_contributif"
COMPILE = RACINE / "moteur" / "js" / "droit" / "minimum-compile.js"


def test_le_minimum_compile_sort_des_sources_catala_du_depot():
    sources = sorted((CATALA / "src").glob("*.catala_fr"),
                     key=lambda chemin: chemin.name.encode()) + [CATALA / "js" / "pont_js.ml"]
    empreinte = hashlib.sha256(b"".join(s.read_bytes() for s in sources)).hexdigest()
    entete = COMPILE.read_text(encoding="utf-8").splitlines()[1]
    assert entete == f"// Sources : {empreinte}", (
        "les sources Catala ont changé : relancer catala/minimum_contributif/js/faire.sh")


def test_chaque_module_catala_a_ses_exemples():
    exemples = "".join(c.read_text(encoding="utf-8")
                       for c in sorted((CATALA / "tests").glob("*.catala_fr")))
    for source in (CATALA / "src").glob("*.catala_fr"):
        if source.stem != "baremes":
            module = source.stem.capitalize()
            assert f"Usage de {module}" in exemples, f"{source.name} n'a pas d'exemple"
