"""Les indicateurs de cycle de vie confrontés au COR, à TRAJECTOiRE, à l'OCDE et à l'ETK.

Le dépôt calcule depuis l'action 138 (étape 9) la durée de retraite, le taux de
récupération, le rendement interne et le patrimoine retraite de ses carrières
(``moteur/js/cycle-de-vie.js``, que ce module fait tourner par node ;
définitions dans ``tests/test_cycle_de_vie.py``). Cinq références en publient,
chacune sous ses conventions, et ce module les refait sous les mêmes :

* LE COR, rapport annuel de juin 2026 (``tests/temoins/cor_cycle_de_vie.json``,
  ``scripts/fetch/cor_cycle_de_vie.py``) : l'espérance de vie à 60 ans de chaque
  génération, celle des projections de l'INSEE, et le rendement interne net du
  cas type n° 2, sur les carrières que TRAJECTOiRE a bâties pour lui ;
* TRAJECTOiRE, exécuté à part (``tests/temoins/trajectoire.json``) : sa durée de
  retraite rapportée à la carrière, son taux d'annuité, son taux de
  cotisation, sur les mêmes carrières ;
* L'OCDE, *Pensions at a Glance 2025* (``tests/temoins/ocde_pensions.json``,
  ``scripts/fetch/ocde_pensions.py``) : le taux de remplacement et le patrimoine
  retraite d'un salarié entré à 22 ans en 2024, bruts et nets de l'impôt sur
  le revenu, sous ses hypothèses macroéconomiques (jeu ``ocde_2025``) ;
* L'ETK, le Centre finlandais des pensions, son mémo du 26 octobre 2023 sur
  le coefficient d'espérance de vie de 2024 : l'âge cible de la génération
  1962, et la règle qui le donne ;
* LE SIMULATEUR DU COR, réécrit par B. Scherrer et M. Baudin
  (``brunoscherrer/retraites``, au commit ``f3c2d92``) : la part de la vie
  passée en retraite en 2020 et en 2070, et l'âge qui tiendrait la première.

Chaque grandeur concorde à sa tolérance, ou son écart est DÉCLARÉ avec sa cause
et sa borne ; un écart déclaré qui rentrerait dans la tolérance fait échouer le
test, comme dans ``tests/test_trajectoire.py``.

Ce que la première confrontation a montré, le 7 octobre 2026 :

* **Concordent** — l'espérance de vie à 60 ans des générations 1960 à 2000,
  à 0,02 an près par sexe depuis l'étape 7, publiée le même soir : les tables
  du dépôt sont celles de l'INSEE ; la
  durée de retraite rapportée à la carrière de TRAJECTOiRE, exactement, sur
  ses cas types du COR, avec un âge de décès par génération ; le rendement
  interne net du cas type n° 2, à 0,3 point près, et son profil décroissant ;
  l'écart de rendement du cadre au non-cadre de la génération 2000 ; le
  coefficient de rente de l'OCDE des hommes.
* **Contre le dépôt** — la génération 1941, dont les quotients observés sont
  de 5 à 10 % sous ceux de ses voisines à chaque âge de 60 à 83 ans : son
  espérance de vie à 60 ans dépasse celle de l'INSEE de 0,3 an pour les
  hommes et de 0,2 pour les femmes, et son diviseur en hérite. À reprendre
  avec les données.
* **Des conventions** — le dépôt ne portait pas les contributions d'équilibre
  de l'Agirc-Arrco (AGFF, CEG, CET), que TRAJECTOiRE compte, et cotisait à
  l'Arrco au taux minimal, TRAJECTOiRE au taux moyen des entreprises : son
  taux de cotisation du privé était inférieur de 10 à 12 %. Pour l'État, le dépôt
  compte la part de la contribution que la Cour des comptes rattache à la
  retraite de l'agent, TRAJECTOiRE et le COR la seule retenue. L'Agirc-Arrco
  que l'OCDE projette sert un quart de plus que celui du dépôt, sous la
  convention du COR. La mortalité de l'ONU fait vivre les femmes plus
  longtemps que celle de l'INSEE.

Ce que le 9 octobre 2026 a changé : le dépôt compte les contributions
d'équilibre (``contributions_equilibre.py``). Son taux de cotisation du privé
est celui de TRAJECTOiRE à 0,4 % près, aux taux moyens de l'Arrco ; le COR les
compte aussi, ce que montre le rendement de chaque régime de la génération
2000. Le rendement du cas type n° 2 en perd 0,22 à 0,25 point, et l'écart au
COR des générations 1963 à 1970, que l'oubli compensait, apparaît : commun au
régime général et à l'Agirc-Arrco, sa cause reste à trouver.

Ce que le 10 octobre 2026 a trouvé : la cause est au COR. Le rendement brut du
dépôt retrouve, pente comprise, la série brute que le COR publiait en juin
2025 ; sa série nette de 2026 n'en est pas la version nette, il l'a révisée
d'autre chose, qu'il ne dit pas, négative ou nulle pour les générations 1955
et 1960, croissante ensuite. Ni ses projections, ni les carrières, ni les
cotisations ne referment l'écart.

Le même jour, aux données : la marche de la génération 1941 n'était pas dans
sa mortalité, mais dans la table d'Eurostat, qui suppose que chaque
génération passe une demi-année dans chaque carré de Lexis : la génération
1940, née plutôt en début d'année, et celle de 1941, plutôt en fin, le
démentent. Les quotients observés se calculent désormais génération par
génération, comme l'INSEE (``scripts/fetch/eurostat_mortalite.py``) : son
espérance de vie à 60 ans rejoint celle de l'INSEE à 0,06 an près, et celle
des générations 1940 à 1959 à moins de 0,08 an.

Encore le 10 octobre 2026, l'âge d'équilibre : la règle de l'âge cible de
l'ETK, appliquée au compte, est l'égalité des diviseurs, la majoration pour
report y étant actuarielle, 0,30 à 0,31 % par mois à 65 ans au lieu de 0,4 % ;
elle redonne l'âge cible finlandais de la génération 1962 sur le mémo de
l'ETK. La part de la vie en retraite du simulateur du COR est celle du dépôt
sous la convention du COR, et ses chiffres se retrouvent sur ses espérances
de vie ; sur celles du dépôt, plus basses que celles du COR de 2019 de 1,2 an
(génération 1958) à 3,2 ans (génération 2007), l'âge qui tiendrait en 2070 la
part de 2020 est 65,4 ans au lieu de 66,7. Celle du COR de 2026, génération
par génération, se retrouve à 0,1 point près.

Le 13 octobre 2026, l'impôt sur le revenu (action 138, étape 5) : la pension
brute de l'OCDE, passée par les prélèvements et l'impôt du dépôt, au barème
projeté sur le salaire moyen, redonne son taux net à 0,4 point près au salaire
moyen et à deux fois ; à la moitié, où rien n'est imposé, l'écart, 1,2 point,
est celui de la CSG, que le dépôt tient au taux plein. Sa rente nette suit sa
rente brute à 1,2 % près, comme celle de l'OCDE à 0,5 % près.

Le 19 octobre 2026, le portage (action 161, étape 5) : ces grandeurs se
calculent par le portage du cycle de vie, celui que le site fait tourner, et
non plus par son jumeau Python (``tests/js/cycle-de-vie-references.mjs``), sur
le paquet des données du jour. Le Python ne résout que les carrières des
références — la saisie que TRAJECTOiRE a bâtie, les options d'un cas type et
l'âge où le pilote le fait partir, celles du salarié de l'OCDE — et ce
qu'elles publient ; le portage simule et calcule le reste, les comptes régime
par régime et la valeur de service de l'Agirc-Arrco compris. Les 4 267 nombres
que rendent ses lectures, confrontés un à un à ceux du jumeau Python, sont les
mêmes au bit près. Sur le paquet du dépôt, en retard ce jour-là sur le code qui
le lit, les cotisations que l'Unédic verse pour le chômeur du cas type n° 3
manquaient.
"""

from __future__ import annotations

import datetime as dt
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from retraite_notionnelle import pont
from retraite_notionnelle.castypes import CAS_TYPES, CasType, departs_au_portage
from retraite_notionnelle.config import Parametres
from retraite_notionnelle.donnees.mortalite import DonneesMortalite
from retraite_notionnelle.donnees.prelevements_historiques import (
    charger_prelevements_historiques,
)
from retraite_notionnelle.donnees.salaire_moyen import salaire_moyen_annuel
from facade import Simulateur

RACINE = Path(__file__).resolve().parents[1]
TEMOINS = RACINE / "tests" / "temoins"
#: Le programme par lequel le portage calcule ce que ce module confronte.
PORTAGE = RACINE / "tests" / "js" / "cycle-de-vie-references.mjs"


def _temoin(nom: str) -> dict:
    return json.loads((TEMOINS / nom).read_text(encoding="utf-8"))


def _au_portage(**lectures) -> dict:
    """Ce que le portage du cycle de vie rend de chacune des ``lectures``, sous
    son nom (``tests/js/cycle-de-vie-references.mjs``), sur le paquet des
    données du jour (``pont.paquet_des_donnees``) : celui du dépôt n'est refait
    qu'à la fabrique suivante, et un portage qui le lit en retard sur son code
    le lit de travers."""
    entree = (b'{"paquet":' + pont.paquet_des_donnees()
              + b',"demande":' + json.dumps(lectures).encode("utf-8") + b"}")
    execution = subprocess.run(["node", str(PORTAGE)], input=entree, cwd=RACINE,
                               capture_output=True, check=False)
    assert execution.returncode == 0, execution.stderr.decode("utf-8", "replace")[-4000:]
    return json.loads(execution.stdout)


@pytest.fixture(scope="module")
def cor() -> dict:
    return _temoin("cor_cycle_de_vie.json")


@pytest.fixture(scope="module")
def trajectoire() -> dict:
    return _temoin("trajectoire.json")


@pytest.fixture(scope="module")
def ocde() -> dict:
    return _temoin("ocde_pensions.json")


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


@pytest.fixture(scope="module")
def portage():
    """Le cycle de vie se calcule par le portage, que node fait tourner ; sous
    les présomptions décalées, que le Python seul suit, ses tests se taisent
    comme toute confrontation au portage (``tests/conftest.py``)."""
    if shutil.which("node") is None:
        pytest.skip("node absent : le cycle de vie ne se calcule pas ici")


# ---------------------------------------------------------------------------
# Le COR : l'espérance de vie à 60 ans, le rendement interne
# ---------------------------------------------------------------------------

#: Les générations dont l'espérance de vie à 60 ans s'écarte de celle de
#: l'INSEE, la cause, et la borne de l'écart (en années, par sexe). Aucune
#: depuis le 10 octobre 2026 : la génération 1941, qui la dépassait de 0,32 an
#: pour les hommes et de 0,22 pour les femmes, devait sa marche à la table
#: d'Eurostat, non à sa mortalité (``test_donnees.py``).
ECARTS_ESPERANCE: dict[int, tuple[str, float, float]] = {}


def test_l_esperance_de_vie_a_60_ans_des_generations_est_celle_de_l_insee(cor, simulateur):
    """Le COR publie, avec sa durée de retraite, l'espérance de vie à 60 ans de
    chaque génération de 1940 à 2000, par sexe, du scénario central des
    projections de l'INSEE (figure 3.6, données complémentaires). Le dépôt la
    retrouve sur ses tables de génération : à 0,05 an près dès la génération
    1960, dont il lit les quotients projetés de l'INSEE depuis l'étape 7 ; à
    0,1 an près avant, où ses quotients observés, calculés comme ceux de
    l'INSEE sur les décès et les populations d'Eurostat depuis le 10 octobre
    2026, ne sont pas exactement ceux que l'INSEE retient."""
    # Les tables de génération du simulateur, lues par leur chargeur.
    mortalite = DonneesMortalite(simulateur.parametres.racine_donnees,
                                 hypothese=simulateur.parametres.hypothese_esperance_vie)
    esperances = cor["duree_retraite"]["esperance_60"]
    for generation in range(1940, 2001):
        for sexe, qui in (("H", "hommes"), ("F", "femmes")):
            ecart = (mortalite.esperance_residuelle(60.0, generation + 60.0, sexe)
                     - esperances[qui][str(generation)])
            if generation in ECARTS_ESPERANCE:
                _, bas, haut = ECARTS_ESPERANCE[generation]
                assert bas <= ecart <= haut, (generation, sexe, ecart)
            else:
                tolerance = 0.05 if generation >= 1960 else 0.10
                assert abs(ecart) <= tolerance, (generation, sexe, ecart)


#: Les cas types n° 2 du COR que TRAJECTOiRE a bâtis pour le témoin.
GENERATIONS_CAS_TYPE_2 = (1955, 1960, 1963, 1964, 1970)


@pytest.fixture(scope="module")
def cas_type_2(trajectoire, portage) -> dict[int, dict]:
    """Les indicateurs de chaque génération du cas type n° 2, sur la carrière
    que TRAJECTOiRE a bâtie pour lui, simulée comme le site simule une saisie :
    sous les conventions du COR, et sous les mêmes, la pension brute."""
    lus = _au_portage(indicateurs={"conventions": ["cor", "cor_brute"], "cas": [
        {"cle": str(generation), "requete": trajectoire["cas"][f"cor_2_{generation}"]["requete"]}
        for generation in GENERATIONS_CAS_TYPE_2]})["indicateurs"]
    return {generation: lus[str(generation)] for generation in GENERATIONS_CAS_TYPE_2}


#: Les générations dont le rendement du cas type n° 2 s'écarte de celui du COR
#: de juin 2026 au-delà de la tolérance, et les bornes de l'écart, dépôt moins
#: COR. La cause est la même pour toutes : la série de 2026 n'est pas celle de
#: 2025, que le dépôt retrouve, rendue nette ; le COR l'a révisée d'autre chose
#: (:data:`REVISION_DE_2026`), que ni son rapport ni son annexe ne disent.
ECARTS_RENDEMENT = {1963: (-0.0040, -0.0020), 1964: (-0.0045, -0.0025),
                    1970: (-0.0060, -0.0040)}

#: Ce que le COR a changé au rendement du cas type n° 2 entre juin 2025 et juin
#: 2026, au-delà du passage au net : sa série de 2026 moins celle de 2025, moins
#: ce que les prélèvements retirent au rendement du dépôt (0,30 point pour
#: chacune). Bornes, en points de rendement, par génération : −0,14 pour 1955,
#: rien pour 1960, puis croissante — +0,17 pour 1963, +0,31 pour 1964, +0,44
#: pour 1970 (mesures du 10 octobre 2026).
REVISION_DE_2026 = {1955: (-0.0020, 0.0000), 1960: (-0.0010, 0.0010),
                    1963: (0.0010, 0.0025), 1964: (0.0025, 0.0040),
                    1970: (0.0035, 0.0050)}


def test_le_rendement_interne_du_cas_type_2_est_celui_du_cor(cor, cas_type_2):
    """Le COR publie le rendement interne net de son cas type n° 2, flux
    actualisés selon le salaire moyen (figure 3.7). Sous ses conventions —
    les deux sexes réunis, le décès à 60 ans plus l'espérance de vie à 60 ans
    de la génération, la pension nette au taux plein, les cotisations seules,
    contributions d'équilibre de l'Agirc-Arrco comprises, comme lui (test du
    rendement par régime) — et sur les carrières que TRAJECTOiRE a bâties
    pour lui, le dépôt le retrouve à 0,2 point près pour les générations 1955
    et 1960, et décroissant comme lui de 1955 à 1970.

    Mais il décroît plus vite : de 0,9 point de 1955 à 1970, le COR de 0,4.
    La cause est au COR (test suivant) : le rendement brut du dépôt retrouve,
    pente comprise, la série brute que le COR publiait en juin 2025, et sa
    série nette de 2026 n'en est pas la version nette ; il l'a révisée d'autre
    chose, qui croît avec la génération (:data:`REVISION_DE_2026`). Ni sa
    trajectoire du salaire moyen (+0,02 à +0,03 point), ni ses conventions de
    l'Agirc-Arrco, taux moyen et valeur de service (−0,02 à −0,05), ni les
    carrières refaites sur le profil qu'il décrit (−0,03 à +0,04) ne
    referment l'écart ; il compte les cotisations comme le dépôt (figure 3.1 :
    27,9 % en 2025), et, selon son annexe, sans les allègements (note du 10
    octobre 2026)."""
    publie = cor["rendement_cas_type_2"]
    calcules = {}
    for generation, lus in cas_type_2.items():
        calcules[generation] = lus["cor"]["rendement_smpt"]
        ecart = calcules[generation] - publie[str(generation)]
        if generation in ECARTS_RENDEMENT:
            bas, haut = ECARTS_RENDEMENT[generation]
            assert bas <= ecart <= haut and abs(ecart) > 0.002, (generation, ecart)
        else:
            assert abs(ecart) <= 0.002, (generation, calcules[generation],
                                         publie[str(generation)])
    rangs = list(GENERATIONS_CAS_TYPE_2)
    assert all(calcules[a] > calcules[b] for a, b in zip(rangs, rangs[1:]))
    assert all(publie[str(a)] > publie[str(b)] for a, b in zip(rangs, rangs[1:]))
    assert ((calcules[1955] - calcules[1970])
            > 2.0 * (publie["1955"] - publie["1970"]))


def test_le_rendement_brut_du_cas_type_2_est_celui_du_cor_de_2025(cor, cas_type_2):
    """Jusqu'en juin 2025, le COR publiait le rendement interne BRUT de son
    cas type n° 2 : il « était évalué à partir des rémunérations brutes »
    (rapport de juin 2026, note 140). Sous les mêmes conventions, pension
    brute, le dépôt le retrouve à 0,2 point près pour les cinq générations, et
    sa pente avec lui : de 1955 à 1970, 0,90 point de baisse au dépôt, 0,94
    au COR. Ce qui reste, 0,17 point au plus, tient au salaire moyen : le COR
    actualise selon sa rémunération moyenne par tête — revenu mixte et
    salaires sur l'emploi total —, qui a crû de 0,26 point par an de moins que
    le salaire moyen des salariés, celui du dépôt, de 2004 à 2024 ; déflaté par
    elle, le dépôt le retrouve à 0,07 point près.

    Le passage au net retire 0,30 point au rendement du dépôt, à chaque
    génération. La série de 2026 n'est pas celle de 2025 moins autant : le
    COR l'a révisée d'autre chose (:data:`REVISION_DE_2026`) : −0,14 point
    pour 1955, rien pour 1960, de +0,17 à +0,44 de 1963 à 1970, +0,6 pour la
    génération 2000 — l'écart déclaré du test précédent, à ce reste près. Ni
    la mortalité (l'Insee de 2026 retire 0,7 an à l'espérance de vie à 60 ans
    de la génération 2000), ni la productivité (0,7 % les deux années), ni les
    taux de cotisation ne l'expliquent ; les allègements généraux, que le
    rapport de 2026 fait jouer pour le SMIC et les cas types genrés, quand son
    annexe dit les cotisations « sans les allègements », en sont le seul
    candidat trouvé, et pour une part seulement (note du 10 octobre 2026)."""
    brut_2025 = cor["rendement_cas_type_2_brut_2025"]
    net_2026 = cor["rendement_cas_type_2"]
    bruts = {}
    for generation, lus in cas_type_2.items():
        net = lus["cor"]["rendement_smpt"]
        bruts[generation] = lus["cor_brute"]["rendement_smpt"]
        cle = str(generation)
        assert abs(bruts[generation] - brut_2025[cle]) <= 0.002, (generation, bruts[generation])
        assert -0.0035 <= net - bruts[generation] <= -0.0025, (generation, net - bruts[generation])
        revision = (net_2026[cle] - brut_2025[cle]) - (net - bruts[generation])
        bas, haut = REVISION_DE_2026[generation]
        assert bas <= revision <= haut, (generation, revision)
    assert abs((bruts[1955] - bruts[1970])
               - (brut_2025["1955"] - brut_2025["1970"])) <= 0.001


#: Les générations du bilan d'une vie que TRAJECTOiRE n'a pas bâties, dont deux
#: des trois ont cotisé avant 1967. Le COR ne remonte pas au-delà de 1940.
GENERATIONS_ANCIENNES = (1940, 1945, 1950)


@pytest.mark.exterieure("COR, rapport annuel de juin 2025, figure 3.7")
def test_le_rendement_des_generations_d_avant_1955_est_celui_du_cor_de_2025(
        cor, trajectoire, simulateur, portage):
    """Le bilan d'une vie remonte à la génération 1915, celui de TRAJECTOiRE à
    1955. Le cas type n° 2 de 1955, payé au même âge la même part du salaire
    moyen et parti à 60 ans, a en 1940, 1945 et 1950 le rendement brut que le COR
    publie, à 0,2 point près, la tolérance du test précédent : 2,56, 2,19 et
    1,90 % au dépôt, 2,40, 2,11 et 1,89 % au COR (mesures du 2 janvier 2027)."""
    requete = trajectoire["cas"]["cor_2_1955"]["requete"]
    parts = {}
    for ligne in requete["releve"].split(","):
        annee, _, salaire = ligne.split(":")
        parts[int(annee) - 1955] = (float(salaire)
                                    / salaire_moyen_annuel(simulateur.macro, int(annee)))
    lus = _au_portage(indicateurs={"conventions": ["cor_brute"], "cas": [
        {"cle": str(generation), "requete": {
            "naissance": f"{generation}-01-01", "sexe": requete["sexe"],
            "liquidation": f"{generation + 60}-01",
            "releve": ",".join(
                f"{generation + age}:salarie_prive_non_cadre:"
                f"{part * salaire_moyen_annuel(simulateur.macro, generation + age):.0f}"
                for age, part in parts.items() if age < 60)}}
        for generation in GENERATIONS_ANCIENNES]})["indicateurs"]
    publie = cor["rendement_cas_type_2_brut_2025"]
    for cle, indicateurs in lus.items():
        calcule = indicateurs["cor_brute"]["rendement_smpt"]
        assert abs(calcule - publie[cle]) <= 0.002, (cle, calcule, publie[cle])


#: Le rendement brut du cas type n° 2 de la génération 2000, actualisé selon les
#: prix, au COR de juin 2025 : « 1,2 % » (annexe méthodologique en ligne du
#: rapport de juin 2025, figure A2.11, lecture), au dixième de point.
RENDEMENT_PRIX_2000_BRUT_2025 = 0.012


def test_la_revision_de_2026_tient_aux_flux_non_a_l_actualisation(cor, cas_type_2):
    """Le COR publie aussi le rendement net du cas type n° 2 actualisé selon
    les prix (annexe méthodologique de juin 2026, figure A2.13). Les deux
    actualisations lui donnent la même pente : de 1955 à 1970, 0,29 point de
    baisse sous les prix, 0,36 sous le salaire moyen ; au dépôt, 0,94 et 0,89.
    Sous les prix, communs au dépôt et au COR, l'écart de pente demeure :
    la révision de 2026 (:data:`REVISION_DE_2026`) n'est ni dans le salaire
    moyen du COR, ni dans le passage à une rémunération nette, mais dans les
    flux, cotisations ou pensions. La génération 2000 le dit aussi : de 2025 à
    2026, son rendement gagne 0,33 point sous le salaire moyen (0,50 % brut,
    0,83 % net) et autant sous les prix (1,2 %, 1,53 %) ; l'écart des deux
    actualisations reste 0,70 point, la productivité du COR les deux années.
    Ni le rapport, ni son annexe, ni la séance du 16 avril 2026 qui l'a
    préparé ne disent la révision (note du 18 octobre 2026)."""
    prix, smpt = cor["rendement_cas_type_2_prix"], cor["rendement_cas_type_2"]
    calcules = {generation: lus["cor"] for generation, lus in cas_type_2.items()}
    pente_cor = prix["1955"] - prix["1970"]
    pente_depot = calcules[1955]["rendement_reel"] - calcules[1970]["rendement_reel"]
    assert abs(pente_cor - (smpt["1955"] - smpt["1970"])) <= 0.001, pente_cor
    assert abs(pente_depot - (calcules[1955]["rendement_smpt"]
                              - calcules[1970]["rendement_smpt"])) <= 0.001, pente_depot
    assert pente_depot > 2.0 * pente_cor, (pente_depot, pente_cor)
    assert abs((prix["2000"] - smpt["2000"])
               - (RENDEMENT_PRIX_2000_BRUT_2025
                  - cor["rendement_cas_type_2_brut_2025"]["2000"])) <= 0.0005


#: Les régimes que le COR range sous l'Agirc-Arrco.
REGIMES_AGIRC_ARRCO = {"arrco", "arrco_tranche_2", "agirc", "agirc_arrco"}


@pytest.fixture(scope="module")
def generation_2000(simulateur, portage) -> dict[str, dict[str, float]]:
    """Le salarié au salaire moyen et le cadre de la grille, nés en 2000, partis
    à l'âge où le pilote les fait partir : leur rendement interne net sous les
    conventions du COR, en tout, et celui de la Cnav et de l'Agirc-Arrco, avec
    et sans les contributions d'équilibre, chacun sur ses cotisations et sa
    pension (``rendements_par_regime`` du programme). La carrière part après
    l'année courante : la pension de la Cnav suit les prix, celle de
    l'Agirc-Arrco la règle de ``niveauxActuels``, les prix aussi sous le
    simulateur individuel, qui n'a pas la valeur de service que le COR
    projette (``Parametres.conventions_cor``)."""
    types = {code: next(c for c in CAS_TYPES if c.code == code)
             for code in ("salaire_moyen", "cadre")}
    departs, refus = departs_au_portage(
        simulateur, {code: (type_, 2000) for code, type_ in types.items()})
    assert not refus
    cas = [{"cle": code, "options": type_.options(2000, departs[code][0])}
           for code, type_ in types.items()]
    return _au_portage(rendements_par_regime={
        "cas": cas, "agirc_arrco": sorted(REGIMES_AGIRC_ARRCO)})["rendements_par_regime"]


def test_le_cor_compte_les_contributions_d_equilibre_comme_des_cotisations(cor, generation_2000):
    """Le COR ne compte que « les cotisations » ; les contributions
    d'équilibre de l'Agirc-Arrco en sont-elles ? Il publie, pour la
    génération 2000, le rendement de chaque régime (figure 3.A). Le dépôt est
    sous lui au régime général seul, de 0,45 point pour le salarié au salaire
    moyen et de 0,68 pour le cadre — ce qui ne doit rien à la complémentaire.
    À l'Agirc-Arrco, avec les contributions d'équilibre, il est sous lui
    d'autant, à 0,35 point près (0,13 et 0,31) ; sans elles, il serait
    au-dessus de lui, à près de 0,9 point de l'écart du régime général.
    Remesuré le 31 décembre 2026 : les salaires projetés, revalorisés au
    millième inférieur comme à la Cnav, baissent la pension de base, et elle
    seule, de 0,02 point de rendement. Le COR les
    compte donc, comme
    TRAJECTOiRE, dont il tient ses cas types, et le dépôt les compte depuis le
    9 octobre 2026 (``contributions_equilibre.py``)."""
    publie = cor["rendement_generation_2000"]
    for code, profil in (("salaire_moyen", "non_cadre"), ("cadre", "cadre")):
        rendements = generation_2000[code]
        cnav = rendements["cnav"] - publie[profil]["cnav"]
        avec = rendements["agirc_arrco"] - publie[profil]["agirc_arrco"]
        sans = rendements["agirc_arrco_sans_contributions"] - publie[profil]["agirc_arrco"]
        assert cnav < -0.003, (profil, cnav)
        assert abs(avec - cnav) <= 0.0035, (profil, cnav, avec)
        assert sans - cnav >= 0.007, (profil, cnav, sans)


def test_le_rendement_du_cadre_est_sous_celui_du_non_cadre_comme_au_cor(cor, generation_2000):
    """Génération 2000 (figure 3.A) : le cadre rend 0,04 %, le non-cadre
    0,83 %, parce qu'une part de la rémunération du cadre cotise au-dessus du
    plafond sans ouvrir de droit au régime général. Sous les mêmes
    conventions, le cadre et le salarié au salaire moyen de la grille
    s'écartent d'autant, à 0,25 point près : de 0,97 point, contre 0,78. Ils
    s'écartaient de 0,86 point avant que le dépôt compte les contributions
    d'équilibre, que le cadre verse au taux de la tranche 2 sur une plus
    grande part de sa rémunération ; les cas types de la grille ne sont pas
    ceux du COR."""
    publie = cor["rendement_generation_2000"]
    ecart_publie = publie["cadre"]["total"] - publie["non_cadre"]["total"]
    ecart = generation_2000["cadre"]["total"] - generation_2000["salaire_moyen"]["total"]
    assert ecart < 0.0 and ecart_publie < 0.0
    assert abs(ecart - ecart_publie) <= 0.0025, (ecart, ecart_publie)


# ---------------------------------------------------------------------------
# TRAJECTOiRE : la durée, le flux des pensions, la cotisation
# ---------------------------------------------------------------------------

#: L'âge de décès des cas types du COR dans TRAJECTOiRE, par génération :
#: ``round(60 + e60)`` de la table du COR (``casTypesCOR.R``, l. 94), plus les
#: six mois que son calcul ajoute (``fonctionsCalculsPensions.R``, l. 4692).
AGES_DE_DECES_TRAJECTOIRE = {1955: 86.5, 1960: 87.5, 1963: 87.5, 1964: 87.5, 1970: 88.5}

#: Les cas dont TRAJECTOiRE compte d'autres années de carrière que le dépôt,
#: et la cause ; l'âge de décès qu'on en déduirait s'écarte alors du sien.
CARRIERES_COMPTEES_AUTREMENT = {
    "cor_3_1955": "une année de chômage, que TRAJECTOiRE compte comme une année "
                  "de carrière quand son script lui donne un revenu",
    "cor_4_1955": "des années d'AVPF, dont TRAJECTOiRE multiplie l'assiette par "
                  "douze et qu'il compte comme des années de carrière",
    "cor_4_1963": "des années d'AVPF, comptées par TRAJECTOiRE",
    "cor_4_1964": "des années d'AVPF, comptées par TRAJECTOiRE",
}


def _cas_du_cor(trajectoire: dict) -> list[tuple[str, int, dict]]:
    cas = []
    for cle, contenu in sorted(trajectoire["cas"].items()):
        if contenu.get("jeu") == "cas_types_cor" and contenu["trajectoire"].get("indicateurs"):
            cas.append((cle, int(contenu["generation"]), contenu))
    return cas


@pytest.fixture(scope="module")
def flux_trajectoire(trajectoire, simulateur, portage) -> dict[str, dict]:
    """Chaque carrière du témoin rejouée comme le site simule une saisie, et ce
    que le portage tire du flux de son scénario 1 (``trajectoire`` du
    programme) : l'âge du départ et les années de carrière ; les indicateurs
    sous le décès que le rapport de TRAJECTOiRE implique, les deux sexes
    réunis, ceux du flux recalé sur sa pension de départ, et ceux des
    cotisations refaites à la seule retenue de l'agent les années à l'État ;
    le remplacement net de sa pension nette."""
    historique = charger_prelevements_historiques(simulateur.parametres.racine_donnees)
    cas = []
    for cle, contenu in sorted(trajectoire["cas"].items()):
        if "requete" not in contenu or not contenu["trajectoire"].get("indicateurs"):
            continue
        cas.append({
            "cle": cle, "requete": contenu["requete"],
            "duree_relative": contenu["trajectoire"]["indicateurs"][
                "dureeRetraiteRelativeDureeCotisation"],
            "pension": _pension_de_trajectoire(contenu),
            "pension_nette": _pension_nette_de_trajectoire(contenu, historique),
        })
    return _au_portage(trajectoire={
        "cas": cas, "regimes_etat": sorted(REGIMES_ETAT),
    })["trajectoire"]


def test_la_duree_de_retraite_rapportee_a_la_carriere_est_celle_de_trajectoire(
        trajectoire, flux_trajectoire):
    """TRAJECTOiRE rapporte la durée de retraite au nombre d'années de
    carrière (``dureeRetraiteRelativeDureeCotisation``). Le dépôt compte les
    mêmes années et liquide à la même date : sur chaque cas type du COR,
    l'âge de décès que son rapport implique est celui de la génération, au
    mois près, sauf où l'un compte des années que l'autre ne compte pas."""
    for cle, generation, contenu in _cas_du_cor(trajectoire):
        lus = flux_trajectoire[cle]
        rapport = contenu["trajectoire"]["indicateurs"]["dureeRetraiteRelativeDureeCotisation"]
        implicite = lus["age"] + rapport * lus["duree_carriere"]
        attendu = AGES_DE_DECES_TRAJECTOIRE[generation]
        if cle in CARRIERES_COMPTEES_AUTREMENT:
            assert abs(implicite - attendu) > 1.0 / 12.0, cle
        else:
            assert implicite == pytest.approx(attendu, abs=1.0 / 24.0), cle


#: Les carrières d'un seul statut à la fois : TRAJECTOiRE compte jusqu'à seize
#: fois le revenu d'une année partagée entre deux états (``test_trajectoire``),
#: ce qui fausse son taux d'annuité ailleurs ; ses âges et durées des emplois
#: actifs et super-actifs sont les siens.
UN_SEUL_STATUT = ("cor_2_", "cor_2bis_", "cor_5_", "cor_6_", "cor_7_", "cor_10_",
                  "cor_11_", "rg_", "fp_", "loi_2023_")


def _pension_de_trajectoire(contenu: dict) -> float:
    """La pension annuelle au départ, hors RAFP, que le dépôt sert à part."""
    return 12.0 * sum(caisse["pension_mensuelle"]
                      for nom, caisse in contenu["trajectoire"]["caisses"].items()
                      if nom != "Rafp")


def test_le_flux_des_pensions_a_l_allure_de_celui_de_trajectoire(trajectoire, flux_trajectoire):
    """Le taux d'annuité de TRAJECTOiRE (``txAnnuite``) rapporte la somme des
    pensions de la retraite à celle des revenus de la carrière, en salaire
    moyen. La pension de départ des deux modèles est confrontée ailleurs
    (``test_trajectoire``) ; recalée sur celle de TRAJECTOiRE, celle du dépôt
    en garde l'allure : 0,88 à 1,05 fois son taux d'annuité.

    Ce qui reste : TRAJECTOiRE projette le salaire moyen à 1 % de croissance
    réelle, le dépôt à 0,7 % ; il projette ses paramètres depuis 2024, et
    revalorise la pension au mois, le dépôt à l'année, au niveau du 31
    décembre ; il sert la RAFP, que le dépôt sert à part."""
    for cle, lus in flux_trajectoire.items():
        if not cle.startswith(UN_SEUL_STATUT):
            continue
        ratio = (lus["recale"]["taux_annuite"]
                 / trajectoire["cas"][cle]["trajectoire"]["indicateurs"]["txAnnuite"])
        assert 0.88 <= ratio <= 1.05, (cle, ratio)


#: Les carrières du privé, non cadres, d'un seul statut.
PRIVE_NON_CADRE = ("cor_2_", "cor_2bis_", "rg_salaire_moyen", "rg_bas_salaire",
                   "rg_pere_trois_enfants", "rg_ne_en_octobre", "loi_2023_salaire_moyen")


def _taux_de_cotisation(indicateurs: dict) -> float:
    """Cotisations sur revenus, en salaire moyen : le taux d'annuité divisé
    par le taux de récupération."""
    return indicateurs["taux_annuite"] / indicateurs["taux_recuperation"]


def test_le_taux_de_cotisation_du_prive_est_celui_de_trajectoire(
        trajectoire, flux_trajectoire):
    """TRAJECTOiRE compte, comme le dépôt depuis le 9 octobre 2026, les
    contributions d'équilibre de l'Agirc-Arrco — l'ASF de 1984 au 31 mars
    2001, l'AGFF jusqu'en 2018, la CEG depuis 2019 —, que le compte
    notionnel ne porte pas, par un choix que les limites déclarent, mais que
    la paie supporte ; et, comme lui depuis le 1er janvier 2027, le taux
    contractuel moyen des entreprises à l'Arrco, 5,42 % jusqu'en 1993 quand le
    minimum est de 4 %. Le taux de cotisation du dépôt est le sien à un pour
    cent et demi près, et toujours un peu dessous, d'autant plus que la carrière
    est récente : TRAJECTOiRE garde 6,61 % depuis 2019, le dépôt le taux unique
    de 6,20 %. Au minimum, il était de 3 à 5 % sous le sien."""
    for cle, lus in flux_trajectoire.items():
        if not cle.startswith(PRIVE_NON_CADRE):
            continue
        indicateurs = trajectoire["cas"][cle]["trajectoire"]["indicateurs"]
        publie = indicateurs["txAnnuite"] / indicateurs["txRecuperation"]
        rapport = _taux_de_cotisation(lus["indicateurs"]) / publie
        assert 0.985 <= rapport <= 1.0, (cle, rapport)


#: Les fonctionnaires de l'État des cas types du COR et du témoin de Destinie.
ETAT = ("cor_5_", "cor_6_", "cor_7_", "fp_", "loi_2023_fp_etat")
REGIMES_ETAT = {"fonction_publique_etat", "fonction_publique_etat_civile",
                "fonction_publique_etat_militaire"}


def test_pour_l_etat_trajectoire_ne_compte_que_la_retenue_de_l_agent(
        trajectoire, flux_trajectoire):
    """TRAJECTOiRE ne compte, pour l'État, aucune contribution d'employeur
    (``fonctionsCalculsDivers.R``, l. 403-407), comme le COR, pour qui elle
    « ne reflète que le montant de la contribution qui permet de garantir en
    dernier ressort l'équilibre du régime ». Le dépôt en compte la part que
    la Cour des comptes rattache à la retraite de l'agent : son taux de
    cotisation est trois à six fois celui de TRAJECTOiRE. Réduit à la seule
    retenue les années à l'État, il est le sien à la RAFP près, que
    TRAJECTOiRE compte et que le dépôt sert à part."""
    for cle, lus in flux_trajectoire.items():
        if not cle.startswith(ETAT):
            continue
        indicateurs = trajectoire["cas"][cle]["trajectoire"]["indicateurs"]
        publie = indicateurs["txAnnuite"] / indicateurs["txRecuperation"]
        rapport = _taux_de_cotisation(lus["indicateurs"]) / publie
        assert 3.0 <= rapport <= 6.0, (cle, rapport)
        refait = _taux_de_cotisation(lus["retenue_de_l_etat"]) / publie
        assert 0.74 <= refait <= 0.97, (cle, refait)


# ---------------------------------------------------------------------------
# TRAJECTOiRE : le taux de remplacement net
# ---------------------------------------------------------------------------

#: La catégorie de CSG que TRAJECTOiRE donne à la pension de chaque cas, et le
#: taux de l'histoire des prélèvements qui lui répond.
CATEGORIES_CSG = {"Normal": "plein", "mediane": "median", "reduit": "reduit"}

#: Les caisses dont TRAJECTOiRE retient la cotisation maladie de la pension,
#: quelle que soit la catégorie de CSG (``calculePensionNette``).
CAISSES_MALADIE = ("Agirc-Arrco", "Arrco", "Agirc")

#: L'écart admis au taux de remplacement net en euros constants, et en salaire
#: moyen, que les séries de salaire moyen des deux modèles écartent encore.
TOLERANCE_REMPLACEMENT_NET = 0.015
TOLERANCE_REMPLACEMENT_NET_SMPT = 0.02

#: Les écarts déclarés au taux de remplacement net de TRAJECTOiRE, par cas
#: type, leur cause, et les bornes du rapport, dépôt sur TRAJECTOiRE.
ECARTS_REMPLACEMENT_NET = {
    "cor_8_": (
        "TRAJECTOiRE ne prélève au policier ni la retenue supplémentaire de 1 % de la "
        "bonification du cinquième (loi n° 57-444, article 3) ni la majoration de 1,2 "
        "point de l'indemnité de sujétions spéciales (article 6 bis), que le dépôt "
        "prélève depuis le 10 octobre 2026 (fiche indemnite_sujetions_speciales_police) : "
        "il multiplie son taux txISS par les autres primes et par la retenue ordinaire, "
        "« (remuneration + txISS*primes) * txCotFP_sal » ; son net est plus haut de "
        "2,2 % du traitement et de l'indemnité. L'indemnité compensatrice de la CSG, que "
        "TRAJECTOiRE ne porte pas, ramène les départs depuis 2019 d'un point vers lui",
        1.01, 1.03),
    "cor_9_": (
        "TRAJECTOiRE prélève la retenue de la prime spéciale de sujétion, ordinaire et "
        "supplémentaire, sur les autres primes de l'aide-soignante, « partIS*primes*"
        "(txCotFP_sal + txSurcotIS_sal) », quand son script des cas types range la prime "
        "avec le traitement, qui paie déjà la retenue ordinaire : son net est plus bas, "
        "d'autant plus que la part des primes croît. La retenue supplémentaire de 1,5 % "
        "de la prime, que le dépôt prélève depuis le 10 octobre 2026 (fiche "
        "prime_speciale_sujetion_aides_soignants), ne déplace le rapport que d'un "
        "millième. L'indemnité compensatrice de la CSG, que TRAJECTOiRE ne porte pas, "
        "l'en écarte d'un point de plus pour les départs depuis 2019", 0.93, 1.0),
}

#: Les cas dont TRAJECTOiRE lit le revenu de l'année d'avant le départ même
#: chômée : son taux en salaire moyen s'en écarte, non celui en euros
#: constants. Le dépôt lit la dernière année travaillée en entier.
SMPT_INCOMPARABLE = ("cor_3_",)


def _pension_nette_de_trajectoire(contenu: dict, historique) -> float:
    """La pension annuelle de TRAJECTOiRE au départ, RAFP comprise, nette des
    prélèvements de son année, la CSG de sa catégorie : l'histoire que l'IPP
    retrace (``prelevements_historiques.yaml``)."""
    pensions = historique.pensions
    liquidation = contenu["trajectoire"]["liquidation"]
    jour = dt.date.fromisoformat(liquidation["date"] + "-01")
    taux = CATEGORIES_CSG[liquidation["categorie_csg"]]
    caisses = contenu["trajectoire"]["caisses"]
    brute = 12.0 * sum(caisse["pension_mensuelle"] for caisse in caisses.values())
    maladie = 12.0 * sum(caisses[nom]["pension_mensuelle"] for nom in CAISSES_MALADIE
                         if nom in caisses)
    prelevement = (historique.taux_csg_pension(jour, taux) + pensions["crds"].valeur(jour)
                   + (pensions["casa"].valeur(jour) if taux != "reduit" else 0.0))
    return (brute * (1.0 - prelevement)
            - maladie * pensions["maladie_complementaires"].valeur(jour))


def test_le_remplacement_net_de_trajectoire_se_retrouve_aux_prelevements_de_l_annee(
        trajectoire, flux_trajectoire):
    """TRAJECTOiRE rapporte la pension nette du départ, RAFP comprise, au revenu
    net de l'année d'avant (``txRemplacementNet``, en euros constants ;
    ``txRemplacementNetSmpt``, en salaire moyen), chacun aux prélèvements de
    son année, la pension à ceux de sa catégorie de CSG. Sa pension, nette des
    mêmes prélèvements (l'histoire que l'IPP retrace,
    ``prelevements_historiques.yaml``), rapportée au revenu net que le dépôt
    tire de la même carrière (``remplacementNet`` du portage), retrouve son
    taux à 1,5 % près sur 65 des 75 cas du témoin, le revenu net sans la
    complémentaire santé obligatoire, que TRAJECTOiRE ne retire pas ; le policier et
    l'aide-soignante sont déclarés, dont TRAJECTOiRE prélève autrement les
    retenues de l'indemnité et de la prime. Jusqu'au 9 octobre 2026, les deux
    nets étaient aux taux de 2026, et les départs d'avant 2018 s'écartaient de
    1,2 à 3,7 %. Depuis le 10 octobre 2026, le revenu net du dépôt retire la
    RAFP, comme TRAJECTOiRE, ce qui rapproche les fonctionnaires de près d'un
    point, et compte l'indemnité compensatrice de la hausse de la CSG, que
    TRAJECTOiRE ne porte pas, ce qui les en éloigne d'autant pour les départs
    depuis 2019 : les deux se compensent, à 0,8 % près."""
    ecarts: dict[str, list[float]] = {prefixe: [] for prefixe in ECARTS_REMPLACEMENT_NET}
    concordants = 0
    for cle, lus in flux_trajectoire.items():
        remplacement = lus["remplacement_net"]
        indicateurs = trajectoire["cas"][cle]["trajectoire"]["indicateurs"]
        rapport = remplacement["constants"] / indicateurs["txRemplacementNet"]
        declare = next((prefixe for prefixe in ECARTS_REMPLACEMENT_NET
                        if cle.startswith(prefixe)), None)
        if declare is not None:
            _, bas, haut = ECARTS_REMPLACEMENT_NET[declare]
            assert bas <= rapport <= haut, (cle, rapport)
            ecarts[declare].append(rapport)
            continue
        concordants += 1
        assert rapport == pytest.approx(1.0, abs=TOLERANCE_REMPLACEMENT_NET), (cle, rapport)
        if not cle.startswith(SMPT_INCOMPARABLE):
            assert remplacement["salaire_moyen"] / indicateurs["txRemplacementNetSmpt"] == (
                pytest.approx(1.0, abs=TOLERANCE_REMPLACEMENT_NET_SMPT)), cle
    assert concordants == 65
    for prefixe, rapports in ecarts.items():
        assert abs(sum(rapports) / len(rapports) - 1.0) > TOLERANCE_REMPLACEMENT_NET, prefixe


# ---------------------------------------------------------------------------
# L'OCDE : le taux de remplacement et le patrimoine retraite
# ---------------------------------------------------------------------------


#: Les hypothèses macroéconomiques de l'OCDE, un jeu de projection du dépôt.
PROJECTION_OCDE = "ocde_2025"

#: Le sexe de chaque carrière, sous le nom que l'OCDE lui donne.
SEXES_OCDE = {"H": "hommes", "F": "femmes"}


@pytest.fixture(scope="module")
def simulateur_ocde() -> Simulateur:
    return Simulateur(Parametres(scenario_projection=PROJECTION_OCDE))


@pytest.fixture(scope="module")
def options_ocde(ocde, simulateur_ocde) -> dict[tuple[str, str], dict]:
    """Le salarié de l'OCDE : né en 2002, entré à 22 ans, toute sa carrière
    au même multiple du salaire moyen de l'OCDE, parti à l'âge qu'elle lui
    donne, et non cadre — l'Agirc-Arrco ne distingue plus depuis 2019. Les
    options de sa carrière, celles de ``carriere_simple`` et de son portage."""
    age = ocde["age_de_depart"]["futur"]["hommes"]
    salaire_moyen = ocde["salaire_moyen"] / simulateur_ocde.macro.salaire_moyen_niveau(2024)
    return {(sexe, multiple): {
                "annee_naissance": 2002, "sexe": sexe, "affiliation": "salarie_prive_non_cadre",
                "age_debut": 22, "age_liquidation": age,
                "niveau_salaire": float(multiple) * salaire_moyen, "profil_carriere": "plat"}
            for sexe in SEXES_OCDE for multiple in ("0.5", "1", "2")}


@pytest.fixture(scope="module")
def carrieres_ocde(options_ocde, simulateur_ocde) -> dict[tuple[str, str], object]:
    """Le salarié de l'OCDE, simulé par le moteur Python."""
    return {cle: simulateur_ocde.simuler(simulateur_ocde.carriere_simple(**options))
            for cle, options in options_ocde.items()}


@pytest.fixture(scope="module")
def ocde_au_portage(ocde, options_ocde, portage) -> dict[tuple[str, str], dict]:
    """Le salarié de l'OCDE simulé par le portage sous les mêmes hypothèses, et
    ce que le flux de son scénario 1 donne (``ocde`` du programme) : son taux
    de remplacement brut et son patrimoine retraite ; sous l'impôt au barème
    projeté sur le salaire moyen, son dernier revenu, brut, net et après
    impôt, la part de sa pension que retiennent les prélèvements et le revenu
    imposable du départ, l'impôt d'une année entière de la pension brute que
    l'OCDE publie, son patrimoine après impôt et son taux de remplacement
    après impôt."""
    lus = _au_portage(ocde={
        "projection": PROJECTION_OCDE, "indexation": "salaire_moyen",
        "cas": [{"cle": f"{sexe}|{multiple}", "options": options,
                 "taux_brut": ocde["taux_remplacement_brut"][SEXES_OCDE[sexe]][multiple] / 100.0}
                for (sexe, multiple), options in options_ocde.items()]})["ocde"]
    return {(sexe, multiple): lus[f"{sexe}|{multiple}"] for sexe, multiple in options_ocde}


def test_le_salarie_de_l_ocde_part_au_taux_plein_a_l_age_qu_elle_lui_donne(ocde, simulateur_ocde):
    """Entré à 22 ans en 2024, il atteint les 172 trimestres à 65 ans : l'âge
    que l'OCDE écrit (``FRPLF22``), et celui où le pilote du dépôt le fait
    partir au taux plein."""
    cas = CasType(code="ocde", libelle="Salarié de l'OCDE", affiliation="salarie_prive_non_cadre",
                  age_debut=22, age_liquidation=64, niveau_salaire=1.0, profil_carriere="plat")
    departs, refus = departs_au_portage(simulateur_ocde, {"ocde": (cas, 2002)})
    assert not refus
    assert departs["ocde"][0] == ocde["age_de_depart"]["futur"]["hommes"]


def _part_complementaire(comparaison) -> float:
    return sum(p.montant for p in comparaison.actuel.pensions_par_regime
               if p.regime.startswith(("agirc", "arrco"))) / comparaison.dernier_revenu_annualise


def test_le_taux_de_remplacement_brut_de_l_ocde_se_retrouve_a_l_agirc_arrco_pres(
        ocde, carrieres_ocde):
    """Au salaire moyen, le régime général du dépôt sert 42,7 % du dernier
    salaire : la moitié d'un salaire annuel moyen revalorisé sur les prix,
    quand les salaires réels montent de 1,25 % par an. L'écart à l'OCDE —
    2,7 points au salaire moyen, 4,9 à deux fois — est celui de
    l'Agirc-Arrco : il est, aux deux niveaux, le même quart de la pension
    complémentaire du dépôt, dont la valeur de service suit la convention du
    COR — le salaire moyen moins 1,16 point jusqu'en 2037, moins 0,86 ensuite
    — sous la valeur d'achat. À la moitié du salaire moyen, le minimum
    contributif, indexé sur le SMIC depuis 2023, relève le dépôt d'un point
    au-dessus de l'OCDE, dont le taux est celui du salaire moyen."""
    publies = ocde["taux_remplacement_brut"]["hommes"]
    facteurs = {}
    for multiple in ("0.5", "1", "2"):
        comparaison = carrieres_ocde[("H", multiple)]
        taux = 100.0 * comparaison.taux_remplacement_actuel
        assert abs(taux - publies[multiple]) <= 5.5, (multiple, taux, publies[multiple])
        if multiple != "0.5":
            facteurs[multiple] = ((publies[multiple] - taux) / 100.0
                                  / _part_complementaire(comparaison))
    assert 0.15 <= facteurs["1"] <= 0.35
    assert facteurs["2"] == pytest.approx(facteurs["1"], abs=0.05)
    assert 100.0 * carrieres_ocde[("H", "0.5")].taux_remplacement_actuel > publies["0.5"]


def test_le_patrimoine_retraite_de_l_ocde_se_retrouve_a_la_mortalite_pres(ocde, ocde_au_portage):
    """Le patrimoine retraite est le taux de remplacement multiplié par la
    valeur d'un euro de rente : celle-ci, à 1,5 % réel sur la survie de
    génération, est celle de l'OCDE à 3 % près pour les hommes. Pour les
    femmes, la mortalité de l'ONU que l'OCDE retient les fait vivre plus
    longtemps que celle de l'INSEE que le dépôt suit : leur rente vaut 3 à
    8 % de moins au dépôt."""
    for sexe, qui, bas, haut in (("H", "hommes", -0.03, 0.03),
                                 ("F", "femmes", -0.08, -0.03)):
        for multiple in ("0.5", "1"):
            lus = ocde_au_portage[(sexe, multiple)]
            rente = lus["patrimoine"] / lus["taux_remplacement_actuel"]
            rente_publiee = (ocde["patrimoine_brut"][qui][multiple]
                             / (ocde["taux_remplacement_brut"][qui][multiple] / 100.0))
            ecart = rente / rente_publiee - 1.0
            assert bas <= ecart <= haut, (sexe, multiple, ecart)


#: L'écart admis au taux net de l'OCDE, en points, quand le dépôt fait passer
#: sa pension brute par ses prélèvements et son impôt.
TOLERANCE_REMPLACEMENT_APRES_IMPOT = 0.5


def test_le_taux_net_de_l_ocde_se_retrouve_de_sa_pension_brute(ocde, ocde_au_portage):
    """Le taux net de l'OCDE est sa pension brute, nette des prélèvements et
    de l'impôt sur le revenu d'une personne seule, sur le dernier salaire, net
    des siens. Le dépôt fait passer la pension brute de l'OCDE — son taux brut
    fois le dernier revenu — par ses prélèvements et son impôt d'une année
    entière, au barème projeté sur le salaire moyen, l'OCDE tenant le système
    constant (``remplacementApresImpot`` du portage) : il retrouve son taux
    net à 0,4 point près au salaire moyen et à deux fois. À la moitié du
    salaire moyen, ni la pension ni le salaire ne paient d'impôt, et le dépôt
    est 1,2 point sous l'OCDE : la pension y perd la CSG au taux plein, quand
    le revenu fiscal d'un tel retraité ouvrirait un taux moindre ou nul
    (action 138, étape 2). Le salaire net s'y prend sans la complémentaire
    santé obligatoire, que l'OCDE ne retire pas."""
    bruts, nets = (ocde[cle]["hommes"] for cle in ("taux_remplacement_brut",
                                                    "taux_remplacement_net"))
    for multiple in ("0.5", "1", "2"):
        lus = ocde_au_portage[("H", multiple)]
        brute = bruts[multiple] / 100.0 * lus["dernier_revenu"]
        nette = brute * lus["retenu"]
        impot = lus["impot_de_la_pension_brute"]
        taux = 100.0 * (nette - impot) / lus["dernier_revenu_apres_impot"]
        if multiple == "0.5":
            assert impot == 0.0
            assert lus["dernier_revenu_apres_impot"] == pytest.approx(lus["dernier_revenu_net"])
            assert -2.0 <= taux - nets[multiple] <= -TOLERANCE_REMPLACEMENT_APRES_IMPOT, taux
        else:
            assert impot > 0.0
            assert taux == pytest.approx(nets[multiple], abs=TOLERANCE_REMPLACEMENT_APRES_IMPOT)


def test_la_rente_nette_de_l_ocde_suit_sa_rente_brute_comme_celle_du_depot(
        ocde, ocde_au_portage):
    """Le patrimoine net de l'OCDE, en années de salaire net, est son taux net
    multiplié par la valeur d'un euro de rente nette : celle d'un euro de
    rente brute, à 0,6 % près, l'arrondi de ses patrimoines au dixième. Celle
    du dépôt — son patrimoine après impôt, en années de dernier revenu après
    impôt, sur son taux de remplacement après impôt — est la rente brute à la
    moitié du salaire moyen, où la pension ne paie pas d'impôt, et 1,2 % de
    plus au salaire moyen : la pension, menée sur les prix, descend au fil de
    la retraite sous un barème mené sur le salaire moyen, et paie de moins en
    moins d'impôt. L'écart des deux rentes nettes est donc celui des deux
    rentes brutes, la mortalité, à 1,5 % près."""
    for sexe, qui in (("H", "hommes"), ("F", "femmes")):
        for multiple in ("0.5", "1"):
            lus = ocde_au_portage[(sexe, multiple)]
            patrimoine = (lus["patrimoine_apres_impot"]
                          * lus["dernier_revenu"] / lus["dernier_revenu_apres_impot"])
            nette = patrimoine / lus["remplacement_apres_impot"]
            brute = lus["patrimoine"] / lus["taux_remplacement_actuel"]
            publiees = {nature: ocde[f"patrimoine_{nature}"][qui][multiple]
                        / (ocde[f"taux_remplacement_{nature}"][qui][multiple] / 100.0)
                        for nature in ("brut", "net")}
            assert abs(publiees["net"] / publiees["brut"] - 1.0) <= 0.006, (sexe, multiple)
            if multiple == "0.5":
                assert nette == pytest.approx(brute, rel=1e-9), sexe
            ecart = nette / publiees["net"] - brute / publiees["brut"]
            assert -0.01 <= ecart <= 0.015, (sexe, multiple, ecart)


# ---------------------------------------------------------------------------
# L'ETK : l'âge cible de chaque génération
# ---------------------------------------------------------------------------

#: Le mémo de l'ETK du 26 octobre 2023 sur le coefficient d'espérance de vie
#: de 2024 (``eak2024.pdf``, p. 2 et 3, lu le 10 octobre 2026) : les valeurs en
#: capital d'une pension à 62 ans en 2009 et en 2024, le coefficient de la
#: génération 1962, son âge minimal et son âge cible.
ETK_GENERATION_1962 = {"eal_2009": 16.778288, "eal_2024": 17.718722,
                       "coefficient": 0.94692, "age_minimal": 65.0, "age_cible": 66.25}

#: La majoration pour report, par mois, comptée depuis l'âge minimal de la
#: génération : etk.fi, « Vanhuuseläke », « Lykkäyskorotus on 0,4 %
#: kuukautta kohti », lu le 10 octobre 2026.
MAJORATION_ETK = 0.004


#: Les mois de report où l'âge cible se cherche : de l'âge minimal au report
#: le plus long que le portage cherche (``REPORT_MAXIMAL``, ``cycle-de-vie.js``).
MOIS_DE_REPORT = range(601)


def _majoration_finlandaise(mois: int) -> float:
    return 1.0 + MAJORATION_ETK * mois


def _majorations_finlandaises() -> list[float]:
    """La majoration finlandaise de chaque mois de report, que l'âge cible du
    portage lit mois par mois."""
    return [_majoration_finlandaise(mois) for mois in MOIS_DE_REPORT]


def test_l_age_cible_de_l_etk_se_retrouve_sur_son_memo(portage):
    """L'âge cible (« tavoite-eläkeikä ») est le premier mois où la majoration
    pour report, comptée depuis l'âge minimal, est « au moins aussi grande »
    que ce que le coefficient retire. La génération 1962, d'âge minimal 65
    ans, doit reporter de quinze mois : son âge cible est 66 ans et 3 mois.
    Une génération que le coefficient ne réduit pas part à son âge minimal."""
    memo = ETK_GENERATION_1962
    coefficient = round(memo["eal_2009"] / memo["eal_2024"], 5)
    assert coefficient == memo["coefficient"]
    majorations = _majorations_finlandaises()
    ages = _au_portage(ages_cibles={"cas": [
        {"cle": "1962", "coefficient": coefficient, "majorations": majorations,
         "age_minimal": memo["age_minimal"]},
        {"cle": "sans_reduction", "coefficient": 1.0, "majorations": majorations,
         "age_minimal": 65.0},
    ]})["ages_cibles"]
    assert ages["1962"] == memo["age_cible"]
    assert coefficient * _majoration_finlandaise(14) < 1.0 <= coefficient * _majoration_finlandaise(15)
    assert ages["sans_reduction"] == 65.0


def test_sous_le_compte_le_critere_de_l_etk_est_l_egalite_des_diviseurs(portage):
    """Transposé au compte, le coefficient est le rapport du diviseur de la
    référence à celui de la génération au même âge, et la majoration pour
    report, ce dont le diviseur baisse quand l'âge monte : actuarielle, 0,30 %
    par mois à 64 ans pour la génération 1962 et 0,29 % pour 2000, contre
    0,4 % fixés en Finlande. Le premier mois où elle compense le coefficient
    est l'âge d'équilibre au mois. La génération 1963 y reporte de deux mois,
    sur une référence de 2026 et non de 2009 ; sous la majoration finlandaise,
    plus généreuse, la génération 2000 partirait à 67 ans, et non à 67 ans et
    11 mois. Refaits hors du moteur sur la table commune de l'INSEE : 64,1 ans
    pour 1963, 67,9 ans pour 2000."""
    ages = {"64": 64.0, "64+1": 64.0 + 1 / 12}
    lus = _au_portage(
        diviseurs={"cas": [{"cle": f"{generation}|{nom}", "generation": generation, "age": age}
                           for generation in (1962, 2000) for nom, age in ages.items()]},
        equilibres={"generations": [1963, 1970, 1980, 2000], "age_minimal": 64.0,
                    "majorations": _majorations_finlandaises()})
    for generation in (1962, 2000):
        mensuelle = (lus["diviseurs"][f"{generation}|64"]
                     / lus["diviseurs"][f"{generation}|64+1"] - 1.0)
        assert 0.0028 <= mensuelle <= 0.0031, (generation, mensuelle)
    for generation in (1963, 1970, 1980, 2000):
        equilibre = lus["equilibres"][str(generation)]
        assert equilibre["age_cible_des_diviseurs"] == equilibre["au_mois"], generation
    assert lus["equilibres"]["1963"]["au_mois"] == 64.0 + 2 / 12
    equilibre = lus["equilibres"]["2000"]
    assert equilibre["au_mois"] == 64.0 + 47 / 12
    assert equilibre["age_cible_des_majorations"] == 67.0


# ---------------------------------------------------------------------------
# Le simulateur du COR : la part de la vie passée en retraite
# ---------------------------------------------------------------------------

#: Le simulateur du COR réécrit par B. Scherrer et M. Baudin, au commit
#: ``f3c2d92`` (``doc/pilotage-vie-en-retraite.ipynb`` et
#: ``retraites/fileProjection.json``, lus le 10 octobre 2026) : l'année ;
#: l'âge effectif moyen de départ que le COR de juin 2019 projetait ; la
#: génération qui part cette année-là à cet âge, ``round(année + 0,5 − âge)`` ;
#: son espérance de vie à 60 ans, du COR de juin 2019 ; la part de la vie
#: passée en retraite qu'il en tire, 29,05 % et 32,25 %.
SIMULATEUR_DU_COR = {
    2020: (62.165131135, 1958, 27.617116506, 0.2904910180336402),
    2070: (63.913405939, 2007, 34.331382642, 0.3224587178843781),
}

#: L'âge qui tiendrait en 2070 la part de 2020, par sa méthode
#: (``SimulateurRetraites.calculeAge``) et sur ses espérances de vie : celui
#: de la génération 2004, qu'il lit « proche de 66 ans » sur sa figure ; et
#: l'espérance de vie à 60 ans de cette génération dans son fichier.
SIMULATEUR_DU_COR_2070 = (2004, 34.008010774)

#: L'écart de ses espérances de vie à 60 ans à celles du dépôt, en années, et
#: l'écart de la part de vie qui s'ensuit, dépôt moins simulateur, par année.
#: Une seule cause : les siennes sont celles du COR de juin 2019, celles du
#: dépôt sont celles de l'INSEE de 2026, que le COR de juin 2026 emploie
#: (figure 3.6 : le test suivant).
ECARTS_SIMULATEUR_DU_COR = {2020: ((1.0, 1.4), (-0.012, -0.008)),
                            2070: ((3.0, 3.4), (-0.027, -0.021))}


def _generations_qui_partent(annee: int) -> range:
    """Les générations où :func:`_age_qui_tient` cherche celle qui part en ``annee``."""
    return range(annee - 75, annee - 50)


def _age_qui_tient(ages_de_deces: dict[str, float], annee: int, part: float) -> float:
    """L'âge auquel partir l'année ``annee`` pour passer en retraite la part
    ``part`` de sa vie, par la méthode du simulateur du COR : la génération est
    celle qui part cette année-là à cet âge, d'où un point fixe.
    ``ages_de_deces`` : l'âge de décès des cas types du COR de chaque
    génération, sous son nom (``ages_de_deces_cor`` du programme)."""
    for generation in _generations_qui_partent(annee):
        age = (1.0 - part) * ages_de_deces[str(generation)]
        if round(annee + 0.5 - age) == generation:
            return age
    raise AssertionError(f"pas d'âge qui tienne {part} en {annee}")


def test_la_part_de_vie_du_simulateur_du_cor_se_retrouve_a_ses_esperances_de_vie_pres(
        portage):
    """Sa part de vie est celle du dépôt sous la convention du COR,
    (60 + e60 − âge) / (60 + e60) : sur ses espérances de vie, la formule rend
    ses 29,05 % de 2020 et 32,25 % de 2070. Sur les tables du dépôt, les mêmes
    départs passent en retraite 28,1 % et 29,9 % de leur vie : ses
    espérances de vie à 60 ans dépassent celles du dépôt de 1,2 an pour la
    génération 1958, de 3,2 ans pour la génération 2007."""
    lus = _au_portage(
        ages_de_deces_cor={"generations": [generation
                                           for _, generation, _, _ in SIMULATEUR_DU_COR.values()]},
        parts_de_vie={"cor": True, "cas": [
            {"cle": str(annee), "age": age, "debut": generation + age}
            for annee, (age, generation, _, _) in SIMULATEUR_DU_COR.items()]})
    for annee, (age, generation, esperance, part) in SIMULATEUR_DU_COR.items():
        assert round(annee + 0.5 - age) == generation
        assert (60.0 + esperance - age) / (60.0 + esperance) == pytest.approx(part, abs=1e-12)
        e60 = lus["ages_de_deces_cor"][str(generation)] - 60.0
        depot = lus["parts_de_vie"][str(annee)]
        assert depot == pytest.approx((60.0 + e60 - age) / (60.0 + e60), abs=1e-12)
        (bas_e60, haut_e60), (bas, haut) = ECARTS_SIMULATEUR_DU_COR[annee]
        assert bas_e60 <= esperance - e60 <= haut_e60, (annee, esperance - e60)
        assert bas <= depot - part <= haut, (annee, depot - part)


def test_l_age_qui_tient_la_part_de_2020_monte_moins_sur_les_tables_du_depot(portage):
    """Par la méthode du simulateur, l'âge qui tiendrait en 2070 la part de
    2020 est 66,7 ans sur ses espérances de vie. Sur celles du dépôt, il est
    65,4 ans, pour tenir la part de 2020 du dépôt, 28,09 % ; 64,6 ans pour
    tenir la sienne. Ses espérances de vie à 60 ans gagnent 6,4 ans de la
    génération 1958 à la génération 2004, celles du dépôt 4,5 ans de 1958 à
    2005."""
    generation, esperance = SIMULATEUR_DU_COR_2070
    age_2020, generation_2020, esperance_2020, part_2020 = SIMULATEUR_DU_COR[2020]
    sien = (1.0 - part_2020) * (60.0 + esperance)
    assert round(2070 + 0.5 - sien) == generation
    assert sien == pytest.approx(66.70, abs=0.005)
    lus = _au_portage(
        ages_de_deces_cor={"generations": sorted({*_generations_qui_partent(2070), 1958, 2005})},
        parts_de_vie={"cor": True, "cas": [
            {"cle": "2020", "age": age_2020, "debut": generation_2020 + age_2020}]})
    ages_de_deces = lus["ages_de_deces_cor"]
    part_du_depot = lus["parts_de_vie"]["2020"]
    assert part_du_depot == pytest.approx(0.2809, abs=0.0005)
    assert _age_qui_tient(ages_de_deces, 2070, part_du_depot) == pytest.approx(65.41, abs=0.05)
    assert _age_qui_tient(ages_de_deces, 2070, part_2020) == pytest.approx(64.59, abs=0.05)
    assert esperance - esperance_2020 == pytest.approx(6.39, abs=0.01)
    assert ages_de_deces["2005"] - ages_de_deces["1958"] == pytest.approx(4.51, abs=0.1)


def test_la_part_de_vie_de_chaque_generation_est_celle_du_cor_de_2026(cor, portage):
    """Le COR de juin 2026 publie, génération par génération, la durée de la
    retraite et sa part dans la vie (figure 3.6), à l'âge moyen de départ
    qu'il projette, 60 + e60 − durée. À cet âge, la part de vie du dépôt, sous
    la convention du COR, est la sienne à 0,1 point près, de la génération
    1940 à la génération 2000 : leurs espérances de vie sont les mêmes, ce que
    celles du simulateur, du COR de 2019, ne sont plus."""
    duree = cor["duree_retraite"]
    cas = []
    for generation in range(1940, 2001):
        cle = str(generation)
        age = 60.0 + duree["esperance_60"]["ensemble"][cle] - duree["annees"][cle]
        cas.append({"cle": cle, "age": age, "debut": generation + age})
    parts = _au_portage(parts_de_vie={"cor": True, "cas": cas})["parts_de_vie"]
    for generation in range(1940, 2001):
        cle = str(generation)
        assert parts[cle] == pytest.approx(duree["part_de_vie"][cle], abs=0.001), generation


# ---------------------------------------------------------------------------
# Le bilan d'une vie : ce qu'on y gagne, et ce qu'on y cotise pour la retraite
# ---------------------------------------------------------------------------

#: La place du salaire dans l'échelle, sous le plafond de la Sécurité sociale
#: chaque année : toutes les cotisations portent alors sur tout le salaire.
SOUS_LE_PLAFOND = 0.6

#: L'année où l'Agirc et l'Arrco, réunies, n'ont plus qu'un taux pour toutes les
#: entreprises : le COR y trace comme un minimum celui que la loi donne à tous.
TAUX_UNIQUE_DEPUIS = 2019

#: Ce que la loi retient de 2019 à 2025 du salaire d'un non-cadre sous le
#: plafond : la vieillesse, 6,90 % plafonnés et 0,40 % de tout le salaire (code
#: de la sécurité sociale, D. 242-4) ; l'Agirc-Arrco, 3,15 %, et la contribution
#: d'équilibre général, 0,86 % (accord du 17 novembre 2017) ; la CSG, 9,2 %, et
#: la CRDS, 0,5 %, sur 98,25 % du salaire (L. 136-1-1, III, et L. 136-8). Ni
#: maladie ni chômage, que le salarié ne paie plus depuis 2018.
RETENUES_DU_SALARIE = 0.0690 + 0.0040 + 0.0315 + 0.0086 + (0.092 + 0.005) * 0.9825

#: Ce que la loi retient d'une pension au taux plein : la CSG, 8,3 %
#: (L. 136-8), la CRDS, 0,5 %, et la contribution additionnelle de solidarité
#: pour l'autonomie, 0,3 % (L. 137-41) ; la maladie, 1 %, sur la seule
#: complémentaire (D. 242-8).
RETENUES_DU_RETRAITE = (0.083 + 0.005 + 0.003, 0.083 + 0.005 + 0.003 + 0.010)


def _carriere_sous_le_plafond(debut: int, naissance: int = 1959) -> dict:
    """Un non-cadre né le 1er janvier, payé 60 % du salaire moyen de ses
    ``debut`` ans au 31 décembre de ses 66 ans : des années entières."""
    return {"annee_naissance": naissance, "jour_naissance": 1, "sexe": "H",
            "affiliation": "salarie_prive_non_cadre", "age_debut": debut,
            "age_liquidation": 67, "niveau_salaire": SOUS_LE_PLAFOND,
            "profil_carriere": "plat"}


@pytest.fixture(scope="module")
def bilans(portage) -> dict[str, dict]:
    """Le bilan d'une vie des carrières que ce chapitre confronte."""
    cas = [{"cle": "1990-2025", "options": _carriere_sous_le_plafond(31)},
           {"cle": "2019-2025", "options": _carriere_sous_le_plafond(60)}]
    for generation in (1960, 1965, 1980):
        for sexe in ("H", "F"):
            cas.append({"cle": f"{generation}{sexe}", "pension": 0.5, "options": {
                **_carriere_sous_le_plafond(20, generation), "sexe": sexe,
                "age_liquidation": 60}})
    return _au_portage(bilans={"cas": cas})["bilans"]


@pytest.mark.exterieure("COR, rapport annuel de juin 2026, figure 3.1")
def test_les_cotisations_du_bilan_sont_celles_que_publie_le_cor(bilans):
    """Trente-six ans de salaire sous le plafond, de 1990 à 2025 : les
    cotisations du bilan, parts du salarié et de l'employeur, rapportées aux
    salaires, sont la moyenne des taux que le COR publie pour un non-cadre
    (rapport de juin 2026, figure 3.1), à 1 % près. Il compte comme le dépôt
    les contributions d'équilibre ; l'écart est celui de l'Arrco d'avant 1996,
    que le dépôt lit chez TRAJECTOiRE un peu sous le taux moyen du COR."""
    publies = _temoin("cor_taux_cotisation.json")
    taux = [publies["moyen" if annee < TAUX_UNIQUE_DEPUIS else "minimum"][str(annee)]
            for annee in range(1990, 2026)]
    bilan = bilans["1990-2025"]
    assert bilan["salaires_bruts"] == pytest.approx(36 * SOUS_LE_PLAFOND, rel=1e-9)
    assert bilan["cotisations_retraite"] == pytest.approx(SOUS_LE_PLAFOND * sum(taux), rel=0.01)


def test_le_salaire_net_du_bilan_est_celui_que_la_loi_laisse(bilans):
    """Sept ans de salaire sous le plafond, de 2019 à 2025, aux mêmes taux du
    salarié : le net du bilan est le brut moins ce que la loi retient, au
    dix-millième près."""
    bilan = bilans["2019-2025"]
    assert bilan["salaires_bruts"] == pytest.approx(7 * SOUS_LE_PLAFOND, rel=1e-9)
    assert bilan["salaires_nets"] == pytest.approx(
        7 * SOUS_LE_PLAFOND * (1.0 - RETENUES_DU_SALARIE), rel=1e-4)


@pytest.mark.exterieure("COR, rapport annuel de juin 2026, figure 3.6")
def test_la_retraite_du_bilan_court_l_esperance_de_vie_que_publie_le_cor(cor, bilans):
    """Une pension d'un demi-salaire moyen chaque année depuis 60 ans : le
    bilan la sert l'espérance de vie à 60 ans de la génération et du sexe, celle
    du rapport de juin 2026 à 0,03 an près, et n'en garde que le net, ce que la
    loi retient d'une pension au taux plein, avec ou sans la maladie de la
    complémentaire."""
    sans_maladie, avec_maladie = RETENUES_DU_RETRAITE
    for generation in (1960, 1965, 1980):
        for sexe, nom in (("H", "hommes"), ("F", "femmes")):
            bilan = bilans[f"{generation}{sexe}"]
            publiee = cor["duree_retraite"]["esperance_60"][nom][str(generation)]
            assert bilan["duree_retraite"] == pytest.approx(publiee, abs=0.03), generation
            par_an = bilan["retraite_nette"] / bilan["duree_retraite"]
            assert 0.5 * (1.0 - avec_maladie) < par_an < 0.5 * (1.0 - sans_maladie), generation
