"""La minoration que la caisse locale de retraites de Nouvelle-Calédonie (CLR)
retient sur toutes ses pensions servies (Lp. 232-5 ; fiche
``clr_nouvelle_caledonie_minoration_des_pensions``).

Les essais du calcul sont écrits sur le portage, dans
``tests/js/minoration-clr.test.js``, leurs taux tirés des délibérations ; ce
fichier les joue seuls dans la suite rapide, et tient ce que la fabrique en
fait : les taux que le paquet porte, et la pension servie que le Python relit.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

from facade import Carriere, Simulateur, faire_vivre
from retraite_notionnelle.config import RACINE_DONNEES
from retraite_notionnelle.donnees.tables_du_droit import FichesDatees
from retraite_notionnelle.types_du_pont.carriere import Metier

RACINE = Path(__file__).resolve().parents[1]
FICHE = "clr_nouvelle_caledonie_minoration_des_pensions"


def test_la_minoration_des_pensions_de_la_clr_suit_ses_deliberations():
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage n'est pas vérifiable ici")
    execution = subprocess.run(
        ["node", "--test", "tests/js/minoration-clr.test.js"],
        cwd=RACINE, capture_output=True, text=True, encoding="utf-8", check=False)
    assert execution.returncode == 0, execution.stdout[-6000:] + execution.stderr[-2000:]


@pytest.mark.parametrize("echeance, effet, attendu", [
    # R. 232-7, dans les rédactions que citent les cas de test_cas_chiffres_clr.py.
    ("2006-03-31", "2005-01-01", 0.0),
    ("2006-04-01", "2006-04-01", 1.0),
    ("2010-04-01", "2006-04-01", 5.0),
    ("2014-02-28", "2005-01-01", 0.0),
    ("2014-03-01", "2005-01-01", 1.6),
    ("2015-03-01", "2005-01-01", 3.3),
    ("2023-10-01", "2018-01-01", 6.0),
    ("2024-08-01", "2018-01-01", 9.0),
    ("2025-12-31", "2005-01-01", 9.0),
    ("2026-01-01", "2026-01-01", 8.0),
    ("2027-12-31", "2005-01-01", 8.0),
    ("2028-01-01", "2026-01-01", 6.0),
])
def test_le_moteur_lit_le_taux_de_l_echeance_dans_les_versions_de_la_fiche(
        echeance, effet, attendu):
    """La version se choisit à l'échéance et à la date d'effet, et sa table, que
    la fabrique met au paquet, donne le taux du jour."""
    version = FichesDatees(RACINE_DONNEES).version_aux_dates(
        FICHE, {"pension.echeance": echeance, "liquidation.date_effet": effet})
    taux = [taux for du, au, taux in version["parametres"]["par_echeance"]
            if (du is None or du <= echeance) and (au is None or echeance < au)]
    assert taux == [attendu]


def test_la_pension_servie_se_relit_minoree():
    """Parti en janvier 2018 à 5 %, servi en 2026 à 8 % : la pension que le
    Python relit de l'étape est celle du départ, revalorisée, moins ce que le
    taux a pris de plus."""
    simulateur = Simulateur()
    carriere = Carriere.depuis_parcours(
        annee_naissance=1958, mois_naissance=1, jour_naissance=1, sexe="H",
        metiers=[Metier("fonctionnaire_pacifique", 22.0, 1.0)], interruptions={},
        age_liquidation=60.0, macro=simulateur.macro, nombre_enfants=0)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    vivante = faire_vivre(simulateur, carriere, resultat, 2026)
    (servie,) = vivante.regimes
    assert (servie.minoration_au_depart, servie.minoration) == (0.05, 0.08)
    assert servie.aujourd_hui == pytest.approx(
        servie.au_depart * servie.coefficient * 0.92 / 0.95, rel=1e-12)
    (decrite,) = vivante.donnees()["regimes"]
    assert (decrite["minoration_au_depart"], decrite["minoration"]) == (0.05, 0.08)
    (sortie,) = simulateur.simuler(carriere).dictionnaire()[
        "aujourd_hui"]["actuel"]["par_regime"]
    assert (sortie["minoration_au_depart"], sortie["minoration"]) == (0.05, 0.08)
