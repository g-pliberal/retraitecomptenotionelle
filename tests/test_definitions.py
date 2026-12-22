"""Le cadre de définitions (``docs/definitions.md``) parle la langue du dépôt.

Le document dit ce qu'est un régime, un effectif, un rapport, avec les noms de
champs et les codes que les données portent (note de décision 0010). Un code
renommé, un fichier déplacé ou un champ que le schéma ne décrit pas le rendraient
faux sans bruit.
"""

import re

import yaml

from retraite_notionnelle.config import RACINE_DONNEES
from retraite_notionnelle.donnees.affiliations import FAMILLES_STATUT
from retraite_notionnelle.donnees.regimes import CHAMPS_DE_LA_CAISSE

RACINE = RACINE_DONNEES.parent
DEFINITIONS = RACINE / "docs" / "definitions.md"


def _schema() -> dict:
    chemin = RACINE_DONNEES / "reference" / "regimes" / "_schema.yaml"
    return yaml.safe_load(chemin.read_text(encoding="utf-8"))["champs_regime"]


def _codes_cites() -> set[str]:
    return set(re.findall(r"`([^`\n]+)`", DEFINITIONS.read_text(encoding="utf-8")))


def test_le_schema_decrit_chaque_champ_du_bloc_caisse():
    """Un champ que le chargeur admet et que le schéma tait ne se devine pas."""
    assert set(_schema()["caisse"]["champs"]) == set(CHAMPS_DE_LA_CAISSE)


def test_les_definitions_nomment_chaque_etage_et_chaque_famille():
    cites = _codes_cites()
    assert set(_schema()["etage"]["valeurs"]) <= cites
    assert set(FAMILLES_STATUT) <= cites


def test_les_fichiers_que_les_definitions_citent_existent():
    chemins = {c for c in _codes_cites() if "/" in c and " " not in c}
    assert chemins
    absents = sorted(c for c in chemins if not (RACINE / c).exists())
    assert not absents
