"""Raccord des deux fenêtres et contribution des sorties au stock des 90 ans ou plus."""
import csv
import shutil
from fractions import Fraction
from pathlib import Path

import pytest

from retraite_notionnelle.somme import somme_ordonnee


@pytest.fixture(scope="module")
def audit():
    with pytest.MonkeyPatch.context() as chemins:
        chemins.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
        import verifier_mortalite_reversion
        yield verifier_mortalite_reversion


catala = pytest.mark.skipif(not shutil.which("catala"), reason="Catala absent")


@pytest.fixture
def exemple(audit):
    def ligne(n, p, e, d):
        valeurs = (n, d, p, 0, e, n+p+e-d)
        euros = [Fraction(x, 100) for x in valeurs]
        return dict(zip(audit.EFFECTIFS + audit.MASSES, (*valeurs, *euros), strict=True))

    avant = {2021: ligne(100, 20, 5, 15), 2022: ligne(110, 20, 6, 16)}
    apres = {2021: ligne(95, 30, 9, 10), 2022: ligne(124, 21, 4, 12)}
    return range(2021, 2023), avant, apres


@catala
def test_catala_contributions_annuelles_et_cumulees(audit, exemple):
    lignes = audit.attribuer(*exemple)
    assert len(lignes) == 8
    annuel, cumul = [l for l in lignes if l["annee"] == 2022 and l["unite"] == "personnes"]
    assert annuel == dict(annee=2022, debut=2022, unite="personnes", mode="annuel",
                          initial=14, passages=1, entrees=-2, sorties=4,
                          variation=17, fin_avant=120, fin_apres=137)
    assert cumul == dict(annee=2022, debut=2021, unite="personnes", mode="cumul",
                         initial=-5, passages=11, entrees=2, sorties=9,
                         variation=17, fin_avant=120, fin_apres=137)
    assert lignes[-1]["unite"] == "meur_2020"
    assert lignes[-1]["variation"] == Fraction(17, 100)


@catala
@pytest.mark.parametrize("champ", ["stock_fin", "masse_fin_meur"])
def test_cloture_non_reconstituee(audit, exemple, champ):
    annees, avant, apres = exemple
    apres[2022][champ] += 1
    with pytest.raises(AssertionError, match="fin_apres"):
        audit.attribuer(annees, avant, apres)


@catala
def test_une_rupture_de_report_peut_preserver_le_solde_annuel(audit, exemple):
    annees, avant, apres = exemple
    for champ in ("stock_debut", "stock_fin"):
        apres[2022][champ] += 3
    with pytest.raises(AssertionError, match="cumul"):
        audit.attribuer(annees, avant, apres)


@catala
def test_deux_flux_bruts_distincts_peuvent_donner_la_meme_cloture(audit):
    avant = dict(initial=100, passages=20, entrees=2, sorties=10)
    apres = dict(avant, entrees=6, sorties=14)
    ecart, = audit.interpreter([dict(avant=avant, apres=apres)])
    assert ecart["entrees"] == 4 and ecart["sorties"] == -4
    assert ecart["variation"] == 0


@catala
def test_export_des_variations_positives_et_negatives(tmp_path, audit, exemple):
    fichier = tmp_path / "sortie.csv"
    audit.exporter(fichier, audit.attribuer(*exemple))
    with fichier.open(encoding="utf-8") as flux:
        lignes = list(csv.DictReader(flux))
    assert len(lignes) == 8
    assert lignes[-1]["mode"] == "cumul"
    assert float(lignes[-1]["initial"]) == -0.05
    assert float(lignes[-1]["sorties"]) == 0.09


def test_preuves_z3(audit):
    pytest.importorskip("z3")
    audit.prouver()


def test_origine_2025_est_la_pyramide_drees(audit):
    pyramide = audit._pyramide_2024(audit.Parametres().racine_donnees)
    assert tuple(pyramide) == audit.AGES
    assert somme_ordonnee(pyramide.values()) == pytest.approx(4_406_640)
    assert pyramide[90] == pytest.approx(704_275.1832)


@pytest.fixture
def reference(tmp_path, audit):
    def copier(chemin, transform):
        with chemin.open(encoding="utf-8") as fichier:
            lignes = list(csv.DictReader(fichier))
        destination = tmp_path / chemin.name
        with destination.open("w", encoding="utf-8", newline="") as fichier:
            sortie = csv.DictWriter(fichier, fieldnames=tuple(lignes[0]))
            sortie.writeheader()
            for l in lignes:
                sortie.writerow(transform(l))
        return destination

    ages = copier(audit.regimes.PYRAMIDE, lambda l: dict(l, stock_fin_avant=l["stock_fin"]))
    national = copier(audit.regimes.RETRO,
                      lambda l: {k: l[k.replace("avant", "apres")] for k in l})
    return ages, national


@pytest.mark.parametrize("champ", ["stock_fin_avant", "stock_fin_drees", "masse_avant_meur", "masse_apres_meur"])
def test_pyramide_et_euros_courants_rapproches_du_temoin(audit, reference, champ):
    assert audit.verifier_retrospective(*reference, catala=False) == 40
    chemin = reference[0 if champ.startswith("stock") else 1]
    with chemin.open(encoding="utf-8") as fichier:
        lignes = list(csv.DictReader(fichier))
    lignes[-1][champ] = str(float(lignes[-1][champ])+1)
    with chemin.open("w", encoding="utf-8", newline="") as fichier:
        sortie = csv.DictWriter(fichier, fieldnames=tuple(lignes[0]))
        sortie.writeheader()
        sortie.writerows(lignes)
    with pytest.raises(AssertionError, match=champ):
        audit.verifier_retrospective(*reference, catala=False)


def test_quatre_exercices_de_controle(audit):
    assert audit.verifier_retrospective(catala=bool(shutil.which("catala"))) == 40


def test_flux_exportes(audit):
    assert audit.regimes.verifier_flux(audit.FLUX, audit.COMPTES, catala=bool(shutil.which("catala"))) == 9200


@catala
def test_tous_les_ecarts_au_cor(audit):
    assert audit.verifier_comptes() == 46


@catala
def test_raccord_des_deux_periodes(audit):
    lignes = audit.verifier_variations()
    assert len(lignes) == 50 * 2 * 2
    effectifs = {l["annee"]: l for l in lignes if l["mode"] == "cumul" and l["unite"] == "personnes"}
    assert tuple(effectifs) == tuple(range(2021, 2071))
    assert effectifs[2024]["debut"] == 2021
    assert float(effectifs[2024]["fin_avant"]) == pytest.approx(887_567.22)
    assert effectifs[2025]["debut"] == 2025
    assert abs(effectifs[2025]["initial"]) < 1e-8
    for l in lignes:
        assert l["initial"] + l["passages"] + l["entrees"] + l["sorties"] == l["variation"]


@pytest.mark.parametrize("sexe,facteur", [("F", 1.5), ("H", 0.8)])
def test_raccord_2025_a_mi_age_et_seuil_du_facteur(audit, sexe, facteur):
    class Table:
        def survie_annuelle(self, a, an, s):
            assert a in (89.5, 90.5)
            assert s == sexe
            return {2024: 0.64, 2026: 0.81}[an]

    loi = audit.mortalite.Loi(audit.mortalite.CENTRAL, {sexe: facteur})
    # La survie géométrique vaut 0,72 en 2025. Seuls les 90 ans
    # à l'ouverture supportent le facteur différentiel.
    assert loi.survie(Table(), 2, 89, 2025, sexe) == pytest.approx(1-2*0.28)
    assert loi.survie(Table(), 2, 90, 2025, sexe) == pytest.approx(1-2*0.28*facteur)
    assert loi.survie(Table(), 10, 90, 2025, sexe) == 0


def test_age_terminal_force_meme_si_le_calage_est_faible(audit):
    loi = audit.mortalite.Loi(audit.mortalite.CENTRAL, {"F": 0.5})
    # Aucun appel à la table à 120 ans.
    assert loi.survie(None, 0.1, 119, 2025, "F") == 0


@catala
def test_catala_calage_borne_apres_deux_ecretements_et_sortie_terminale(audit):
    cellules = [(20, 0.9, False), (30, 0.6, False), (50, 0.1, False), (5, 0.1, True), (7, 0, False)]
    k = audit.mortalite.coefficient(cellules, 65)
    assert k == pytest.approx(2)
    expositions = [dict(age=119 if terminal else 90, stock=n, survie_population=1-q, rapport=1,
                        coefficient=k) for n, q, terminal in cellules]
    bilans = audit._calculer("CalageMortalite", expositions=expositions, transitions=[])["bilans"]
    pertes = [float(Fraction(l["sorties"])) for l in bilans]
    assert pertes == pytest.approx([20, 30, 10, 5, 0])
    assert somme_ordonnee(pertes) == pytest.approx(65)


@pytest.mark.parametrize("cible", [4, 56])
def test_une_cible_hors_des_bornes_est_refusee(audit, cible):
    with pytest.raises(ValueError):
        audit.mortalite.coefficient([(5, 0.5, True), (50, 0.2, False), (10, 0, False)], cible)


@catala
def test_transitions_et_calages_observes(audit):
    pertes = audit.verifier_calages()
    assert len(pertes) == 18
    assert all(x > 0 for x in pertes.values())
    for debut, cible in ((2017, 895_500), (2021, 968_450)):
        rapprochement = somme_ordonnee(v for (an, s), v in pertes.items() if debut <= an < debut+4)
        assert abs(rapprochement-cible) < 1e-8


@catala
def test_esperance_cumule_les_survies_conditionnelles(audit):
    cumul = audit._calculer("Esperance", survies=[Fraction(4, 5), Fraction(3, 4), 0])["cumul"]
    assert Fraction(cumul["vivants"]) == 0
    assert Fraction(cumul["annees"]) == Fraction(1, 2) + Fraction(4, 5) + Fraction(3, 5)


@catala
def test_une_mauvaise_puissance_2025_est_refusee(audit):
    sim = audit.SimulateurDeDonnees(audit.Parametres())
    with pytest.raises(AssertionError, match="annees"):
        audit._verifier_e60(sim, {"F": 3.0, "H": 3.0})
