"""La campagne que la DREES retient dans le cadrage de l'EACR.

La table empile les campagnes, et la DREES marque d'un booléen, colonne
``PlusRécent``, la ligne à lire pour chaque caisse et chaque année. L'année
qu'écrit le libellé de la source n'en tient pas lieu : au FSPOEIE, 2019 a été
révisée par « FSPOEIE_rétro20 », que rien ne range avant ni après « EACR
2019 » (action 193, 22 décembre 2026). Les classeurs de ces tests sont
fabriqués ; les deux effectifs sont ceux de la table publiée.
"""

from __future__ import annotations

import csv
import io
import sys
import zipfile
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "scripts" / "fetch"))

import drees_eacr  # noqa: E402
from lecture_xlsx import feuilles  # noqa: E402

ENTETE = ("CC", "Caisse", "Année", "Source", "Champ", "Sexe", "Resid", "Liq", "StatutSNCF",
          "PlusRécent", "effectifs")


def _classeur(nom: str, lignes: list[tuple]) -> bytes:
    """Un classeur Excel d'une feuille, textes partagés et booléens compris."""
    chaines: list[str] = []
    rangees = []
    for i, ligne in enumerate(lignes, 1):
        cellules = []
        for j, valeur in enumerate(ligne):
            ref = f"{chr(65 + j)}{i}"
            if isinstance(valeur, bool):
                cellules.append(f'<c r="{ref}" t="b"><v>{int(valeur)}</v></c>')
            elif isinstance(valeur, str):
                chaines.append(valeur)
                cellules.append(f'<c r="{ref}" t="s"><v>{len(chaines) - 1}</v></c>')
            else:
                cellules.append(f'<c r="{ref}"><v>{valeur}</v></c>')
        rangees.append(f'<row r="{i}">{"".join(cellules)}</row>')
    ns = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
    r = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    tampon = io.BytesIO()
    with zipfile.ZipFile(tampon, "w") as archive:
        archive.writestr("xl/workbook.xml", f'<workbook {ns} xmlns:r="{r}"><sheets>'
                         f'<sheet name="{nom}" sheetId="1" r:id="rId1"/></sheets></workbook>')
        archive.writestr("xl/_rels/workbook.xml.rels", '<Relationships><Relationship '
                         'Id="rId1" Type="feuille" Target="worksheets/sheet1.xml"/></Relationships>')
        archive.writestr("xl/sharedStrings.xml", f"<sst {ns}>" + "".join(
            f"<si><t>{c}</t></si>" for c in chaines) + "</sst>")
        archive.writestr("xl/worksheets/sheet1.xml",
                         f'<worksheet {ns}><sheetData>{"".join(rangees)}</sheetData></worksheet>')
    return tampon.getvalue()


def _cadrage(*observations: tuple[int, str, bool, float]) -> bytes:
    return _classeur(drees_eacr.FEUILLE, [ENTETE, *(
        ("0033", "FSPOEIE", annee, source, "ddir", "Ensemble", "Ensemble", "Ensemble",
         "Ensemble", recent, effectif)
        for annee, source, recent, effectif in observations)])


def test_un_booleen_du_classeur_se_lit_sur_demande():
    contenu = _classeur("essai", [("a", "b"), (True, False)])
    assert feuilles(contenu)["essai"] == {(0, 0): "a", (0, 1): "b"}
    lue = feuilles(contenu, booleens=True)["essai"]
    assert lue[(1, 0)] is True and lue[(1, 1)] is False


def test_la_campagne_retenue_est_celle_que_la_drees_marque():
    contenu = _cadrage((2019, "EACR 2019", False, 66616.0),
                       (2019, "FSPOEIE_rétro20", True, 66573.0),
                       (2020, "EACR 2020", True, 64000.0))
    _, effectifs = drees_eacr.lire_cadrage(contenu)
    assert effectifs == {"0033": {"2019": 66573.0, "2020": 64000.0}}


def test_la_pension_moyenne_lue_est_celle_du_travail_et_non_le_total():
    """Deux colonnes la chiffrent : ``m1``, l'avantage principal de droit
    direct, et ``mont``, qui y ajoute la réversion et la majoration pour
    enfants (documentation de l'EACR du 18 mai 2026, p. 8 et 9). Les deux
    montants de la SNCF sont fabriqués."""
    contenu = _classeur(drees_eacr.FEUILLE, [(*ENTETE, "m1", "mont"), (
        "0060", "SNCF", 2024, "EACR 2024", "ddir", "Ensemble", "Ensemble", "Ensemble",
        "Ensemble", True, 157708.0, 2410.0, 2600.0)])
    assert drees_eacr.lire_pensions_moyennes(contenu) == {"0060": {"2024": 2410.0}}


def test_mayotte_n_a_que_sa_pension_totale():
    """« La CSSM (Mayotte) […] ne comprend que les effectifs totaux (dtot) et la
    pension moyenne totale (mont) » (même documentation, p. 10)."""
    commun = ("Ensemble", "Ensemble", "Ensemble", "Ensemble", True)
    contenu = _classeur(drees_eacr.FEUILLE, [(*ENTETE, "m1", "mont"),
        ("0019", "CSSM", 2024, "EACR 2024", "dtot", *commun, 3579.0, "", 340.5),
        ("0060", "SNCF", 2024, "EACR 2024", "ddir", *commun, 157708.0, 2410.0, 2600.0),
        ("0060", "SNCF", 2024, "EACR 2024", "dtot", *commun, 221415.0, "", 2300.0)])
    assert drees_eacr.lire_pensions_moyennes(contenu) == {
        "0019": {"2024": 340.5}, "0060": {"2024": 2410.0}}


def test_l_effectif_du_fspoeie_en_2019_est_la_valeur_revisee():
    chemin = RACINE / "data" / "reference" / "regimes" / "effectifs_retraites.csv"
    with chemin.open(encoding="utf-8") as flux:
        lues = {(l["annee"], l["caisse"]): float(l["effectifs"])
                for l in csv.DictReader(x for x in flux if not x.startswith("#"))}
    assert lues[("2019", "fspoeie")] == 66573
