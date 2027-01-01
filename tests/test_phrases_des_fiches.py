"""Ce que les fiches de « Les régimes de retraite » disent, contre leur source.

L'évaluation du 22 décembre 2026 (action 193) a relevé des phrases fausses :
une réserve jamais relevée s'affichait « Aucune réserve », la CARPV passait
pour la plus petite des sections, des conjoints survivants pour des
retraités. Chaque valeur attendue ci-dessous vient du rapport ou du texte
que le test nomme.
"""

from __future__ import annotations

import html
import re
from pathlib import Path

import pytest

from retraite_notionnelle.donnees.caisses_du_site import bulles, caisses_de_la_page, lire
from retraite_notionnelle.web.site import disponible, rendre

DONNEES = Path(__file__).resolve().parents[1] / "data"
SECTIONS = [c for c in caisses_de_la_page(DONNEES) if c.suivi == "cnavpl"]
pytestmark = pytest.mark.skipif(not disponible(), reason="node absent")


@pytest.fixture(scope="module")
def caisses() -> dict:
    return lire(DONNEES)


@pytest.fixture(scope="module")
def corps() -> str:
    return rendre("/regimes")[1]


def _net(code: str) -> str:
    texte = html.unescape(re.sub(r"<[^>]+>", " ", code))
    return re.sub(r"\s+", " ", texte.replace("\u00a0", " ").replace("\u202f", " ")).strip()


@pytest.fixture(scope="module")
def fiches(corps) -> dict[str, str]:
    """Le texte de chaque fiche, tel qu'on le lit."""
    lues = {}
    for ident in bulles(DONNEES):
        debut = corps.index(f'id="caisse-{ident}"')
        lues[ident] = _net(corps[debut:corps.index('class="caisse-textes"', debut)])
    return lues


# -- Les réserves --------------------------------------------------------------


def test_une_reserve_absente_des_donnees_n_est_jamais_aucune(caisses, fiches):
    """Le tableau 2.3 du COR (juin 2026) compte zéro à la CNRACL, et à elle
    seule : elle seule peut dire « Aucune réserve »."""
    for ident, fiche in fiches.items():
        reserves = caisses[ident]["reserves"]
        nulle = reserves is not None and reserves["montant_md"] == 0
        assert ("Aucune réserve" in fiche) == nulle, ident
        assert "Aucune de réserves" not in fiche, ident
    assert "Aucune réserve fin 2025." in fiches["cnracl"]


def test_une_reserve_que_personne_n_a_relevee_se_dit_pas_encore_relevee(caisses, fiches):
    textes = bulles(DONNEES)
    for ident, fiche in fiches.items():
        if caisses[ident]["reserves"] or "reserves" in textes[ident]:
            continue
        if caisses[ident]["source"] == "COR":
            assert "Le COR ne lui compte pas de réserves fin 2025" in fiche, ident
        else:
            assert "réserves ne sont pas encore relevées" in fiche, ident


def test_la_rafp_a_53_6_milliards_places(caisses, fiches):
    # Rapport 2025 de l'ERAFP, p. 4 ; COR, juin 2026, tableau 2.4.
    assert caisses["rafp"]["reserves"] == {"montant_md": 53.6, "mois": None}
    assert "53,6 milliards d'euros de réserves fin 2025" in fiches["rafp"]


# -- Qui compte-t-on ? ---------------------------------------------------------


def test_la_rafp_ne_montre_pas_de_rapport_entre_agents_et_rentes(fiches):
    """Le COR (fiche RAFP de juin 2024, notes 7 et 10) compte d'un côté qui a
    cotisé au moins une fois, de l'autre les rentes et les capitaux de
    l'année : 7,5 n'est pas un nombre de cotisants par retraité."""
    assert "7,5" not in fiches["rafp"]
    assert "pour un retraité" not in fiches["rafp"]
    # ERAFP, rapport 2025.
    assert "4,4 millions" in fiches["rafp"] and "659 774 rentes" in fiches["rafp"]


def test_les_fonctionnaires_de_l_etat_se_comptent_sans_double_compte(caisses):
    # DREES, fin 2024 : 1 641 380 civils et 376 810 militaires, moins les 24 411
    # qui touchent les deux pensions (COR, juin 2024, feuille FPE).
    assert caisses["fpe"]["retraites"] == 1_641_380 + 376_810 - 24_411


@pytest.mark.parametrize("ident,mot", [
    # Les réversions sont comprises : Commission des comptes, CLR, CSSM.
    ("opera_de_paris", "1 959 bénéficiaires"),
    ("comedie_francaise", "448 bénéficiaires"), ("seita", "6 131 bénéficiaires"),
    ("fonctionnaires_pacifique", "6 051 bénéficiaires"),
    ("cssm_mayotte", "3 579 bénéficiaires"),
    # La CPS ne dit pas si les pensions du milieu rural sont toutes propres.
    ("polynesie_milieu_rural", "6 596 bénéficiaires"),
    # « Pensionnés » au PAP, « allocataires » à celui du compte « Pensions »,
    # « pensions » au rapport de la Caisse des dépôts, « emplois déclarés » à
    # celui de l'IEOM.
    ("gerants_debits_tabac", "38 428 pensionnés"),
    ("cese_membres", "865 pensionnés"),
    ("ortf", "12 allocataires"),
    ("canssm_personnel", "568 pensions"),
    ("wallis_et_futuna", "2 395 emplois déclarés"),
])
def test_la_fiche_nomme_ceux_que_son_rapport_compte(fiches, ident, mot):
    fiche = fiches[ident]
    assert mot in fiche
    if ident != "wallis_et_futuna":
        qui_paie = fiche[fiche.index("Qui paie pour qui"):fiche.index("Comment on gagne")]
        assert "retraité" not in qui_paie, qui_paie


def test_l_asv_compte_ses_medecins_et_ses_conjoints_a_part(caisses, fiches):
    # CARMF, rapport d'activité 2025, au 1er juillet : 90 261 + 34 461 médecins
    # conventionnés, 94 862 retraités, 23 015 conjoints survivants.
    asv = caisses["asv_conventionnes"]
    assert (asv["annee"], asv["cotisants"], asv["retraites"], asv["reversions"]) == (
        2025, 90_261 + 34_461, 94_862, 23_015)
    assert asv["demographie"]["retraites"] == [83_840, 87_859, 91_553, 94_862]
    assert "94 862 retraités" in fiches["asv_conventionnes"]
    assert "23 015 conjoints survivants" in fiches["asv_conventionnes"]


def test_les_complementaires_de_liberaux_disent_que_leurs_effectifs_sont_ceux_de_la_base(fiches):
    for section in SECTIONS:
        fiche = fiches[section.ident]
        # Quatre caisses publient ceux de leur complémentaire.
        assert ("au régime de base" in fiche[:fiche.index("Comment on gagne")]) \
            == (section.ident not in ("carmf", "cavec", "cavamac", "carpv")), section.ident


def test_un_superlatif_se_verifie_aux_effectifs(caisses):
    """« La plus petite », « la plus nombreuse » : seules les dix sections de
    libéraux s'en disent, et leurs cotisants (recueil 2025 de la CNAVPL, p. 33)
    le prouvent. Un superlatif ailleurs s'ajoute ici avec sa preuve."""
    sections = {s.ident: caisses[s.ident]["cotisants"] for s in SECTIONS}
    preuves = {"la plus petite": min(sections, key=sections.get),
               "la plus nombreuse": max(sections, key=sections.get)}
    assert preuves == {"la plus petite": "cavom", "la plus nombreuse": "carpimko"}
    for ident, bulle in bulles(DONNEES).items():
        texte = str({k: v for k, v in bulle.items() if k != "textes"}).lower()
        for superlatif, seule in preuves.items():
            if superlatif in texte:
                assert ident == seule, (ident, superlatif)
    # Avec les micro-entrepreneurs, la Cipav passe devant (352 555).
    assert "hors micro-entrepreneurs" in bulles(DONNEES)["carpimko"]["fait"]


# -- D'où vient l'argent ---------------------------------------------------------


def test_chaque_billet_porte_son_annee_et_dit_quand_il_ne_tombe_pas_juste(caisses, fiches):
    for ident, c in caisses.items():
        if not c["financement"]:
            continue
        assert "sur 100 € en 2023" in fiches[ident], ident
        arrondi = sum(int(p * 100 + 0.5) for p in c["financement"].values())
        assert (f"font {arrondi} €" in fiches[ident]) == (arrondi != 100), ident
    # Classeur du COR : l'Ircantec à 95,7 %, les marins à 101,2 %.
    assert "font 96 €" in fiches["ircantec"] and "font 101 €" in fiches["enim"]


@pytest.mark.parametrize("ident", ["sncf", "ratp", "mines", "seita"])
def test_depuis_2025_la_cnav_equilibre_les_regimes_fermes(fiches, ident):
    """Commission des comptes, octobre 2026, p. 226 et 227 : la subvention de
    l'État tombe à zéro en 2025, la Cnav équilibre et l'État la rembourse."""
    assert "Depuis 2025" in fiches[ident] and "Cnav" in fiches[ident], ident
    assert "l'État paie" not in fiches[ident], ident


def test_les_faits_de_2023_sont_dates():
    """Une part du billet est celle de 2023 : la phrase qui la cite le dit."""
    for ident, bulle in bulles(DONNEES).items():
        if "{part." in str(bulle["fait"]):
            assert "{annee_financement}" in bulle["fait"], ident


# -- Les règles --------------------------------------------------------------------


@pytest.mark.parametrize("ident", ["cnav", "msa_salaries", "msa_exploitants"])
def test_les_annees_du_salaire_moyen_comptent_les_enfants(fiches, ident):
    # Code de la sécurité sociale, R. 173-3-2, I, pensions depuis le
    # 1er septembre 2026 (décret n° 2026-699).
    fiche = fiches[ident]
    assert "25 meilleures années" in fiche
    assert "24 pour le parent d'un enfant" in fiche and "23 à partir de deux" in fiche


def test_les_exploitants_ont_leurs_meilleures_annees_depuis_2026(fiches):
    fiche = fiches["msa_exploitants"]
    assert "depuis 2016" in fiche and "2028" in fiche


@pytest.mark.parametrize("ident,faux", [
    ("cipav", "par défaut"),                        # loi n° 2017-1836, art. 15
    ("agirc_arrco", "n'y décide rien"),             # arrêté du 24 avril 2018
    ("ircec_raap_taux_amenage", "les mêmes points"),  # décret n° 62-420, art. 2
    ("caisses_locales_alsace_moselle", "deux pensionnés"),  # un seul fin 2025
    ("caisses_locales_alsace_moselle", "du Haut-Rhin, n'avait plus"),  # sa fiche, le 25 décembre 2026
    ("regies_ferroviaires_outre_mer", "Afrique du Nord"),  # deux autres régimes, L. 134-3, 3°, i
    ("regies_ferroviaires_outre_mer", "1 million d'euros"),  # 0,6 en 2026, 0,5 en 2027 : PLF 2027
    ("cssm_mayotte", "3 525"),                      # CSSM, rapport 2024, p. 36
])
def test_une_phrase_corrigee_ne_revient_pas(fiches, ident, faux):
    assert faux not in fiches[ident].lower() and faux not in fiches[ident]


def test_la_fiche_dit_ce_que_le_simulateur_prend_pour_salaire_de_reference(fiches):
    assert "le simulateur" in fiches["wallis_et_futuna"] and "dix" in fiches["wallis_et_futuna"]
    # Les mois de l'arrêté n° 993 CM, art. 36, que le calcul prend depuis l'action 185.
    assert "180 meilleurs mois des 240 derniers" in fiches["cps_polynesie"]
    assert "dix meilleures" not in fiches["cps_polynesie"]


# -- L'affichage --------------------------------------------------------------------


def test_un_grand_rapport_n_a_pas_de_decimale_et_un_pour_un_se_dit(fiches):
    assert "cotisant pour 123 retraités" in fiches["mines"]
    assert "à peu près" in fiches["cnieg"]
    for ident, fiche in fiches.items():
        assert not re.search(r"pour 1,0 ", fiche), ident
