"""Depuis 2018, les deux caisses ont chacune une dépense et une pension distinctes."""

import shutil
from dataclasses import replace
from fractions import Fraction
from pathlib import Path

import pytest

from retraite_notionnelle import memoire
from retraite_notionnelle.config import RACINE_DONNEES
from retraite_notionnelle.donnees.depenses import DepensesRetraite


AA, IRC = "agirc_arrco", "ircantec"


@pytest.fixture(scope="module")
def avenir():
    return memoire.cout().avenir


def test_en_2024_les_deux_caisses_retrouvent_les_parts_des_comptes(avenir):
    ligne = avenir.annee(2024)
    brut = 1 / (avenir.ancrage * ligne.coefficient_constants * 1_000_000)
    aa, irc = (ligne.depense_regime(c) * brut for c in (AA, IRC))
    assert aa / irc == pytest.approx(98_306.6 / 4_331.8, rel=1e-13)
    # Retour en milliards d'euros courants avant l'ancrage national. Un
    # cinquième de l'enveloppe n'est pas du droit direct.
    assert (aa + irc) / 1000 == pytest.approx(111, abs=2)
    assert ligne.ecart_complementaires * brut / 1000 == pytest.approx(24, abs=1)
    for caisse, pension in ((AA, 542.20), (IRC, 149.50)):
        assert (ligne.masses_regimes[caisse] * brut * 1_000_000
                / ligne.tetes_regimes[caisse] / 12 == pytest.approx(pension, abs=0.005))


def test_chaque_groupe_porte_sa_seule_part_y_compris_quand_il_est_mixte(avenir):
    groupes = {"aa": (AA,), "irc": (IRC,), "mixte": ("regime_general", IRC),
               "deux": (AA, IRC)}
    indices = avenir.decomposition_groupes(2025, groupes)

    def mesure(ligne, regimes):
        depense = sum(ligne.depense_regime(c) for c in regimes)
        directs = sum(ligne.masses_regimes[c] for c in regimes)
        tetes = sum(ligne.tetes_regimes[c] for c in regimes)
        return (directs / tetes / ligne.salaire_reel,
                depense * ligne.facteur_reversion / (ligne.pib * ligne.coefficient_constants))

    for annee in range(1990, 2071):
        ligne = avenir.annee(annee)
        if annee < 2018:
            assert not ligne.depenses_complementaires
        else:
            assert set(ligne.depenses_complementaires) == {AA, IRC}
        assert ligne.depense_regime("regime_general") == ligne.masses_regimes["regime_general"]
        assert ligne.depense_regime("absent") == 0
        for groupe, regimes in groupes.items():
            p0, d0 = mesure(avenir.annee(2025), regimes)
            p, d = mesure(ligne, regimes)
            assert indices[groupe][annee][1:] == pytest.approx((p / p0, d / d0), rel=1e-12)


def test_le_raccord_se_fait_en_variation_et_garde_un_solde_signe(avenir):
    comptes = DepensesRetraite(RACINE_DONNEES)
    cible = 4_331.8 * 11.687003 / 4.393358
    autre = 98_306.6 * 132.082561 / 98.177376
    partage = comptes.ventiler_complementaires(2070, 100)
    assert partage[IRC] == pytest.approx(100 * cible / (cible + autre), rel=1e-12)
    assert sum(partage.values()) == 100
    ligne = replace(avenir.annee(2070), masses_regimes={AA: 105, IRC: 5},
                    depenses_complementaires=partage)
    assert ligne.ecart_complementaires == pytest.approx(-10)
    assert ligne.depense_regime(AA) < 105 and ligne.depense_regime(IRC) > 5
    with pytest.raises(ValueError):
        comptes.ventiler_complementaires(2024, -1)


@pytest.mark.skipif(not shutil.which("catala"), reason="compilateur Catala absent")
def test_catala_retrouve_les_deux_caisses_sur_53_ans(monkeypatch, avenir):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from verifier_ventilation_complementaires import _calcul_catala, rapprochement

    parts, autres = _calcul_catala()
    postes = rapprochement(avenir, autres)
    assert [sum(p.values()) for p in postes.values()] == pytest.approx(
        [19_503.929, 744.515], abs=0.001)
    assert autres == {AA: 231_904_521_280, IRC: 27_165_984_600}
    assert set(parts) == set(range(2018, 2071))
    assert parts[2024] == Fraction(983066, 1026384)
    for annee, part in parts.items():
        ligne = avenir.annee(annee)
        total = sum(ligne.masses_regimes[c] for c in (AA, IRC)) + ligne.ecart_complementaires
        for c, p in ((AA, part), (IRC, 1 - part)):
            assert ligne.depense_regime(c) == pytest.approx(total * float(p), abs=1e-8)


def test_z3_prouve_le_partage(monkeypatch):
    pytest.importorskip("z3")
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from verifier_ventilation_complementaires import prouver_ventilation

    prouver_ventilation()


def test_le_pib_cor_est_reconstitue_hors_des_deux_caisses(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    import verifier_ventilation_complementaires as controle

    _, _, pib = controle._references_cor()
    assert set(pib) == set(range(2025, 2071))
    assert pib[2025] == 1
    assert pib[2070] == pytest.approx(1.555381787, abs=1e-9)

    # Les ressources d'une seconde caisse doivent impliquer le même PIB,
    # aux deux arrondis près (milliards d'euros et fraction du PIB).
    lignes = controle._lignes

    def incoherentes(nom):
        for ligne in lignes(nom):
            if (ligne.get("regime") == "rci_complementaire" and ligne["annee"] == "2045"
                    and ligne["poste"] == "ressources" and "part_pib" in ligne):
                ligne["part_pib"] = str(float(ligne["part_pib"]) * 1.01)
            yield ligne

    monkeypatch.setattr(controle, "_lignes", incoherentes)
    with pytest.raises(ValueError, match="PIB.*2045"):
        controle._references_cor()


def test_la_part_de_l_ircantec_et_les_deux_trajectoires_au_cor(monkeypatch, avenir):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from verifier_ventilation_complementaires import ecarts_cor

    avant = ecarts_cor(avenir, apres=False)
    apres = ecarts_cor(avenir, apres=True)
    for nom, (moyenne, fin) in apres.items():
        if "part de PIB (%)" in nom:
            # Deux trajectoires de PIB réel différentes. Vérifier l'ordre
            # de grandeur sans imposer de dégradation par rapport à avant.
            assert moyenne < 7.5 and abs(fin) < 21
            continue
        assert moyenne < avant[nom][0]
        assert abs(fin) < abs(avant[nom][1])
        if nom.startswith("part"):
            assert moyenne < 0.09 and abs(fin) < 0.12  # points de pourcentage
        else:
            # Écarts relatifs en %. 1,18 et −1,17 le 1er janvier 2027, 0,71 et 0,79 avant :
            # aux bornes de classes que la Cipav publie (action 191), ses retraités d'hier
            # touchent moins que ceux de demain, et l'Agirc-Arrco, qui partage avec elle
            # l'enveloppe des complémentaires, monte un peu moins.
            assert moyenne < 1.3 and abs(fin) < 1.3
    for bilan in (avant, apres):
        for caisse in (AA, IRC):
            euros = bilan[f"évolution {caisse} en euros constants (%)"]
            commun = bilan[f"évolution {caisse} en part de PIB commun (%)"]
            assert commun == pytest.approx(euros, abs=1e-10)


@pytest.mark.parametrize("indice", [1.2791364793, 1.3008365751])
def test_seul_le_comparatif_a_pib_propres_depend_du_pib_du_modele(monkeypatch, avenir, indice):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from verifier_ventilation_complementaires import _references_cor, ecarts_cor

    # Isoler le changement de dénominateur à l'horizon.
    base = avenir.annee(2025)
    pib = {a: avenir.annee(a).pib * avenir.annee(a).coefficient_constants
           / (base.pib * base.coefficient_constants) for a in range(2025, 2071)}
    pib[2070] = indice
    avant = ecarts_cor(avenir, apres=True)
    apres = ecarts_cor(avenir, apres=True, indice_pib=pib)
    pib_cor = _references_cor()[2][2070]
    for caisse in (AA, IRC):
        nom = f"évolution {caisse} en part de PIB commun (%)"
        commun = apres[nom][1]
        propres = apres[f"évolution {caisse} en part de PIB (%)"][1]
        assert commun == avant[nom][1]
        assert 1 + propres / 100 == pytest.approx((1 + commun / 100) * pib_cor / indice, rel=1e-6)
