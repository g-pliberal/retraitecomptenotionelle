"""Les pensions que sert la caisse locale de retraites de Nouvelle-Calédonie
(CLR) : la minoration qu'elle retient de toutes (Lp. 232-5), le minimum où elle
s'arrête (Lp. 232-3 et Lp. 232-6), et le point d'indice qu'elles suivent ; fiches
``clr_nouvelle_caledonie_minoration_des_pensions``,
``clr_nouvelle_caledonie_minimum_de_pension`` et
``clr_nouvelle_caledonie_revalorisation_des_pensions``.

Les essais du calcul sont écrits sur le portage, dans ``tests/js/``, leurs
montants tirés des textes et de la caisse ; ce fichier les joue seuls dans la
suite rapide, et tient ce que la fabrique en fait : les valeurs que le paquet
porte, et la pension servie que le Python relit.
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


@pytest.mark.parametrize("essais", ["minoration", "minimum", "revalorisation"])
def test_les_pensions_de_la_clr_suivent_ses_textes(essais):
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage n'est pas vérifiable ici")
    execution = subprocess.run(
        ["node", "--test", f"tests/js/{essais}-clr.test.js"],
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


@pytest.mark.parametrize("effet, attendu", [
    # Le Journal officiel de la Nouvelle-Calédonie du 4 octobre 2006 porte 159 871 F par
    # mois, 80 % de l'indice 218 au point de juillet 2005 (53,2847 €), majorés de 73 % ;
    ("2003-06-30", None), ("2003-07-01", (218, 25, 0.04)), ("2005-12-31", (218, 25, 0.04)),
    # la caisse publie l'indice 230, et 3 % par annuité depuis la loi du pays n° 2014-5.
    ("2006-01-01", (230, 25, 0.04)), ("2014-02-28", (230, 25, 0.04)),
    ("2014-03-01", (230, 33.5, 0.03)), ("2026-12-31", (230, 33.5, 0.03)),
])
def test_le_minimum_se_lit_a_la_date_d_effet(effet, attendu):
    parametres = FichesDatees(RACINE_DONNEES).version_aux_dates(
        "clr_nouvelle_caledonie_minimum_de_pension",
        {"liquidation.date_effet": effet})["parametres"]
    if attendu is None:
        assert not parametres
        return
    assert tuple(parametres[nom] for nom in (
        "indice_minimum", "annuites_du_minimum_entier", "part_par_annuite")) == attendu
    # 159 871 F, 102 891 F et 179 782 F par mois, à un franc près, mille francs à 8,38 euros.
    publies = {218: [(53.2847, 1.73, 159871)],
               230: [(56.2323, 1.0, 102891), (56.7946, 1.73, 179782)]}
    for point, majoration, francs in publies[parametres["indice_minimum"]]:
        assert (parametres["part_du_traitement"] * parametres["indice_minimum"] * point
                * majoration / 12 / 0.00838) == pytest.approx(francs, abs=1.0)
    assert 1 + parametres["indemnite_de_residence"] == 1.73


def test_la_pension_au_minimum_se_relit_avec_ce_que_la_caisse_peut_en_retenir():
    """Parti en janvier 2018 à trois cinquièmes du salaire moyen : 5 % au départ, puis
    6,9 au lieu de 8, parce que la pension entière, 1 602,89 € par mois, ne passe le
    minimum, 1 491,66 € au point de 2018, que d'autant."""
    simulateur = Simulateur()
    carriere = Carriere.depuis_parcours(
        annee_naissance=1958, mois_naissance=1, jour_naissance=1, sexe="H",
        metiers=[Metier("fonctionnaire_pacifique", 22.0, 0.6)], interruptions={},
        age_liquidation=60.0, macro=simulateur.macro, nombre_enfants=0)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    (pension,) = resultat.pensions_par_regime
    minimum = 0.80 * 230 * 56.2323 * 1.73
    assert pension.minoration_au_plus == pytest.approx(
        1 - minimum / (pension.montant / 0.95), rel=1e-12)
    (servie,) = faire_vivre(simulateur, carriere, resultat, 2026).regimes
    assert (servie.minoration_au_depart, servie.minoration) == (0.05, pension.minoration_au_plus)
    assert servie.aujourd_hui == pytest.approx(minimum * 56.7946 / 56.2323, rel=1e-12)
