"""Tests du vérificateur de données.

Aucun de ces tests n'accède au réseau : les fichiers source sont simulés. Ce
qui est vérifié ici, ce n'est pas la valeur des séries INSEE — c'est la manière
dont le script les reconstruit, et la règle qu'il applique avant d'accorder le
niveau ``certifiee``.
"""

from __future__ import annotations

import csv
import datetime
import importlib.util
import json
import sys
from pathlib import Path

import pytest


def _charger_script(nom: str, *parties: str):
    """Importe un script du dépôt, qui n'est pas un module installable.

    Le module est inscrit dans ``sys.modules`` avant exécution : sans cela,
    ``dataclasses`` ne retrouve pas l'espace de noms de la classe qu'il
    construit et l'import échoue.
    """
    chemin = Path(__file__).resolve().parents[1].joinpath(*parties)
    specification = importlib.util.spec_from_file_location(nom, chemin)
    module = importlib.util.module_from_spec(specification)
    sys.modules[nom] = module
    specification.loader.exec_module(module)
    return module


def _verificateur():
    return _charger_script("verifier_donnees", "scripts", "verifier_donnees.py")


@pytest.fixture(scope="module")
def verificateur():
    return _verificateur()


# -- reconstruction des séries -----------------------------------------------


def test_variations_ignorent_les_annees_non_consecutives(verificateur):
    """Un trou dans l'indice ne doit pas produire une variation sur deux ans."""
    variations = verificateur._variations({"1970": 100.0, "1971": 110.0, "1975": 200.0})
    assert set(variations) == {1971}
    assert variations[1971] == pytest.approx(0.10)


def test_inflation_chaine_les_deux_bases(verificateur, monkeypatch):
    """Le chaînage prend la base ancienne jusqu'en 1990, la récente ensuite."""
    sources = {
        "ipc_base_1980": {"1989": 100.0, "1990": 103.0, "1991": 110.0},
        "ipc_base_2015": {"1990": 50.0, "1991": 51.0, "1992": 53.0},
    }
    monkeypatch.setattr(verificateur, "_observations", lambda nom: sources[nom])
    serie = verificateur.source_inflation()
    assert serie[("1990",)] == pytest.approx(0.03)          # base 1980
    assert serie[("1991",)] == pytest.approx(51 / 50 - 1)   # base 2015
    assert serie[("1992",)] == pytest.approx(53 / 51 - 1)


def test_plafond_ecarte_une_annee_mouvante_ou_entamee(verificateur, monkeypatch):
    """Le plafond est annuel : des mois identiques DEPUIS JANVIER, ou rien.

    Il est fixé par arrêté pour l'année civile, et la dernière année à en avoir
    connu plusieurs est 1961 : exiger les douze mois revenait à refuser onze
    mois durant une valeur que le décret a déjà fixée — le plafond de 2026
    restait `estimee` alors que l'arrêté du 22 décembre 2025 le porte à 4 005 €.

    Trois garde-fous restent, et chacun a coûté quelque chose pour être trouvé :
    une année dont les mois DIVERGENT est écartée plutôt que moyennée ; une
    année vue depuis autre chose que janvier l'est aussi — la série de l'INSEE
    commence en août 2001, et retenir cette année-là sur ses cinq derniers mois
    donnait 27 348 € contre les 27 349 € du décret ; et une observation isolée
    ne certifie rien.
    """
    mensuel = {}
    mensuel.update({f"2010-{mois:02d}": 2885.0 for mois in range(1, 13)})   # complète
    mensuel.update({f"2011-{mois:02d}": 2946.0 for mois in range(1, 10)})   # entamée
    mensuel.update({f"2012-{mois:02d}": 3031.0 for mois in range(1, 12)})
    mensuel["2012-12"] = 3100.0                                             # mouvante
    mensuel.update({f"2013-{mois:02d}": 3086.0 for mois in range(8, 13)})   # sans janvier
    mensuel["2014-01"] = 3129.0                                             # isolée
    monkeypatch.setattr(verificateur, "_observations", lambda nom: mensuel)

    plafond = verificateur.source_plafond()
    assert plafond == {
        ("2010",): round(2885.0 * 12),
        ("2011",): round(2946.0 * 12),
    }


def test_le_journal_officiel_porte_le_plafond_que_l_insee_n_a_pas_encore(
        verificateur, monkeypatch):
    """L'arrêté du 18 novembre 2026 fixe le plafond de 2027, 4 075 € par mois ; l'INSEE n'en
    publiera les mois qu'en 2027. Le Journal officiel le porte d'ici là, puis s'efface."""
    monkeypatch.setattr(verificateur, "_serie_json", lambda *_: {
        "2001": 27349.0, "2026": 48060.0, "2027": 48900.0})
    monkeypatch.setattr(verificateur, "source_plafond", lambda: {("2026",): 48060})
    assert verificateur.source_plafond_journal_officiel() == {("2001",): 27349, ("2027",): 48900}
    monkeypatch.setattr(verificateur, "source_plafond",
                        lambda: {("2026",): 48060, ("2027",): 48900})
    assert verificateur.source_plafond_journal_officiel() == {("2001",): 27349}
    monkeypatch.setattr(verificateur, "source_plafond", dict)
    assert verificateur.source_plafond_journal_officiel() == {("2001",): 27349, ("2027",): 48900}


# -- règle de certification --------------------------------------------------


def _fichier_temporaire(chemin: Path, lignes: list[str]) -> None:
    chemin.write_text("# commentaire de provenance\nannee,variation,fiabilite\n"
                      + "\n".join(lignes) + "\n", encoding="utf-8")


def test_sans_fichier_source_rien_n_est_certifie(verificateur, tmp_path):
    """Sans source déposée, le contrôle est impossible — jamais réussi."""
    cible = tmp_path / "serie.csv"
    _fichier_temporaire(cible, ["1990,0.032,haute"])

    def source_absente():
        raise verificateur.SourceAbsente("fichier de test absent")

    controle = verificateur.Certification(
        nom="essai", chemin=cible, cles=("annee",), colonne="variation",
        source=source_absente, origine="test", decimales=5, tolerance=5e-4,
    )
    messages, journal = controle.confronter(appliquer=True)
    assert journal == {}
    assert messages[0].startswith("IGNORÉ")
    assert "haute" in cible.read_text(encoding="utf-8")


def test_appliquer_aligne_complete_et_certifie(verificateur, tmp_path):
    cible = tmp_path / "serie.csv"
    _fichier_temporaire(cible, ["1990,0.032,haute", "1991,0.100,estimee"])
    controle = verificateur.Certification(
        nom="essai", chemin=cible, cles=("annee",), colonne="variation",
        source=lambda: {("1990",): 0.0320, ("1991",): 0.0326, ("1992",): 0.0230},
        origine="test", decimales=5, tolerance=5e-4,
    )
    messages, journal = controle.confronter(appliquer=True)
    # La fiche porte le jour du passage, valeurs changées ou non.
    from datetime import date

    assert journal["verifiee_le"] == date.today().isoformat()

    with cible.open(encoding="utf-8") as flux:
        lignes = {l["annee"]: l for l in csv.DictReader(
            x for x in flux if not x.startswith("#"))}

    assert [l["fiabilite"] for l in lignes.values()] == ["certifiee"] * 3
    assert float(lignes["1991"]["variation"]) == pytest.approx(0.0326)  # corrigée
    assert "1992" in lignes                                            # ajoutée
    assert journal["identiques"] == 1 and journal["corrigees"] == 1
    assert journal["ajoutees"] == 1
    assert cible.read_text(encoding="utf-8").startswith("# commentaire de provenance")


def test_les_annees_hors_source_ne_sont_pas_touchees(verificateur, tmp_path):
    """Certifier ce qui est couvert ne doit rien dire de ce qui ne l'est pas."""
    cible = tmp_path / "serie.csv"
    _fichier_temporaire(cible, ["1935,0.050,estimee", "1990,0.032,haute"])
    controle = verificateur.Certification(
        nom="essai", chemin=cible, cles=("annee",), colonne="variation",
        source=lambda: {("1990",): 0.032}, origine="test",
        decimales=5, tolerance=5e-4,
    )
    controle.confronter(appliquer=True)

    with cible.open(encoding="utf-8") as flux:
        lignes = {l["annee"]: l for l in csv.DictReader(
            x for x in flux if not x.startswith("#"))}
    assert lignes["1935"]["fiabilite"] == "estimee"
    assert lignes["1935"]["variation"] == "0.050"
    assert lignes["1990"]["fiabilite"] == "certifiee"


def test_confrontation_seule_n_ecrit_rien(verificateur, tmp_path):
    cible = tmp_path / "serie.csv"
    avant = "# commentaire de provenance\nannee,variation,fiabilite\n1990,0.032,haute\n"
    cible.write_text(avant, encoding="utf-8")
    controle = verificateur.Certification(
        nom="essai", chemin=cible, cles=("annee",), colonne="variation",
        source=lambda: {("1990",): 0.099}, origine="test",
        decimales=5, tolerance=5e-4,
    )
    messages, _ = controle.confronter(appliquer=False)
    assert cible.read_text(encoding="utf-8") == avant
    assert any(m.startswith("ÉCART") for m in messages)


def test_transcription_tierce_ne_peut_pas_etre_certifiee(verificateur):
    """La règle de niveau est ce qui distingue une source d'une recopie.

    Le plafond ancien vient d'OpenFisca, transcription du Journal officiel : il
    doit rester au niveau « haute », quoi qu'il arrive. Rien dans le code ne
    l'empêcherait d'être promu par inadvertance ; ce test le garde.
    """
    par_nom = {c.nom: c for c in verificateur.CERTIFICATIONS}
    assert par_nom["plafond_ancien"].niveau == "haute"
    for nom in ("inflation", "salaire_moyen", "productivite", "plafond",
                "esperances_vie", "quotients_mortalite"):
        assert par_nom[nom].niveau == "certifiee", nom


def test_les_pensions_brutes_et_nettes_se_relisent_dans_le_depot_du_recuperateur(
        verificateur, monkeypatch):
    """La source de ``pensions_brutes_nettes.csv`` est ce que
    ``scripts/fetch/drees_pension_nette.py`` dépose dans ``data/brut/`` : les
    quatre montants de chaque année du tableau 2.1-a de la DREES, une clé
    (année, indicateur) chacun, au niveau certifié (action 138, étape 3)."""
    depot = {"montants": {"2022": {"brute_directe": 1565.0, "nette_directe": 1457.0,
                                   "brute_totale": 1719.0, "nette_totale": 1602.0}}}

    def lire(nom, script):
        assert (nom, script) == ("drees_pension_nette.json",
                                 "scripts/fetch/drees_pension_nette.py")
        return depot

    monkeypatch.setattr(verificateur, "_lire_json", lire)
    assert verificateur.source_pensions_brutes_nettes() == {
        ("2022", "brute_directe"): 1565.0, ("2022", "nette_directe"): 1457.0,
        ("2022", "brute_totale"): 1719.0, ("2022", "nette_totale"): 1602.0,
    }
    par_nom = {c.nom: c for c in verificateur.CERTIFICATIONS}
    certification = par_nom["pensions_brutes_nettes"]
    assert certification.niveau == "certifiee"
    assert certification.cles == ("annee", "indicateur")
    assert certification.chemin.name == "pensions_brutes_nettes.csv"


def test_plafond_ancien_s_efface_devant_l_insee_et_le_journal_officiel(
        verificateur, monkeypatch):
    """Trois sources sur un même fichier ne doivent pas se marcher dessus.

    L'INSEE tient 2002 et au-delà ; le *Journal officiel* tient les années dont
    le décret a été lu ; OpenFisca ne garde que le reste. Le partage n'est pas
    cosmétique : c'est lui qui rend le journal de certification vrai.
    """
    series = {
        "openfisca_plafond.json": {
            "1999": 26471.2, "2001": 27349.4, "2002": 28224.0, "2010": 34620.0,
        },
        "jorf_plafond_securite_sociale.json": {"2001": 27349.4, "2010": 34620.0},
    }
    monkeypatch.setattr(verificateur, "_serie_json",
                        lambda nom, *args: series[nom])
    assert set(verificateur.source_plafond_ancien()) == {("1999",)}
    assert set(verificateur.source_plafond_journal_officiel()) == {("2001",)}


def test_l_ined_ne_complete_eurostat_qu_au_dela_de_98_ans(verificateur, monkeypatch):
    """De 1986 à 1997, Eurostat donne les quotients jusqu'à 98 ans depuis le
    18 octobre 2026 : l'INED ne les complète plus qu'à partir de 99 ans, même
    lu dans un fichier brut d'avant, qui porte encore 95 à 98 ans. Avant
    1986, il donne tout."""
    serie = {f"{annee}|H|{age}": 0.3 for annee in (1985, 1990) for age in range(95, 105)}
    monkeypatch.setattr(verificateur, "_serie_json", lambda nom, *args: serie)
    cles = set(verificateur.source_quotients_anciens())
    assert {age for annee, _, age in cles if annee == "1990"} == {
        str(age) for age in range(99, 105)}
    assert {age for annee, _, age in cles if annee == "1985"} == {
        str(age) for age in range(95, 105)}


def test_le_plafond_ancien_survit_a_l_absence_du_journal_officiel(
        verificateur, monkeypatch):
    """Le dump JORF est long à lire : sans lui, la transcription tient tout."""
    def _serie(nom, *args):
        if nom == "jorf_plafond_securite_sociale.json":
            raise verificateur.SourceAbsente(nom)
        return {"1999": 26471.2, "2001": 27349.4, "2002": 28224.0}
    monkeypatch.setattr(verificateur, "_serie_json", _serie)
    assert set(verificateur.source_plafond_ancien()) == {("1999",), ("2001",)}


def test_prorata_du_plafond_sur_une_annee_a_deux_decrets():
    """Le plafond annuel est la somme des plafonds mensuels, pas celui de janvier."""
    module = _charger_script("openfisca_plafond", "scripts", "fetch", "openfisca_plafond.py")
    # Un décret au 1er octobre : neuf mois à l'ancien taux, trois au nouveau.
    valeurs = {"2010-01-01": 12000.0, "2010-10-01": 24000.0}
    annuel = module.annualiser(valeurs)
    assert annuel[2010] == pytest.approx(12000 * 9 / 12 + 24000 * 3 / 12)


def test_conversion_des_francs_par_epoque():
    """Anciens francs, nouveaux francs, euros : trois régimes d'unité."""
    module = _charger_script("openfisca_plafond", "scripts", "fetch", "openfisca_plafond.py")
    assert module.en_euros(120000, 1945) == pytest.approx(120000 / 100 / 6.55957)
    assert module.en_euros(14400, 1968) == pytest.approx(14400 / 6.55957)
    assert module.en_euros(28224, 2002) == pytest.approx(28224)


def test_classes_d_age_ouvertes_sont_ecartees_des_quotients():
    """« 85 ans et plus » n'est pas un quotient à 85 ans : ne pas le confondre."""
    module = _charger_script("eurostat_mortalite", "scripts", "fetch", "eurostat_mortalite.py")
    assert module._age_numerique("Y_LT1") == 0
    assert module._age_numerique("Y65") == 65
    assert module._age_numerique("Y_GE85") is None
    assert module._age_numerique("Y_GE95") is None


def test_les_carres_vont_jusqu_a_98_ans_au_dela_de_la_table_d_eurostat():
    """La table d'Eurostat s'arrête à 84 ans jusqu'en 2013, à 94 ensuite ;
    ses décès par année de naissance et ses populations au 1er janvier vont
    jusqu'à 99 ans atteints. Le carré de 98 ans est le dernier qu'encadrent
    deux parallélogrammes, ceux des âges atteints 98 et 99 : le récupérateur
    les calcule jusque-là, et s'arrête un âge plus tôt quand la population de
    99 ans manque, comme en France entière au 1er janvier 2006, 2007 et 2010."""
    import math

    module = _charger_script("eurostat_mortalite", "scripts", "fetch", "eurostat_mortalite.py")
    atteints = {age: 1.0 - math.exp(-5e-5 * math.exp(0.1 * age)) for age in range(1, 100)}
    assert module.ages_des_carres(atteints, list(range(85))) == list(range(99))
    assert module.ages_des_carres(atteints, list(range(95))) == list(range(99))
    sans_99 = {age: quotient for age, quotient in atteints.items() if age < 99}
    assert module.ages_des_carres(sans_99, list(range(85))) == list(range(98))
    # Les cases de la table d'Eurostat se calculent toutes, ou le récupérateur
    # échoue.
    sans_90 = {age: quotient for age, quotient in atteints.items() if age != 90}
    with pytest.raises(ValueError, match="sans quotient"):
        module.carres(sans_90, module.ages_des_carres(sans_90, list(range(95))))
    carres = module.carres(atteints, list(range(99)))
    assert carres[98] == pytest.approx(
        1.0 - math.sqrt((1.0 - atteints[98]) * (1.0 - atteints[99])), rel=1e-12)


def test_la_france_entiere_remplace_la_metropole_annee_entiere():
    """Une seule source par année : la France entière remplace la table de la
    métropole de la même année tout entière, et non case par case. Elle n'a
    pas de carré de 98 ans en 2005, 2006 et 2009, faute de population de
    99 ans au 1er janvier suivant ; celui de la métropole n'y survit pas."""
    module = _charger_script("eurostat_mortalite", "scripts", "fetch", "eurostat_mortalite.py")
    metropole = {f"2005|H|{age}": 0.1 for age in range(99)}
    metropole.update({f"1997|H|{age}": 0.1 for age in range(99)})
    entiere = {f"2005|H|{age}": 0.2 for age in range(98)}
    serie = module.par_annee(metropole, entiere)
    assert {cle for cle in serie if cle.startswith("2005|")} == set(entiere)
    assert all(serie[cle] == 0.2 for cle in entiere)
    assert serie["1997|H|98"] == 0.1


def test_manifeste_des_series_et_controles_se_correspondent():
    """Le récupérateur et le vérificateur doivent parler des mêmes séries."""
    module = _charger_script("insee_bdm", "scripts", "fetch", "insee_bdm.py")
    attendues = {
        "ipc_base_1980", "ipc_base_2015", "salaires_bruts", "emploi_salarie",
        "valeur_ajoutee_volume", "emploi_total", "e0_H", "e0_F", "e60_H",
        "e60_F", "plafond_mensuel",
    }
    assert attendues <= set(module.SERIES)
    for nom, fiche in module.SERIES.items():
        assert fiche["idbank"].isdigit() and len(fiche["idbank"]) == 9, nom


def test_journal_de_certification_est_lisible():
    """Chaque fiche de série porte le jour où elle a été relue.

    Le champ global ne datait qu'un passage, fût-il partiel : recertifier une
    seule série faisait dire à la page que toutes l'avaient été ce jour-là.
    Une fiche sans date est refusée, et aucune date de fiche ne peut être
    postérieure au dernier passage, qui les couvre toutes.
    """
    import re

    racine = Path(__file__).resolve().parents[1]
    journal = json.loads(
        (racine / "data" / "derive" / "certification.json").read_text(encoding="utf-8")
    )
    iso = re.compile(r"^\d{4}-\d{2}-\d{2}$")
    assert iso.match(journal["dernier_passage_le"])
    assert "certifie_le" not in journal, "l'ancien horodatage global a été renommé"
    for nom, trace in journal["series"].items():
        assert trace["valeurs"] > 0, nom
        assert len(trace["empreinte"]) == 16, nom
        assert iso.match(trace.get("verifiee_le", "")), f"{nom} : fiche sans date"
        assert trace["verifiee_le"] <= journal["dernier_passage_le"], nom


def test_les_deux_montants_du_minimum_se_lisent_sans_verbe():
    """La rédaction change ; l'ordre des montants, non.

    L'article D. 351-2-1 porte le minimum puis sa majoration, et le verbe qui
    les introduit a changé trois fois en vingt ans — « est fixé à », « est
    porté à », « de façon à atteindre ». On relève donc tous les montants
    annuels et l'on retient le plus petit, puis le plus grand, chacun à la
    date que le texte lui donne : la rédaction du 31 décembre 2007 fixe le
    montant du 1er janvier 2008, que le récupérateur datait « 2007 ».
    """
    module = _charger_script("dila_legi_minimum_contributif", "scripts", "fetch",
                             "dila_legi_minimum_contributif.py")
    texte = (
        "Le montant minimum auquel est portée, lors de sa liquidation, la "
        "pension de vieillesse au taux plein en application de l'article "
        "L. 351-10 est fixé à 8 509,61 euros par an au 1er septembre 2023. "
        "Ce montant minimum est majoré au titre des périodes ayant donné lieu "
        "à cotisations à la charge de l'assuré, de façon à atteindre "
        "10 170,86 euros par an au 1er septembre 2023."
    )
    assert module.montants(texte) == {
        "montant_base": ("2023-09-01", pytest.approx(8509.61)),
        "montant_majore": ("2023-09-01", pytest.approx(10170.86)),
    }
    # Les rédactions de 2004 et de 2006 écrivent « Euros » : le récupérateur
    # ne les lisait pas, et le dépôt n'avait ni l'ancre de 2004 ni celle de 2006.
    assert module.montants(
        "est fixé à 6 511,06 Euros par an au 1er janvier 2004. Ce montant "
        "minimum est majoré […] de façon à atteindre 6 706,39 Euros par an au "
        "1er janvier 2004") == {
        "montant_base": ("2004-01-01", pytest.approx(6511.06)),
        "montant_majore": ("2004-01-01", pytest.approx(6706.39)),
    }
    # R. 351-25, avant la majoration : un seul montant, en francs.
    assert module.montants("est fixé à 26 400 F par an au 1er avril 1983") == {
        "montant_base": ("1983-04-01", pytest.approx(26_400 / 6.55957))
    }
    # Le plafond est publié au MOIS : il est porté à l'année.
    assert module.plafond(
        "Le montant mensuel total des pensions personnelles de retraite "
        "mentionné au premier alinéa de l'article L. 173-2 est fixé à "
        "1 120 euros au 1er février 2014."
    ) == ("2014-02-01", pytest.approx(13440.0))


def test_une_generation_coupee_en_cours_d_annee_rend_deux_segments():
    """« Nés à compter du 1er septembre 1961 » n'est pas « nés en 1961 ».

    Le récupérateur comptait les mois de chaque génération pour départager deux
    valeurs à la majorité, puis jetait le décompte : la date de la coupure était
    perdue, et le modèle opposait la valeur majoritaire à toute la génération —
    un trimestre d'âge légal d'écart pour qui naissait du mauvais côté. Il rend
    désormais un segment par valeur, la clé portant le mois.
    """
    module = _charger_script("dila_legi_parametres_retraite", "scripts", "fetch",
                             "dila_legi_parametres_retraite.py")
    # L'article D. 161-2-1-9, resserré à ce qui compte ici.
    alineas = [
        (60.0, "Soixante ans pour les assurés nés avant le 1er juillet 1951 ;"),
        (60.33, "Soixante ans et quatre mois pour les assurés nés entre le "
                "1er juillet 1951 et le 31 décembre 1951 inclus ;"),
        (60.75, "Soixante ans et neuf mois pour les assurés nés en 1952 ;"),
        (62.0, "Soixante-deux ans pour les assurés nés entre le 1er janvier "
               "1955 et le 31 août 1961 inclus ;"),
        (62.25, "Soixante-deux ans et trois mois pour les assurés nés entre le "
                "1er septembre 1961 et le 31 décembre 1961 inclus ;"),
        (64.0, "Soixante-quatre ans pour les assurés nés à compter du "
               "1er janvier 1968 ;"),
    ]
    table = module.table_par_generation(alineas)

    # Les deux générations que les textes coupent portent deux clés ; les
    # autres n'en portent qu'une, et janvier ne met pas de décimale.
    assert [c for c in table if int(c) == 1951] == [1951, 1951.5]
    assert [c for c in table if int(c) == 1961] == [1961, 1961.667]
    assert [c for c in table if int(c) == 1952] == [1952]
    assert table[1951] == 60.0 and table[1951.5] == 60.33
    assert table[1961] == 62.0 and table[1961.667] == 62.25

    # Ce sont exactement les lignes que porte le fichier de référence.
    chemin = (Path(__file__).resolve().parents[1] / "data" / "reference"
              / "legislation" / "age_ouverture_requis.csv")
    with chemin.open(encoding="utf-8") as flux:
        lignes = (l for l in flux if not l.lstrip().startswith("#"))
        fichier = {float(l["generation"]): float(l["age"])
                   for l in csv.DictReader(lignes)}
    for cle in (1951, 1951.5, 1961, 1961.667):
        assert fichier[cle] == table[cle], cle


def test_une_version_plus_recente_efface_les_coupures_qu_elle_recouvre():
    """Une version d'article REMPLACE la précédente, coupures comprises.

    Sans cela, une coupure abandonnée par un texte plus récent survivrait à son
    abrogation : la clé décimale, que la nouvelle version ne réécrit pas,
    resterait dans la table à côté de la valeur qui l'a remplacée.
    """
    module = _charger_script("dila_legi_parametres_retraite", "scripts", "fetch",
                             "dila_legi_parametres_retraite.py")

    def lire(texte):
        if texte == "avant_2023":
            return {1961: 62.0}
        return {1961: 62.0, 1961.667: 62.25}

    assert module._par_version([("2011", "avant_2023")], lire) == {1961: 62.0}
    assert module._par_version(
        [("2011", "avant_2023"), ("2023", "apres")], lire
    ) == {1961: 62.0, 1961.667: 62.25}
    # Ordre inverse : la version la plus récente est celle qui ne coupe pas.
    assert module._par_version(
        [("2023", "apres"), ("2024", "avant_2023")], lire
    ) == {1961: 62.0}


#: L'article L. 161-17-2 tel que la loi n° 2025-1403 l'a réécrit, avec sa
#: note d'application, ses « 1 er » espacés, une période sans année à sa
#: première date, et le renvoi final à la rédaction antérieure.
L161_17_2_DE_2025 = (
    "Conformément au VI de l'article 105 de la loi n° 2025-1403 du 30 décembre "
    "2025, ces dispositions, dans leur rédaction résultant de l'article précité, "
    "s'appliquent aux pensions prenant effet à compter du 1 er septembre 2026. "
    "L'âge d'ouverture du droit à une pension de retraite mentionné au premier "
    "alinéa de l'article L. 351-1 du présent code, au 1° du I de l'article L. 24 "
    "et au 1° de l'article L. 25 du code des pensions civiles et militaires de "
    "retraite est fixé à soixante-quatre ans pour les assurés nés à compter du "
    "1 er janvier 1969. Cet âge est fixé à : 1° Soixante-deux ans et trois mois, "
    "pour les assurés nés entre le 1 er septembre 1961 et le 31 décembre 1961 ; "
    "2° Soixante-deux ans et six mois, pour les assurés nés en 1962 ; "
    "3° Soixante-deux ans et neuf mois, pour les assurés nés entre le 1 er "
    "janvier 1963 et le 31 mars 1965 ; 4° Soixante-trois ans, pour les assurés "
    "nés entre le 1 er avril et le 31 décembre 1965 ; 5° Soixante-trois ans et "
    "trois mois, pour les assurés nés en 1966 ; 6° Soixante-trois ans et six "
    "mois, pour les assurés nés en 1967 ; 7° Soixante-trois ans et neuf mois, "
    "pour les assurés nés en 1968. Pour les assurés nés avant le 1 er septembre "
    "1961, il est celui applicable en application du présent article dans sa "
    "rédaction antérieure à la loi n° 2025-1403 du 30 décembre 2025 de "
    "financement de la sécurité sociale pour 2026."
)

#: Le décret D. 161-2-1-9 de 2023, resserré : il porte encore les âges de 2023.
D161_2_1_9_DE_2023 = (
    "Conformément à l'article 9 du décret n° 2023-436 du 3 juin 2023, ces "
    "dispositions s'appliquent aux pensions prenant effet à compter du "
    "1er septembre 2023. L'âge prévu au second alinéa de l'article L. 161-17-2 "
    "est fixé à : 1° Soixante ans pour les assurés nés avant le 1er juillet "
    "1951 ; 6° Soixante-deux ans pour les assurés nés entre le 1er janvier 1955 "
    "et le 31 août 1961 inclus ; 7° Soixante-deux ans et trois mois pour les "
    "assurés nés entre le 1er septembre 1961 et le 31 décembre 1961 inclus ; "
    "9° Soixante-deux ans et neuf mois pour les assurés nés en 1963 ; "
    "10° Soixante-trois ans pour les assurés nés en 1964 ; 11° Soixante-trois "
    "ans et trois mois pour les assurés nés en 1965 ; 14° Soixante-quatre ans "
    "pour les assurés nés à compter du 1er janvier 1968."
)


def test_la_loi_de_2025_recouvre_le_decret_de_2023_au_mois_pres():
    """La suspension de 2026 est dans la loi, pas dans le décret.

    L. 161-17-2 réécrit porte la table des nés à compter du 1er septembre
    1961 et renvoie les autres à « la rédaction antérieure » ; D. 161-2-1-9,
    que la loi n'a pas réécrit, dit encore 63 ans pour la génération 1964. Lus
    ensemble, dans l'ordre de leur date d'effet et mois par mois, ils donnent
    la table du dépôt : janvier-août 1961 restent au décret, 1964 passe à
    62 ans et 9 mois, la génération 1965 se coupe au 1er avril. Les « 1 er »
    espacés de la loi, sa période sans année à la première date (« entre le
    1 er avril et le 31 décembre 1965 ») et son renvoi final — qui, lu dans
    l'alinéa du 7°, aurait opposé 63 ans et 9 mois à tous les nés d'avant
    1961 — sont chacun une raison pour laquelle l'ancien récupérateur ne
    pouvait pas la lire.
    """
    module = _charger_script("dila_legi_parametres_retraite", "scripts", "fetch",
                             "dila_legi_parametres_retraite.py")
    versions = [("2025-12-31", L161_17_2_DE_2025), ("2023-09-01", D161_2_1_9_DE_2023)]
    table = module.age_ouverture(versions)
    assert table[1951] == 60.0 and table[1960] == 62.0 and table[1961] == 62.0
    assert table[1961.667] == 62.25 and table[1962] == 62.5
    assert table[1963] == 62.75 and table[1964] == 62.75 and table[1965] == 62.75
    assert table[1965.25] == 63.0 and table[1966] == 63.25
    assert table[1968] == 63.75 and table[1969] == 64.0 and table[1975] == 64.0
    # Le renvoi n'a rien écrit : aucune génération d'avant 1951 ne porte 63,75.
    assert all(v == 60.0 for g, v in table.items() if g < 1951)
    # Sans la loi, le décret seul dit 2023.
    seul = module.age_ouverture([("2023-09-01", D161_2_1_9_DE_2023)])
    assert seul[1964] == 63.0 and seul[1968] == 64.0 and 1965.25 not in seul


#: L. 161-17-2 dans sa rédaction de la loi n° 2023-270 (LEGIARTI000047452768),
#: et dans celle de la loi n° 2025-199 (LEGIARTI000051289659), qui n'en retire
#: que l'article du code rural : les mêmes âges.
L161_17_2_DE_2023 = (
    "Conformément au B du XXX de l'article 10 de la loi n° 2023-270 du 14 avril "
    "2023, ces dispositions s'appliquent aux pensions prenant effet à compter du "
    "1er septembre 2023. L'âge d'ouverture du droit à une pension de retraite "
    "mentionné au premier alinéa de l'article L. 351-1 du présent code, à "
    "l'article L. 732-18 du code rural et de la pêche maritime, au 1° du I de "
    "l'article L. 24 et au 1° de l'article L. 25 du code des pensions civiles et "
    "militaires de retraite est fixé à soixante-quatre ans pour les assurés nés à "
    "compter du 1er janvier 1968. Cet âge est fixé par décret dans la limite de "
    "l'âge mentionné au premier alinéa pour les assurés nés avant le 1er janvier "
    "1968 et, pour ceux nés entre le 1er septembre 1961 et le 31 décembre 1967, "
    "de manière croissante, à raison de trois mois par génération."
)
L161_17_2_DE_FEVRIER_2025 = (
    "Conformément au C du VIII de l'article 87 de la loi n° 2025-199 du "
    "28 février 2025, les F et İ du I de l'article précité s'appliquent aux "
    "pensions prenant effet à compter du 1er janvier 2026. "
    + L161_17_2_DE_2023.split("2023. ", 1)[1].replace(
        "à l'article L. 732-18 du code rural et de la pêche maritime, ", ""))


def test_chaque_redaction_ecrit_sa_table_sans_fusion():
    """La table d'une version est ce que ses rédactions écrivent, et rien de
    ce qu'elles laissent à une autre (note de décision 0009, second
    rectificatif) : le récupérateur les rend une à une, à leur date d'effet,
    chaque ligne de la génération qu'elle ouvre à la première qu'elle ne vise
    plus. La loi de 2025 n'écrit rien des nés avant le 1er septembre 1961, et
    le décret de 2023 garde ses 63 ans de 1964 : c'est la fiche qui dit
    laquelle décide. Une rédaction qui ne change aucun âge, celle de février
    2025, n'ouvre pas de date d'effet."""
    module = _charger_script("dila_legi_parametres_retraite", "scripts", "fetch",
                             "dila_legi_parametres_retraite.py")
    lignes = module.age_ouverture_par_version({
        "L161-17-2": [("2025-12-31", L161_17_2_DE_2025), ("2023-09-01", L161_17_2_DE_2023),
                      ("2025-02-28", L161_17_2_DE_FEVRIER_2025)],
        "D161-2-1-9": [("2023-09-01", D161_2_1_9_DE_2023)],
    })
    table = {(l["entree_en_vigueur"], l["article"], l["generation"]):
             (l["generation_fin"], l["age"]) for l in lignes}
    assert len(table) == len(lignes)
    assert {(effet, article) for effet, article, _ in table} == {
        ("2023-09-01", "L161-17-2"), ("2023-09-01", "D161-2-1-9"),
        ("2026-09-01", "L161-17-2")}
    # La loi de 2023 ne porte que sa cible ; celle de 2025, sa table, des nés
    # du 1er septembre 1961 à la génération 1969, sans fin.
    assert table[("2023-09-01", "L161-17-2", 1968)] == (2100, 64.0)
    loi = {g: v for (effet, article, g), v in table.items()
           if (effet, article) == ("2026-09-01", "L161-17-2")}
    assert loi == {1961.667: (1962, 62.25), 1962: (1963, 62.5), 1963: (1965.25, 62.75),
                   1965.25: (1966, 63.0), 1966: (1967, 63.25), 1967: (1968, 63.5),
                   1968: (1969, 63.75), 1969: (2100, 64.0)}
    # Le décret, resserré ici à huit alinéas, garde ce qu'il écrit.
    decret = {g: v for (effet, article, g), v in table.items() if article == "D161-2-1-9"}
    assert decret[1900] == (1951.5, 60.0) and decret[1955] == (1961.667, 62.0)
    assert decret[1964] == (1965, 63.0) and decret[1968] == (2100, 64.0)


def test_une_version_ne_recouvre_que_les_mois_qu_elle_nomme():
    """Une version qui ne parle que de janvier-février ne réécrit pas l'année.

    La clé de janvier d'une table en escalier ne dit pas si la version nomme
    l'année entière ou ses premiers mois : lue au mois, elle le sait, et une
    coupure posée par une version antérieure sur le reste de l'année survit.
    """
    module = _charger_script("dila_legi_parametres_retraite", "scripts", "fetch",
                             "dila_legi_parametres_retraite.py")
    ancienne = ("1° Soixante ans pour les assurés nés avant le 1er juillet 1951 ; "
                "2° Soixante ans et quatre mois pour les assurés nés entre le "
                "1er juillet 1951 et le 31 décembre 1951 inclus ;")
    partielle = ("1° Soixante ans et deux mois pour les assurés nés entre le "
                 "1er janvier 1951 et le 28 février 1951 ;")
    table = module.age_ouverture([("2011-07-01", ancienne), ("2012-01-01", partielle)])
    assert table[1951] == 60.17 and table[1951.167] == 60.0 and table[1951.5] == 60.33


def test_une_version_s_applique_a_sa_date_d_effet():
    """Consolidée au 31 décembre 2025, la loi vaut au 1er septembre 2026."""
    module = _charger_script("dila_legi_parametres_retraite", "scripts", "fetch",
                             "dila_legi_parametres_retraite.py")
    assert module.date_effet("2025-12-31", L161_17_2_DE_2025) == "2026-09-01"
    assert module.date_effet("2023-09-01", D161_2_1_9_DE_2023) == "2023-09-01"
    # Sans note, la date de début ; une note antérieure ne recule jamais.
    assert module.date_effet("2007-04-27", "II.-Pour les pensions") == "2007-04-27"
    assert module.date_effet(
        "2026-01-01", "s'appliquent aux pensions prenant effet à compter du "
        "1er janvier 2004.") == "2026-01-01"


def test_la_carriere_longue_se_lit_par_generation_dans_le_ii():
    """Le II de D. 351-1-1 écrit la borne des vingt ans par substitution.

    « le nombre : “ soixante-deux ” est remplacé par le nombre : “ soixante ” »,
    « les mots : “ soixante-deux ans ” sont remplacés par les mots : “ l'âge
    prévu à l'article L. 161-17-2 minoré de deux ans et six mois ” »,
    « remplacés respectivement par les mots : “soixante ans et neuf mois” et
    “soixante ans et huit mois” » — trois formes, résolues contre la table
    d'âge en vigueur à la date d'effet du décret. Après la dernière génération
    adaptée, la règle générale reprend.
    """
    module = _charger_script("dila_legi_parametres_retraite", "scripts", "fetch",
                             "dila_legi_parametres_retraite.py")
    decret_2026 = (
        "Conformément à l'article 4 du décret n° 2026-345 du 7 mai 2026, ces "
        "dispositions s'appliquent aux pensions prenant effet à compter du 1 er "
        "septembre 2026. I. - Pour les assurés qui justifient d'une durée "
        "d'assurance cotisée au moins égale à celle prévue au deuxième alinéa "
        "de l'article L. 351-1, l'âge prévu au premier alinéa de l'article "
        "L. 351-1 est abaissé : 1° A cinquante-huit ans pour les assurés qui "
        "ont débuté leur activité avant l'âge de seize ans ; 2° A soixante ans "
        "pour les assurés qui ont débuté leur activité avant l'âge de dix-huit "
        "ans ; 3° A soixante-deux pour les assurés qui ont débuté leur activité "
        "avant l'âge de vingt ans ; 4° A soixante-trois ans pour les assurés "
        "qui ont débuté leur activité avant l'âge de vingt-et-un ans. II. - Les "
        "dispositions du 3° du I s'appliquent aux assurés nés entre le "
        "1er septembre 1961 et le 31 décembre 1970 sous réserve des adaptations "
        "suivantes : 1° Pour les assurés nés entre le 1er septembre 1961 et "
        "31 août 1963 inclus, le nombre : “ soixante-deux ” est remplacé par le "
        "nombre : “ soixante ” ; 2° Pour les assurés nés entre le 1er septembre "
        "1963 et le 31 décembre 1963 inclus et pour les assurés nés entre le "
        "1 er janvier 1966 et le 31 décembre 1969 inclus, les mots : “ "
        "soixante-deux ans ” sont remplacés par les mots : “ l'âge prévu à "
        "l'article L. 161-17-2 minoré de deux ans et six mois ” ; 3° Pour les "
        "assurés nés en 1964, les mots : “soixante-deux ans” sont remplacés par "
        "les mots : “soixante ans et six mois” ; 4° Pour les assurés nés entre "
        "le 1 er janvier 1965 et le 30 novembre 1965 inclus et pour les assurés "
        "nés entre le 1 er décembre et le 31 décembre 1965 inclus, les mots : "
        "“soixante-deux ans” sont remplacés respectivement par les mots : "
        "“soixante ans et neuf mois” et “soixante ans et huit mois” ; 5° Pour "
        "les assurés nés en 1970, les mots : “ soixante-deux ans ” sont "
        "remplacés par les mots : “ soixante-et-un ans et neuf mois ”."
    )
    versions_age = [("2025-12-31", L161_17_2_DE_2025), ("2023-09-01", D161_2_1_9_DE_2023)]
    portes = module.carriere_longue([("2026-09-01", decret_2026)], versions_age)
    assert all(p["entree_en_vigueur"] == "2026-09-01" for p in portes)
    generales = {p["age_debut_maximum"]: p["age_depart"]
                 for p in portes if p["generation"] == 1900}
    assert generales == {16: 58.0, 18: 60.0, 20: 62.0, 21: 63.0}
    par_generation = {p["generation"]: p["age_depart"]
                      for p in portes if p["generation"] != 1900}
    assert par_generation == {
        1961.667: 60.0,    # « soixante »
        1963.667: 60.25,   # 62 ans 9 mois − 2 ans 6 mois
        1964: 60.5,        # « soixante ans et six mois »
        1965: 60.75, 1965.917: 60.67,   # « respectivement »
        1966: 60.75, 1967: 61.0, 1968: 61.25, 1969: 61.5,   # âge suspendu − 2,5
        1970: 61.75,       # « soixante-et-un ans et neuf mois »
        1971: 62.0,        # la règle générale reprend
    }
    assert all(p["age_debut_maximum"] == 20 for p in portes if p["generation"] != 1900)
    # Chaque adaptation vaut jusqu'à la suivante ; la règle générale, et celle
    # qui reprend après la dernière adaptation, sans fin ; et plus de durée
    # d'assurance majorée depuis 2012.
    assert {p["generation"]: p["generation_fin"]
            for p in portes if p["generation"] != 1900} == {
        1961.667: 1963.667, 1963.667: 1964, 1964: 1965, 1965: 1965.917,
        1965.917: 1966, 1966: 1967, 1967: 1968, 1968: 1969, 1969: 1970,
        1970: 1971, 1971: 2100,
    }
    assert all(p["generation_fin"] == 2100 for p in portes if p["generation"] == 1900)
    assert all(p["trimestres_assurance_supplementaires"] is None for p in portes)

    # Une version qui ne change aucune porte n'ouvre pas de date d'effet.
    portes = module.carriere_longue(
        [("2026-09-01", decret_2026),
         ("2026-10-01", decret_2026.replace("1 er septembre 2026", "1er octobre 2026"))],
        versions_age)
    assert {p["entree_en_vigueur"] for p in portes} == {"2026-09-01"}
    # Une version se lit à sa date d'effet — celle de la note quand elle en
    # porte une, sinon celle de la base.
    ancienne = decret_2026.replace("1 er septembre 2026", "1er novembre 2012")
    lues = module.carriere_longue([("2012-11-01", ancienne)], versions_age)
    assert lues and {p["entree_en_vigueur"] for p in lues} == {"2012-11-01"}


def test_les_portes_de_2011_se_lisent_generation_par_generation():
    """Le décret de 2010 groupe les portes sous « Pour les assurés nés … : ».

    Le chapeau majore la durée requise de huit trimestres ; chaque porte y
    renvoie, la minore, ou demande la durée nue. Le 3° finit sur un point
    avant le 4°, et le décret de 2003 vaut à compter du 1er janvier 2004 sans
    que la base porte la note : les deux sont lus.
    """
    module = _charger_script("dila_legi_parametres_retraite", "scripts", "fetch",
                             "dila_legi_parametres_retraite.py")
    chapeau = (
        "L'âge prévu au premier alinéa de l'article L. 351-1 est abaissé, en "
        "application de l'article L. 351-1-1, pour les assurés qui justifient "
        "d'une durée minimale d'assurance au moins égale à la limite fixée en "
        "application du deuxième alinéa de l'article L. 351-1 majorée de huit "
        "trimestres : ")
    portes = (
        "1° A cinquante-six ans pour les assurés justifiant d'une durée "
        "d'assurance au moins égale à la durée minimale mentionnée au premier "
        "alinéa du présent article et ayant débuté leur activité avant l'âge "
        "de seize ans ; 2° A cinquante-huit ans{mois} pour les assurés "
        "justifiant d'une durée d'assurance au moins égale à la durée minimale "
        "mentionnée au premier alinéa du présent article, minorée de quatre "
        "trimestres, et ayant débuté leur activité avant l'âge de seize ans ; "
        "3° A cinquante-neuf ans{mois} pour les assurés justifiant d'une durée "
        "d'assurance au moins égale à la limite fixée en application du "
        "deuxième alinéa de l'article L. 351-1 et ayant débuté leur activité "
        "avant l'âge de dix-sept ans.")
    texte_2011 = (
        "Décret n° 2010-1734 du 30 décembre 2010 art. 11 : Ces dispositions "
        "sont applicables aux pensions prenant effet à compter du 1er juillet "
        "2011. " + chapeau
        + "I. ― Pour les assurés nés avant le 1er juillet 1951 : "
        + portes.format(mois="")
        + " II. ― Pour les assurés nés en 1953 : " + portes.format(mois=" et quatre mois")
        + " 4° A soixante ans pour les assurés justifiant d'une durée d'assurance "
        "au moins égale à la limite fixée en application du deuxième alinéa de "
        "l'article L. 351-1 et ayant débuté leur activité avant l'âge de dix-huit ans")
    lues = module.carriere_longue([("2011-07-01", texte_2011)])
    assert {p["entree_en_vigueur"] for p in lues} == {"2011-07-01"}
    assert {(p["generation"], p["age_debut_maximum"], p["age_depart"],
             p["trimestres_supplementaires"]) for p in lues} == {
        (1900, 16, 56.0, 8), (1900, 16, 58.0, 4), (1900, 17, 59.0, 0),
        (1953, 16, 56.0, 8), (1953, 16, 58.33, 4), (1953, 17, 59.33, 0),
        (1953, 18, 60.0, 0),
    }
    # 2003 : pas d'en-tête, pas de note ; la date d'effet vient du décret.
    lues = module.carriere_longue([("2003-10-31", chapeau + portes.format(mois=""))])
    assert {p["entree_en_vigueur"] for p in lues} == {"2004-01-01"}
    assert len(lues) == 3 and all(p["generation"] == 1900 for p in lues)


def test_chaque_porte_dit_les_generations_qu_elle_couvre_et_la_duree_d_assurance():
    """Les rédactions de 2010 et de 2012 de D. 351-1-1 nomment les générations
    de chaque bloc de portes : « Pour les assurés nés en 1953 : » ne vaut que
    pour 1953, et la porte des débuts avant dix-sept ans, à cinquante-neuf ans
    et huit mois, que le décret du 2 juillet 2012 (LEGIARTI000026139949) donne
    aux nés de 1953, ne s'ouvre pas à ceux de 1954. Le récupérateur ne lisait
    que la première génération du bloc, et le moteur étendait la porte à
    toutes les suivantes : il lit aussi la première qu'il ne couvre plus,
    2100 quand le bloc vaut « à compter du 1er janvier 1960 » ou qu'il est la
    règle générale. Et les rédactions de 2003 et de 2010 n'ouvrent la carrière
    longue qu'à qui justifie, tous régimes, « d'une durée minimale d'assurance
    ou de périodes reconnues équivalentes au moins égale à la limite [...]
    majorée de huit trimestres » (LEGIARTI000006736521, LEGIARTI000023397567) :
    le chapeau le dit, chaque porte le porte ; la rédaction de 2012 ne le dit
    plus, ni aucune depuis."""
    module = _charger_script("dila_legi_parametres_retraite", "scripts", "fetch",
                             "dila_legi_parametres_retraite.py")
    chapeau = (
        "L'âge prévu au premier alinéa de l'article L. 351-1 est abaissé, en "
        "application de l'article L. 351-1-1, pour les assurés qui justifient, "
        "dans le régime général et, le cas échéant, dans un ou plusieurs autres "
        "régimes obligatoires, d'une durée minimale d'assurance ou de périodes "
        "reconnues équivalentes au moins égale à la limite fixée en application "
        "du deuxième alinéa de l'article L. 351-1 majorée de huit trimestres : ")

    def porte(age, minoree, debut):
        return (f"A {age} pour les assurés justifiant d'une durée d'assurance ayant "
                "donné lieu à cotisations à leur charge au moins égale à la durée "
                f"minimale mentionnée au premier alinéa du présent article{minoree} et "
                f"ayant débuté leur activité avant l'âge de {debut} ans")

    texte_2011 = (
        "Décret n° 2010-1734 du 30 décembre 2010 art. 11 : Ces dispositions sont "
        "applicables aux pensions prenant effet à compter du 1er juillet 2011. "
        + chapeau
        + "I. ― Pour les assurés nés avant le 1er juillet 1951 : 1° "
        + porte("cinquante-six ans", "", "seize") + " ; 2° "
        + porte("cinquante-huit ans", ", minorée de quatre trimestres,", "seize")
        + " ; V. ― Pour les assurés nés en 1954 : 1° "
        + porte("cinquante-six ans", "", "seize") + " ; 2° "
        + porte("cinquante-huit ans et huit mois", ", minorée de quatre trimestres,",
                "seize")
        + " ; XI. ― Pour les assurés nés à compter du 1er janvier 1960 : 1° "
        + porte("cinquante-huit ans", "", "seize") + ".")
    lues = module.carriere_longue([("2011-07-01", texte_2011)])
    assert {(p["generation"], p["generation_fin"], p["age_depart"]) for p in lues} == {
        (1900, 1951.5, 56.0), (1900, 1951.5, 58.0),
        (1954, 1955, 56.0), (1954, 1955, 58.67),
        (1960, 2100, 58.0),
    }
    assert all(p["trimestres_assurance_supplementaires"] == 8 for p in lues)

    texte_2012 = (
        "I.-L'âge prévu au premier alinéa de l'article L. 351-1 est abaissé, en "
        "application de l'article L. 351-1-1, à soixante ans, pour les assurés qui "
        "justifient d'une durée d'assurance cotisée, entendue comme la durée "
        "d'assurance accomplie dans le régime général et, le cas échéant, dans un "
        "ou plusieurs autres régimes obligatoires et ayant donné lieu à "
        "cotisations à leur charge, au moins égale à celle prévue au deuxième "
        "alinéa de l'article L. 351-1 et qui ont débuté leur activité avant l'âge "
        "de vingt ans. II.-L'âge prévu au premier alinéa de l'article L. 351-1 est "
        "abaissé, en application de l'article L. 351-1-1, pour les assurés qui "
        "justifient d'une durée d'assurance cotisée [...] au moins égale aux seuils "
        "définis ci-après : A.-Pour les assurés nés en 1952 : A cinquante-neuf ans "
        "et quatre mois pour les assurés justifiant d'une durée d'assurance cotisée "
        "au moins égale à celle prévue au deuxième alinéa de l'article L. 351-1 et "
        "ayant débuté leur activité avant l'âge de dix-sept ans ; B.-Pour les "
        "assurés nés en 1953 : 3° A cinquante-neuf ans et huit mois pour les "
        "assurés justifiant d'une durée d'assurance cotisée au moins égale à celle "
        "prévue au deuxième alinéa de l'article L. 351-1 et ayant débuté leur "
        "activité avant l'âge de dix-sept ans ; I.-Pour les assurés nés à compter "
        "du 1er janvier 1960 : A cinquante-huit ans pour les assurés justifiant "
        "d'une durée d'assurance cotisée au moins égale à celle prévue au deuxième "
        "alinéa de l'article L. 351-1 majorée de huit trimestres et ayant débuté "
        "leur activité avant l'âge de seize ans.")
    lues = module.carriere_longue([("2012-11-01", texte_2012)])
    assert {(p["generation"], p["generation_fin"], p["age_debut_maximum"],
             p["age_depart"], p["trimestres_supplementaires"]) for p in lues} == {
        (1900, 2100, 20, 60.0, 0),
        (1952, 1953, 17, 59.33, 0),
        (1953, 1954, 17, 59.67, 0),
        (1960, 2100, 16, 58.0, 8),
    }
    assert all(p["trimestres_assurance_supplementaires"] is None for p in lues)

    # 2003 : la règle générale seule, sans fin, sous la durée majorée.
    lues = module.carriere_longue([("2003-10-31", chapeau + "1° " + porte(
        "cinquante-six ans", "", "seize") + ".")])
    assert [(p["generation"], p["generation_fin"], p["trimestres_assurance_supplementaires"])
            for p in lues] == [(1900, 2100, 8)]


def test_lecture_d_un_classeur_excel_97():
    """Le décodage des nombres RK, seul endroit où une erreur de bit se cache.

    Il n'y a pas de classeur au dépôt — data/brut/ n'est pas versionné — mais
    le décodage des nombres RK, lui, se contrôle seul : c'est le seul endroit
    du lecteur où une erreur de bit passerait pour une valeur plausible.
    """
    module = _charger_script("lecture_xls", "scripts", "fetch", "lecture_xls.py")
    # Entier codé sur 30 bits, drapeau « entier » à 1.
    assert module._rk((1234 << 2) | 0b10) == pytest.approx(1234.0)
    # Le même, avec le drapeau « centième ».
    assert module._rk((1234 << 2) | 0b11) == pytest.approx(12.34)
    # Un double tronqué : 0,5 s'écrit exactement sur les 30 bits de poids fort.
    import struct
    brut = struct.unpack("<Q", struct.pack("<d", 0.5))[0] >> 32
    assert module._rk(brut & 0xFFFFFFFC) == pytest.approx(0.5)


# -- barèmes du point, lus chez la fédération Agirc-Arrco ---------------------

#: Deux lignes de la table de l'Agirc, prises de part et d'autre du passage à
#: l'ancien franc — c'est le seul endroit du document où une conversion fautive
#: se voie, et son évolution publiée le dit : 1,52 NF après 142,00 anciens
#: francs, soit les 7,04 % imprimés en regard.
TABLE_AGIRC = """1960 0,21 NF 5,00% 0,220 NF 4,76% 10,30% 1,52 NF 7,04%
1959 19,00 F 5,56% 20,00 F 5,26% 13,00% 142,00 F 9,23%
Agirc
-
Valeurs de point et salaires de référence
"""


def test_la_valeur_du_point_retenue_est_celle_du_31_decembre():
    """Deux valeurs dans l'année : c'est la seconde qui vaut, et en euros."""
    module = _charger_script("agirc_arrco_valeurs_point", "scripts", "fetch",
                             "agirc_arrco_valeurs_point.py")
    valeurs, griefs = module.table_avec_monnaie(TABLE_AGIRC)
    assert griefs == []
    # 20,00 anciens francs de juillet 1959, et non les 19,00 de janvier.
    assert valeurs[(1959, "valeur_service")] == pytest.approx(20.0 / 100 / 6.55957)
    assert valeurs[(1959, "salaire_reference")] == pytest.approx(142.0 / 100 / 6.55957)
    # 1960 est en nouveaux francs : cent fois moins de division.
    assert valeurs[(1960, "valeur_service")] == pytest.approx(0.220 / 6.55957)
    assert valeurs[(1960, "salaire_reference")] == pytest.approx(1.52 / 6.55957)


def test_une_evolution_publiee_qui_ne_se_retrouve_pas_arrete_le_recuperateur():
    """Le document publie ses hausses : c'est lui qui contrôle sa propre lecture."""
    module = _charger_script("agirc_arrco_valeurs_point", "scripts", "fetch",
                             "agirc_arrco_valeurs_point.py")
    fausse = TABLE_AGIRC.replace("1,52 NF 7,04%", "1,62 NF 7,04%")
    _, griefs = module.table_avec_monnaie(fausse)
    assert any("salaire de référence" in grief for grief in griefs)


def test_une_annee_sans_decision_garde_la_valeur_precedente():
    """1953 et 1954 n'ont pas de valeur de point : celle de 1952 reste en vigueur."""
    module = _charger_script("agirc_arrco_valeurs_point", "scripts", "fetch",
                             "agirc_arrco_valeurs_point.py")
    valeurs, _ = module.table_avec_monnaie(
        "1953 2,00% 78,00 F 2,63%\n"
        "1952 12,00 F 9,09% 12,50 F 4,17% 22,50% 76,00 F 20,63%\n"
    )
    assert valeurs[(1953, "valeur_service")] == valeurs[(1952, "valeur_service")]
    assert valeurs[(1953, "salaire_reference")] == pytest.approx(78.0 / 100 / 6.55957)


def test_une_table_sans_intitule_qui_redonne_les_memes_annees_n_est_pas_une_suite():
    """Après l'Arrco vient sa série reconstituée, sans intitulé et sur les mêmes années.

    Une table longue déborde bien sur une page sans intitulé — c'est le cas de
    l'Agirc —, mais une page qui revient sur une année déjà lue n'est pas une
    suite : c'est une autre table.
    """
    module = _charger_script("agirc_arrco_valeurs_point", "scripts", "fetch",
                             "agirc_arrco_valeurs_point.py")
    pages = [
        "2018 1,2588 €\nArrco\n-\nValeurs de point et salaires de référence\n",
        "2018 3,30% 16,7226 €\nSérie reconstituée\n",
        "2017 1,2513 €\n",
    ]
    assert module.table_de("Arrco", pages) == pages[0]


def test_l_annee_suivante_ne_se_reconduit_pas_avant_d_avoir_commence():
    """La compilation de novembre 2025 laissait 2026, l'année en cours, sans sa
    décision : la valeur en vigueur se reconduisait. Celle de novembre 2026
    imprime la décision de l'année ; reconduire dès octobre la valeur de 2027,
    année qui n'a pas commencé, y présumerait un gel au 1er novembre 2027."""
    module = _charger_script("agirc_arrco_valeurs_point", "scripts", "fetch",
                             "agirc_arrco_valeurs_point.py")
    service = {2024: 1.4386, 2025: 1.4386}
    assert module.valeur_en_cours(service, 2026) == {
        "agirc_arrco|2026|valeur_service": 1.4386}
    service[2026] = 1.4587
    assert module.valeur_en_cours(service, 2026) == {}
    assert module.valeur_en_cours(service, 2027) == {
        "agirc_arrco|2027|valeur_service": 1.4587}


# -- valeurs du point du RAFP, lues chez l'ERAFP -----------------------------

#: Le tableau de l'ERAFP, tel que le PDF le rend : trois lignes par tranche, et
#: une année à deux colonnes quand la valeur change en cours d'année.
TABLEAU_RAFP = """Évolution de la valeur d'acquisition depuis 2005
Année 2005 2006
En euros 1 1,017
Variation — + 1,7 %
Évolution de la valeur de service depuis 2005
Année 2015 Jusqu'au 31
mars 2016
À partir du 1er
avril 2016 2017
En euros 0,04465 0,04465 0,04474 0,04487
Variation — — + 0,2 % + 0,3%
"""


def test_l_annee_a_deux_valeurs_est_rendue_par_la_seconde():
    """2016 : la valeur de service change au 1er avril, celle du 31 décembre vaut."""
    module = _charger_script("erafp_valeurs_point", "scripts", "fetch",
                             "erafp_valeurs_point.py")
    service, griefs = module.lire_tableau(TABLEAU_RAFP,
                                          "Évolution de la valeur de service")
    assert griefs == []
    assert service[2016] == pytest.approx(0.04474)
    assert service[2017] == pytest.approx(0.04487)
    # La valeur d'acquisition de 2005 est un euro rond, sans décimale : elle se
    # lit quand même.
    acquisition, _ = module.lire_tableau(TABLEAU_RAFP,
                                         "Évolution de la valeur d'acquisition")
    assert acquisition[2005] == pytest.approx(1.0)


def test_une_valeur_du_rafp_recopiee_ne_passe_pas_le_controle():
    """C'est ainsi que l'erreur de 2021 s'est vue : + 0,4 % ne mène pas de x à x."""
    module = _charger_script("erafp_valeurs_point", "scripts", "fetch",
                             "erafp_valeurs_point.py")
    recopiee = TABLEAU_RAFP.replace("En euros 1 1,017", "En euros 1 1")
    _, griefs = module.lire_tableau(recopiee, "Évolution de la valeur d'acquisition")
    assert any("hausse publiée" in grief for grief in griefs)


# -- deux tables de plus, lues dans le code de la sécurité sociale ------------


def test_la_duree_de_proratisation_se_lit_dans_l_article():
    """R. 351-6 II écrit sa table en toutes lettres, génération par génération."""
    module = _charger_script("dila_legi_parametres_retraite", "scripts", "fetch",
                             "dila_legi_parametres_retraite.py")
    texte = (
        "II.-Pour les pensions prenant effet après le 31 décembre 2003, la durée "
        "maximum d'assurance est fixée à : 150 trimestres pour les assurés nés "
        "avant 1944 ; 152 trimestres pour les assurés nés en 1944 ; 154 "
        "trimestres pour les assurés nés en 1945."
    )
    assert module.duree_proratisation([("2007-04-27", texte)]) == {
        1900: 150.0, 1944: 152.0, 1945: 154.0,
    }


def test_l_assiette_du_trimestre_se_lit_dans_l_article():
    """R. 351-9 date ses périodes de deux façons, et l'une commence l'année d'après."""
    module = _charger_script("dila_legi_parametres_retraite", "scripts", "fetch",
                             "dila_legi_parametres_retraite.py")
    texte = (
        "Pour la période comprise entre le 1er janvier 1972 et le 31 décembre "
        "2013, il y a lieu de retenir autant de trimestres que le salaire annuel "
        "représente de fois le montant du salaire minimum de croissance calculé "
        "sur la base de 200 heures. "
        "Pour la période postérieure au 31 décembre 2013, il y a lieu de retenir "
        "autant de trimestres que ce salaire calculé sur la base de 150 heures."
    )
    assert module.heures_par_trimestre([("2014-03-21", texte)]) == {
        1972: 200.0, 2014: 150.0,
    }


# -- le Journal officiel, là où il porte lui-même la valeur ------------------


def test_le_smic_se_lit_dans_le_decret_qui_le_releve():
    """Date d'EFFET, monnaie, métropole : trois pièges dans une phrase."""
    module = _charger_script("dila_legi_smic", "scripts", "fetch",
                             "dila_legi_smic.py")
    metropole = (
        "Décret n° 96-571 du 26 juin 1996 portant relèvement du salaire minimum "
        "de croissance A compter du 1er juillet 1996, pour les catégories de "
        "travailleurs intéressées par l'article L. 131-2 du code du travail, le "
        "montant du salaire minimum de croissance est porté à 37,91 F de l'heure "
        "en métropole, dans les départements d'outre-mer."
    )
    mayotte = (
        "Décret du 20 décembre 2016 A compter du 1er janvier 2017, le montant du "
        "salaire minimum de croissance est porté à 7,44 € de l'heure à Mayotte."
    )
    par_date = module.relevements([("1996-06-28", metropole), ("2016-12-22", mayotte)])
    # La date du décret — 26 juin — ne doit pas prendre la place de son effet.
    assert list(par_date) == [__import__("datetime").date(1996, 7, 1)]
    assert par_date[__import__("datetime").date(1996, 7, 1)] == pytest.approx(
        37.91 / 6.55957)


#: L'article 3 du décret n° 2001-554 du 28 juin 2001, tel que la base LEGI le
#: porte (LEGIARTI000006661546, en vigueur du 29 juin 2001 au 1er juillet 2002)
#: et le Journal officiel (JORFARTI000002428309, « 6,67 Euro »), lu le
#: 6 novembre 2026 : la valeur en euros du SMIC du 1er janvier 2002.
ARTICLE_3_DU_DECRET_2001_554 = (
    "Décret n°2001-554 du 28 juin 2001 portant relèvement du salaire minimum "
    "de croissance A compter du 1er janvier 2002, pour les catégories de "
    "travailleurs mentionnées à l'article L. 131-2 du code du travail, la "
    "valeur en euros du salaire minimum de croissance fixé ci-dessus à "
    "l'article 1er est de 6,67 euros de l'heure en métropole, à "
    "Saint-Pierre-et-Miquelon et dans les départements d'outre-mer."
)


def test_le_filtre_garde_l_article_qui_convertit_le_smic_en_euros():
    """« la valeur en euros du salaire minimum de croissance fixé ci-dessus […]
    est de 6,67 euros » ne dit pas « est porté à » : le filtre qui n'attrape que
    cette tournure laissait l'année de la bascule sans son texte."""
    import subprocess

    module = _charger_script("dila_legi_smic", "scripts", "fetch",
                             "dila_legi_smic.py")
    entree = (
        '<?xml version="1.0"?><ARTICLE><DATE_DEBUT>2001-06-29</DATE_DEBUT>'
        f"<CONTENU>{ARTICLE_3_DU_DECRET_2001_554}</CONTENU></ARTICLE>"
        '<?xml version="1.0"?><ARTICLE><DATE_DEBUT>2001-06-29</DATE_DEBUT>'
        "<CONTENU>Le minimum garanti est fixé à 2,91 euros.</CONTENU></ARTICLE>"
        '<?xml version="1.0"?>\n'
    )
    sortie = subprocess.run(
        [sys.executable, "-X", "utf8", "-c", module.FILTRE], input=entree.encode(),
        capture_output=True, check=True).stdout.decode("utf-8")
    versions = module._analyser(sortie)
    assert [debut for debut, _ in versions] == ["2001-06-29"]
    assert "est de 6,67 euros de l'heure" in versions[0][1]


def test_l_annee_de_la_bascule_a_l_euro_se_lit_dans_l_article_de_conversion():
    """6,67 € au 1er janvier 2002 : un arrondi, pas la conversion de 43,72 F.

    Le dernier décret de relèvement est en francs — 43,72 F, soit 6,6651 € —
    quand le SMIC opposable en 2002 est de 6,67 €. Le texte qui fixe cette
    valeur est l'article 3 du même décret (« A compter du 1er janvier 2002 […]
    la valeur en euros du salaire minimum de croissance fixé ci-dessus à
    l'article 1er est de 6,67 euros de l'heure ») : lu, il donne 2002 ; absent,
    l'année n'est pas devinée.
    """
    from datetime import date

    module = _charger_script("dila_legi_smic", "scripts", "fetch",
                             "dila_legi_smic.py")
    par_date = module.relevements([("2001-06-29", ARTICLE_3_DU_DECRET_2001_554)])
    assert par_date == {date(2002, 1, 1): pytest.approx(6.67)}

    francs = {date(2000, 7, 1): 6.405908, date(2001, 7, 1): 6.665071,
              date(2002, 7, 1): 6.83}
    sans_conversion = module.serie_annuelle(francs)
    assert 2002 not in sans_conversion
    assert sans_conversion[2003] == pytest.approx(6.83)

    avec_conversion = module.serie_annuelle({**francs, **par_date})
    assert avec_conversion[2001] == pytest.approx(6.405908)
    assert avec_conversion[2002] == pytest.approx(6.67)
    assert avec_conversion[2003] == pytest.approx(6.83)


def test_les_releves_en_cours_d_annee_sont_ceux_qui_ne_tombent_pas_un_1er_janvier():
    """Le barème du 1er janvier va à ``smic_horaire.csv`` ; les autres, à partir
    de juillet 1998 (action 130, décision 13), au fichier des relèvements."""
    from datetime import date

    module = _charger_script("dila_legi_smic", "scripts", "fetch",
                             "dila_legi_smic.py")
    releves = module.releves_en_cours_d_annee({
        date(1997, 7, 1): 6.011065, date(1998, 7, 1): 6.131499,
        date(2002, 1, 1): 6.67, date(2002, 7, 1): 6.83,
    })
    assert releves == {date(1998, 7, 1): pytest.approx(6.131499),
                       date(2002, 7, 1): pytest.approx(6.83)}


def test_les_releves_certifies_se_lisent_dans_le_fichier_brut(verificateur, tmp_path,
                                                              monkeypatch):
    (tmp_path / "dila_legi_smic.json").write_text(json.dumps({
        "serie": {"2002": 6.67},
        "releves": {"2002-07-01": 6.83}}), encoding="utf-8")
    monkeypatch.setattr(verificateur, "BRUT", tmp_path)
    assert verificateur.source_smic_releves() == {("2002-07-01",): 6.83}
    assert verificateur.source_smic() == {("2002",): 6.67}


def test_une_cle_date_effet_en_dates_iso_se_trie_et_se_certifie(verificateur, tmp_path):
    """``date_effet`` est une clé numérique ailleurs (une année décimale) ; le
    fichier des relèvements du SMIC y met des dates ISO, « 1998-07-01 », que le
    tri ne savait pas lire."""
    chemin = tmp_path / "releves.csv"
    chemin.write_text(
        "# en-tête\ndate_effet,smic_horaire,fiabilite\n"
        "2002-07-01,6.830000,haute\n1998-07-01,6.131499,haute\n", encoding="utf-8")
    certification = verificateur.Certification(
        nom="releves", chemin=chemin, cles=("date_effet",), colonne="smic_horaire",
        source=lambda: {("1998-07-01",): 6.131499, ("2002-07-01",): 6.83},
        origine="essai", decimales=6, tolerance=5e-7)
    messages, _ = certification.confronter(appliquer=True)
    assert "2 identiques, 0 corrigées, 0 ajoutées" in messages[0]
    assert chemin.read_text(encoding="utf-8").splitlines() == [
        "# en-tête", "date_effet,smic_horaire,fiabilite",
        "1998-07-01,6.131499,certifiee", "2002-07-01,6.830000,certifiee"]


def test_le_smic_de_2002_est_certifie_au_texte():
    """Les deux lignes de 2002, que la transcription d'OpenFisca portait seule.

    - 1er janvier 2002 : « la valeur en euros du salaire minimum de croissance
      fixé ci-dessus à l'article 1er est de 6,67 Euro de l'heure en métropole »
      (décret n° 2001-554, article 3, JORFARTI000002428309) ;
    - 1er juillet 2002 : « le montant du salaire minimum de croissance est porté
      à 6,83 EUR de l'heure en métropole » (décret n° 2002-941, article 1er,
      JORFARTI000002416035).
    """
    racine = Path(__file__).resolve().parents[1] / "data" / "reference" / "macro"

    def lignes(nom: str) -> list[dict]:
        with (racine / nom).open(encoding="utf-8", newline="") as flux:
            return list(csv.DictReader(l for l in flux if not l.lstrip().startswith("#")))

    barème = {l["annee"]: l for l in lignes("smic_horaire.csv")}
    assert float(barème["2002"]["smic_horaire"]) == pytest.approx(6.67, abs=5e-7)
    assert barème["2002"]["fiabilite"] == "certifiee"
    releves = {l["date_effet"]: l for l in lignes("smic_horaire_releves.csv")}
    assert float(releves["2002-07-01"]["smic_horaire"]) == pytest.approx(6.83, abs=5e-7)
    assert releves["2002-07-01"]["fiabilite"] == "certifiee"
    # Le barème du 1er janvier 2003 est celui du 1er juillet 2002 : une valeur,
    # deux fichiers, le même texte.
    assert float(barème["2003"]["smic_horaire"]) == pytest.approx(6.83, abs=5e-7)


def test_le_point_d_indice_gele_reconduit_sa_derniere_version():
    """Une année sans version n'est pas un trou : le point a été gelé six ans."""
    from datetime import date

    module = _charger_script("dila_legi_point_indice", "scripts", "fetch",
                             "dila_legi_point_indice.py")
    serie = module.serie_annuelle({
        date(2010, 7, 9): 5556.35,
        date(2016, 7, 1): 5589.69,
    })
    assert serie[2011] == pytest.approx(55.5635)
    assert serie[2016] == pytest.approx(55.5635)   # gel de 2010 à 2016
    assert serie[2017] == pytest.approx(55.8969)


def test_le_traitement_de_l_indice_100_se_lit_en_francs_puis_en_euros():
    """« 33 990 F » puis « 5 181,75 » : le Journal officiel aère ses milliers."""
    from datetime import date

    module = _charger_script("dila_legi_point_indice", "scripts", "fetch",
                             "dila_legi_point_indice.py")
    versions = module.versions_datees([
        ("2001-09-29", "Décret n° 85-1148 du 24 octobre 1985 La valeur annuelle "
                       "du traitement afférent à l'indice 100 majoré est fixée à "
                       "33 990 F"),
        ("2002-01-01", "Décret n° 85-1148 du 24 octobre 1985 La valeur annuelle "
                       "du traitement afférent à l'indice 100 majoré est fixée à "
                       "5 181,75 "),
    ])
    assert versions[date(2001, 9, 29)] == pytest.approx(33990 / 6.55957)
    assert versions[date(2002, 1, 1)] == pytest.approx(5181.75)


def test_les_annees_du_salaire_de_reference_se_lisent_en_toutes_lettres():
    """« Vingt et une années » : le féminin, et la cible dans un autre alinéa."""
    module = _charger_script("dila_legi_parametres_retraite", "scripts", "fetch",
                             "dila_legi_parametres_retraite.py")
    texte = (
        "I.-Les durées de vingt-cinq années fixées aux premier et troisième "
        "alinéas de l'article R. 351-29 sont applicables aux assurés nés après "
        "1947, quelle que soit la date d'effet de leur pension. "
        "II.-Le nombre d'années mentionné aux premier et troisième alinéas de "
        "l'article R. 351-29 est de : Dix années pour l'assuré né avant le "
        "1er janvier 1934 ; Vingt et une années pour l'assuré né en 1944 ; "
        "Vingt-quatre années pour l'assuré né en 1947."
    )
    assert module.annees_salaire_reference([("2007-04-27", texte)]) == {
        1900: 10.0, 1944: 21.0, 1947: 24.0, 1948: 25.0,
    }


def test_la_decote_de_la_fonction_publique_se_lit_dans_le_tableau_de_la_loi():
    """Le tableau est rendu à plat, et sa dernière ligne perd ses repères."""
    module = _charger_script("dila_legi_decote_fonction_publique", "scripts", "fetch",
                             "dila_legi_decote_fonction_publique.py")
    texte = (
        "III. - Jusqu'au 31 décembre 2019, sont fixés comme indiqué dans le "
        "tableau suivant : I : 2006 II : 0,125 % III : Limite d'âge moins 16 "
        "trimestres I : 2007 II : 0,25 % III : Limite d'âge moins 14 trimestres "
        "2019 1,25 % Limite d'âge moins 1 trimestre"
    )
    table = module.montee_en_charge([("2004-01-01", texte)])
    assert table[2006] == {"coefficient": 0.00125, "trimestres_avant_limite": 16.0}
    assert table[2007] == {"coefficient": 0.0025, "trimestres_avant_limite": 14.0}
    # La dernière ligne du tableau n'a plus ses « I : », « II : », « III : ».
    assert table[2019] == {"coefficient": 0.0125, "trimestres_avant_limite": 1.0}


def test_l_age_d_annulation_suit_l_age_d_ouverture(verificateur):
    """La règle de L. 351-8 : l'âge d'ouverture majoré de cinq ans, plafonné à 67."""
    messages = verificateur.controle_vraisemblance_age_annulation()
    assert messages[0].startswith("OK")
    assert not [m for m in messages if m.startswith("SUSPECT")]


def test_le_bareme_du_minimum_garanti_se_lit_en_six_colonnes():
    """Les points sont par ANNÉE dans la loi, par TRIMESTRE dans le dépôt."""
    module = _charger_script("dila_legi_minimum_garanti", "scripts", "fetch",
                             "dila_legi_minimum_garanti.py")
    texte = (
        "Jusqu'au 31 décembre 2013, les dispositions présentées dans le tableau "
        "suivant sont applicables, par dérogation aux a et b de l'article L. 17 : "
        "I : 2003 II : 60 % III : 216 IV : 4 points V : Vingt-cinq ans VI : Sans objet "
        "I : 2004 II : 59,7 % III : 217 IV : 3,8 points V : Vingt-cinq ans et demi "
        "VI : 0,04 point "
        "I : 2013 II : 57,5 % III : 227 IV : 2,5 points V : Trente ans VI : 0,5 point "
        "Pour l'application du tableau figurant à l'alinéa précédent, le décompte des "
        "années de services mentionné au b de l'article L. 17 prend en compte les "
        "bonifications prévues à cet article dans sa rédaction antérieure au 1er janvier "
        "2004 […] dans la limite de : - cinq ans de bonifications en 2004 ; - quatre ans "
        "de bonifications en 2005 ; - trois ans de bonifications en 2006 ; - deux ans de "
        "bonifications en 2007 ; - un an de bonifications en 2008."
    )
    table = module.bareme([("2004-01-01", texte)])
    # La ligne 2003 décrit le droit antérieur : le dépôt la date de 1976 et le
    # récupérateur ne la lit pas.
    assert sorted(table) == [2004, 2013]
    assert table[2004] == {
        "part_15_ans": pytest.approx(0.597),
        "indice_majore": 217.0,
        "points_15_30": pytest.approx(0.0095),   # 3,8 points par an
        "points_30_40": pytest.approx(0.0001),   # 0,04 point par an
        "trimestres_seuil": 102.0,               # vingt-cinq ans et demi
        "bonifications_trimestres": 20.0,        # cinq ans
    }
    assert table[2013]["trimestres_seuil"] == 120.0
    # La loi ne nomme plus aucune bonification après 2008.
    assert table[2013]["bonifications_trimestres"] == 0.0


def test_les_bornes_en_toutes_lettres_du_minimum_garanti():
    module = _charger_script("dila_legi_minimum_garanti", "scripts", "fetch",
                             "dila_legi_minimum_garanti.py")
    assert module.annees_en_lettres("Vingt-cinq ans") == 25.0
    assert module.annees_en_lettres("Vingt-huit ans et demi") == 28.5
    assert module.annees_en_lettres("Trente ans") == 30.0
    assert module.annees_en_lettres("Sans objet") is None


def test_la_reference_du_minimum_garanti_se_recoupe_au_point_d_indice(verificateur):
    """227 × 52,7558 = 11 975,57 : deux chemins indépendants, même chiffre."""
    messages = verificateur.controle_vraisemblance_minimum_garanti()
    assert messages[0].startswith("OK")
    assert not [m for m in messages if m.startswith("SUSPECT")]


def _plafond():
    return _charger_script("jorf_plafond_securite_sociale", "scripts", "fetch",
                           "jorf_plafond_securite_sociale.py")


def test_la_notice_ancienne_du_plafond_porte_ses_deux_semestres():
    """« POUR LA PERIODE DU 01-01-1991 AU 30-06-1991 A 11340FRS ET […] »"""
    module = _plafond()
    notice = (
        "TAUX D'AUGMENTATION DE 5% AU 01-01-1991. LE PLAFOND AU 01-07-1991,EST "
        "FIXE EN APPLIQUANT AU PLAFOND EN VIGUEUR AU 01-01-1991,UN TAUX DE "
        "REVALORISATION EGAL A LA MOITIE DU TAUX RETENU A CETTE DERNIERE "
        "DATE,SOIT 2,5%. LES NOUVELLES VALEURS DU PLAFOND S'ETABLISSENT DONC "
        "POUR LA PERIODE DU 01-01-1991 AU 30-06-1991 A 11340FRS ET POUR LA "
        "PERIODE DU 01-07-1991 AU 31-12-1991 A 11620FRS PAR MOIS."
    )
    par_date, _, griefs = module.montants_dates([notice])
    assert griefs == []
    assert par_date[datetime.date(1991, 1, 1)] == pytest.approx(11340 / 6.55957)
    assert par_date[datetime.date(1991, 7, 1)] == pytest.approx(11620 / 6.55957)


def test_le_plafond_annuel_est_la_somme_de_ses_douze_mois():
    """Le plafond a été semestriel : douze fois janvier serait faux."""
    module = _plafond()
    par_date = {
        datetime.date(1991, 1, 1): 1728.77,
        datetime.date(1991, 7, 1): 1771.46,
    }
    serie = module.serie_annuelle(par_date, set())
    assert serie[1991] == pytest.approx(6 * 1728.77 + 6 * 1771.46)


def test_une_annee_sans_texte_n_est_pas_reconduite():
    """Le plafond a monté chaque année : un report écrirait un gel inexistant."""
    module = _plafond()
    serie = module.serie_annuelle({datetime.date(1984, 7, 1): 1294.29}, set())
    assert serie == {}


def test_le_taux_annonce_par_la_notice_est_refait():
    """La notice écrit sa hausse : un montant qui ne la respecte pas est refusé."""
    module = _plafond()
    faux = (
        "SOIT 2,5%. LES NOUVELLES VALEURS DU PLAFOND S'ETABLISSENT DONC POUR LA "
        "PERIODE DU 01-01-1991 AU 30-06-1991 A 11340FRS ET POUR LA PERIODE DU "
        "01-07-1991 AU 31-12-1991 A 12500FRS PAR MOIS."
    )
    _, _, griefs = module.montants_dates([faux])
    assert [g for g in griefs if "taux annoncé" in g]


def test_les_autres_plafonds_du_journal_officiel_sont_ecartes():
    """« LE PLAFOND DE LA PARTICIPATION FORFAITAIRE […] EST FIXE A 933FRS »."""
    module = _plafond()
    intrus = (
        "SECURITE SOCIALE. A COMPTER DU 01-01-1991,LE PLAFOND DE LA "
        "PARTICIPATION FORFAITAIRE SUSVISEE EST FIXE A 933FRS."
    )
    par_date, _, griefs = module.montants_dates([intrus])
    assert par_date == {} and griefs == []


def test_l_article_premier_du_plafond_se_date_lui_meme():
    """« 14 090 F […] versés du 1er janvier au 31 décembre 1998 »."""
    module = _plafond()
    article = (
        "Art. 1er. - Les cotisations dues dans la limite du plafond de la "
        "sécurité sociale sont calculées jusqu'à concurrence des sommes "
        "suivantes : 42 270 F si les rémunérations ou gains sont versés par "
        "trimestre ; 14 090 F si les rémunérations ou gains sont versés par "
        "mois ; 650 F si les rémunérations ou gains sont versés par jour, pour "
        "les rémunérations ou gains versés du 1er janvier au 31 décembre 1998."
    )
    par_date, _, griefs = module.montants_dates([article])
    assert griefs == []
    assert par_date == {datetime.date(1998, 1, 1): pytest.approx(14090 / 6.55957)}


def test_l_arrete_moderne_du_plafond_porte_son_annee_dans_son_titre():
    module = _plafond()
    arrete = (
        "Arrêté du 19 décembre 2023 portant fixation du plafond de la sécurité "
        "sociale pour 2024 Les valeurs mensuelle et journalière du plafond de "
        "la sécurité sociale sont les suivantes : - valeur mensuelle : "
        "3 864 euros ; - valeur journalière : 213 euros."
    )
    par_date, _, griefs = module.montants_dates([arrete])
    assert griefs == []
    assert par_date == {datetime.date(2024, 1, 1): 3864.0}
    assert module.serie_annuelle(par_date, {2024})[2024] == pytest.approx(46368.0)


def test_les_anciens_francs_du_plafond_passent_par_la_division_par_cent():
    """Avant 1960, le Journal officiel compte en anciens francs."""
    module = _plafond()
    assert module._en_euros(600000, datetime.date(1957, 1, 1)) == pytest.approx(
        600000 / 100 / 6.55957)
    assert module._en_euros(11340, datetime.date(1991, 1, 1)) == pytest.approx(
        11340 / 6.55957)
    assert module._en_euros(3864, datetime.date(2024, 1, 1)) == 3864.0


def test_la_notice_des_annees_1980_rappelle_janvier_entre_parentheses():
    """« EST FIXE A 8490FRS […] DEPUIS LE 01-01-1984 (8110FRS PAR MOIS) »."""
    module = _plafond()
    notice = (
        "PORTANT FIXATION,A COMPTER DU 01-07-1984,DU PLAFOND DES COTISATIONS DE "
        "SECURITE SOCIALE. LE PLAFOND DE SECURITE SOCIALE APPLICABLE AUX "
        "REMUNERATIONS OU GAINS VERSES A PARTIR DU 01-07-1984 EST FIXE A "
        "8490FRS PAR MOIS ,SOIT UNE AUGMENTATION DE 4,69% PAR RAPPORT AU "
        "PLAFOND EN VIGUEUR DEPUIS LE 01-01-1984 (8110FRS PAR MOIS)."
    )
    par_date, _, griefs = module.montants_dates([notice])
    assert griefs == []
    assert par_date[datetime.date(1984, 1, 1)] == pytest.approx(8110 / 6.55957)
    assert par_date[datetime.date(1984, 7, 1)] == pytest.approx(8490 / 6.55957)


def test_le_titre_date_la_parenthese_quand_le_corps_ne_le_fait_pas():
    """« FIXATION A COMPTER DU 01-01-1988 ET DU 01-07-1988 […] (PLAFOND: 9950FRS) »."""
    module = _plafond()
    notice = (
        "PORTANT FIXATION A COMPTER DU 01-01-1988 ET DU 01-07-1988 DU PLAFOND "
        "DE LA SECURITE SOCIALE. LE TAUX D'AUGMENTATION DE 3,32% CORRESPOND A "
        "L'EVOLUTION DU SALAIRE MOYEN (3,3%) (PLAFOND: 9950FRS PAR MOIS). "
        "A COMPTER DU 01-07-1988,LE PLAFOND EST FIXE A 10110FRS PAR MOIS,"
        "VALEUR OBTENUE PAR MAJORATION DE 1,60% DE LA VALEUR AU 01-01-1988."
    )
    par_date, _, griefs = module.montants_dates([notice])
    # Le contrôle doit retenir 1,60 %, le taux de juillet, et non les 3,32 %
    # de janvier, qui se rapportent à l'année précédente.
    assert griefs == []
    assert par_date[datetime.date(1988, 1, 1)] == pytest.approx(9950 / 6.55957)
    assert par_date[datetime.date(1988, 7, 1)] == pytest.approx(10110 / 6.55957)


def test_le_titre_d_avant_1982_porte_l_annee_et_le_montant_annuel():
    """« POUR L'ANNEE 1969 DU PLAFOND […] A 16 320 FRS » — trois séparateurs."""
    module = _plafond()
    titres = [
        "Décret n°68-1186 du 30 décembre 1968 PORTANT FIXATION POUR L'ANNEE "
        "1969 DU PLAFOND DES COTISATIONS DE SECURITE SOCIALE A 16 320 FRS",
        "Décret n°71-1109 PORTANT FIXATION POUR L'ANNEE 1972 DU PLAFOND DES "
        "COTISATIONS DE SECURITE SOCIALE (21 960 FRS)",
        "Décret n°79-1136 FIXATION POUR L'ANNEE 1980 DU PLAFOND DES COTISATIONS "
        "DE SECURITE SOCIALE : 60 120 FRS",
    ]
    annuels, griefs = module.annuels_du_titre(titres)
    assert griefs == []
    assert annuels[1969] == pytest.approx(16320 / 6.55957)
    assert annuels[1972] == pytest.approx(21960 / 6.55957)
    assert annuels[1980] == pytest.approx(60120 / 6.55957)


def test_a_compter_du_1er_janvier_n_est_pas_pour_l_annee():
    """Le piège de 1982 : le décret de décembre 1981 ne commande pas l'année.

    Un décret de juin 1982 a relevé le plafond au 1er juillet ; lire le montant
    annuel du 1er janvier comme celui de l'année donnerait 1982 à −3,6 %.
    """
    module = _plafond()
    titre = (
        "Décret n°81-1164 du 30 décembre 1981 PORTANT FIXATION A COMPTER DU "
        "01-01-1982, DU PLAFOND DES COTISATIONS DE SECURITE SOCIALE "
        "(GAIN OU REMUNERATION ANNUEL : 79 080 FRS)"
    )
    assert module.annuels_du_titre([titre]) == ({}, [])


def test_un_titre_annuel_cede_devant_un_relevement_en_cours_d_annee():
    """La règle ne repose pas sur une date charnière supposée, mais sur ce qui est lu."""
    module = _plafond()
    serie, griefs = module.fusionner(
        {}, {1982: 12055.0}, {datetime.date(1982, 7, 1): 1100.0})
    assert serie == {}
    assert [g for g in griefs if "titre annuel écarté" in g]


def test_les_deux_lectures_se_contredisent_sans_se_recouvrir():
    """Si le titre et les mois disaient deux choses, l'année serait refusée."""
    module = _plafond()
    serie, griefs = module.fusionner({1969: 2487.9}, {1969: 2999.0}, {})
    assert serie == {1969: 2487.9}
    assert [g for g in griefs if "le titre annuel dit" in g]


def test_la_notice_de_1987_ecrit_janvier_en_toutes_lettres():
    """« LA VALEUR DU NOUVEAU PLAFOND EST DE 9630FRS PAR MOIS », sans parenthèse."""
    module = _plafond()
    notice = (
        "PORTANT FIXATION A COMPTER DU 01-01-1987 ET DU 01-07-1987 DU PLAFOND "
        "DE LA SECURITE SOCIALE. LE TAUX D'AUGMENTATION DE 4,4% CORRESPOND A "
        "L'EVOLUTION DU SALAIRE MOYEN (4,5%). LA VALEUR DU NOUVEAU PLAFOND EST "
        "DE 9630FRS PAR MOIS. A COMPTER DU 01-07-1987 IL SERA DE 9840FRS PAR "
        "MOIS,VALEUR OBTENUE PAR MAJORATION DE 2,18% DE LA VALEUR AU 01-01-1987."
    )
    par_date, _, griefs = module.montants_dates([notice])
    assert griefs == []
    assert par_date[datetime.date(1987, 1, 1)] == pytest.approx(9630 / 6.55957)
    assert par_date[datetime.date(1987, 7, 1)] == pytest.approx(9840 / 6.55957)


def test_janvier_seul_ne_fait_pas_une_annee_sans_mention_expresse():
    """1989 : janvier est lisible, juillet n'annonce qu'un taux.

    De 1982 à 1996 un second décret relevait le plafond au 1er juillet. Étendre
    janvier aux douze mois sous-estimerait l'année de tout ce relèvement — sauf
    si le texte déclare lui-même couvrir l'année entière.
    """
    module = _plafond()
    janvier = {datetime.date(1989, 1, 1): 1576.32}
    assert module.serie_annuelle(janvier, set()) == {}
    assert module.serie_annuelle(janvier, {1989})[1989] == pytest.approx(12 * 1576.32)


def test_l_annee_entiere_se_lit_dans_le_texte_qui_la_declare():
    """« POUR LA PERIODE DU 01-01-1997 AU 31-12-1997 », « du 1er janvier au 31 décembre 1998 »."""
    module = _plafond()
    _, entieres, _ = module.montants_dates([
        "LES NOUVELLES VALEURS DU PLAFOND POUR LA PERIODE DU 01-01-1997 AU "
        "31-12-1997, EN APPLIQUANT AU PLAFOND MENSUEL MOYEN DE 1996 LE TAUX.",
        "pour les rémunérations ou gains versés du 1er janvier au 31 décembre 1998.",
    ])
    assert entieres == {1997, 1998}


def _sncf():
    return _charger_script("sncf_contribution_employeur", "scripts", "fetch",
                           "sncf_contribution_employeur.py")


def test_l_arrete_de_la_sncf_porte_deux_taux_et_le_definitif_gagne():
    """Chaque arrêté fixe le définitif de l'année écoulée et le provisionnel de
    l'année qui vient. Le taux d'une année est le premier."""
    module = _sncf()
    arrete = (
        "Arrêté du 6 décembre 2023 fixant les composantes, définitive pour 2022 "
        "et provisionnelle pour 2023, du taux de la cotisation de la Société "
        "nationale des chemins de fer français. En application du II de "
        "l'article 2 du décret du 28 juin 2007 susvisé, le taux T1 définitif de "
        "la cotisation à la charge de la Société nationale des chemins de fer "
        "français au régime de retraite du personnel de la Société nationale "
        "des chemins de fer français est fixé à 23,81 % pour l'année 2022. "
        "En application du II de l'article 2 du même décret, le taux T1 "
        "provisionnel de la cotisation à la charge de la Société nationale des "
        "chemins de fer français est fixé à 23,54 % pour l'année 2023."
    )
    definitif, provisionnel, griefs = module.composantes_t1([arrete])
    assert griefs == []
    assert definitif == {2022: 23.81}
    assert provisionnel == {2023: 23.54}


def test_l_arrete_fondateur_de_la_sncf_ecrit_les_mots_dans_l_autre_ordre():
    """« le taux définitif T1 » et non « le taux T1 définitif ».

    L'arrêté du 6 mai 2008 est le seul à porter l'année 2007 : ne lire que la
    rédaction moderne coûtait la première année de la série.
    """
    module = _sncf()
    arrete = (
        "Arrêté du 6 mai 2008 fixant les composantes T1 définitive pour 2007 et "
        "provisionnelle pour 2008 du taux de la cotisation de la Société "
        "nationale des chemins de fer français. En application du II de "
        "l'article 2 du décret n° 2007-1056 du 28 juin 2007, le taux définitif "
        "T1 de la cotisation à la charge de la Société nationale des chemins de "
        "fer français est fixé à 22,52 % pour l'année 2007."
    )
    definitif, _, griefs = module.composantes_t1([arrete])
    assert griefs == [] and definitif == {2007: 22.52}


def test_un_taux_definitif_est_arrete_apres_coup():
    """Un définitif que son propre arrêté daterait de l'année même est mal lu."""
    module = _sncf()
    faux = (
        "Arrêté du 6 mai 2008 fixant les composantes. Le taux T1 définitif de la "
        "cotisation est fixé à 22,52 % pour l'année 2008."
    )
    definitif, _, griefs = module.composantes_t1([faux])
    assert definitif == {}
    assert [g for g in griefs if "antérieur ou contemporain" in g]


def test_le_taux_t2_de_la_sncf_s_arrete_ou_le_decret_cesse_de_le_chiffrer():
    """« Après le 31 décembre 2011, le taux T2 évolue […] comme le rapport ».

    Un taux qui évolue par renvoi n'est écrit nulle part : le récupérateur ne
    lit que les années que le décret énumère.
    """
    module = _sncf()
    article = (
        "IV. - Le taux T2 est fixé à : - 11,96 % pour l'année 2007 ; - 12, 27 % "
        "pour l'année 2008 ; - 12,62 % pour l'année 2009 ; - 12,73 % pour "
        "l'année 2010 ; - 11,26 % pour l'année 2011. Après le 31 décembre 2011, "
        "le taux T2 évolue au 1er janvier de chaque année comme le rapport, pour "
        "un salarié non cadre, entre le montant des cotisations."
    )
    table, griefs = module.composante_t2([article])
    assert griefs == []
    assert table == {2007: 11.96, 2008: 12.27, 2009: 12.62,
                     2010: 12.73, 2011: 11.26}


def test_la_valeur_de_2017_du_taux_t2_ne_rouvre_pas_la_serie():
    """« A partir du 1er mai 2017, le taux T2 est fixé à 13,85 % » : une valeur
    à une date, que la même formule fait dériver dès le 1er janvier suivant."""
    module = _sncf()
    article = (
        "IV.-A partir du 1er mai 2017, le taux T2 est fixé à 13,85 %. Le taux T2 "
        "évolue au 1er janvier de chaque année comme le rapport entre le montant "
        "des cotisations d'assurance vieillesse."
    )
    assert module.composante_t2([article]) == ({}, [])


def _cnracl():
    return _charger_script("dila_legi_cnracl", "scripts", "fetch",
                           "dila_legi_cnracl.py")


def _version(debut, fin, taux):
    """Une version datée de l'article 3 du décret de 1947, telle que le dump la rend."""
    return (debut, fin,
            f"LEGIARTI000000000 LEGI Article 3 MODIFIE {debut} {fin} AUTONOME "
            "Décret n° 47-1846 du 19 septembre 1947 portant règlement "
            "d'administration publique pour la constitution de la caisse "
            "nationale de retraites. Les collectivités versent en même temps à "
            f"la caisse nationale de retraites leur contribution, qui est fixée à "
            f"{taux} p. 100 des rémunérations soumises à retenue.")


def test_la_contiguite_des_versions_n_est_pas_leur_completude():
    """Un décret perdu ne laisse pas de trou : la version qu'il aurait coupée court.

    La base le dit d'elle-même — le décret de 1983 y figure et déclare remplacer
    13 p. 100, quand la version qu'il coupe se lit 18 p. 100.
    """
    module = _cnracl()
    versions = [
        _version("1977-01-01", "1983-01-25", "18"),
        _version("1983-01-25", "1983-12-31", "11,20"),
        ("1983-01-25", "1984-01-01",
         "LEGIARTI000000001 LEGI Article 1 ABROGE 1983-01-25 1984-01-01 "
         "AUTONOME Décret n°83-36 du 24 janvier 1983 modifiant le taux de la "
         "contribution des collectivités. Au deuxième alinéa du 1 de "
         "l'article 3 du décret du 19 septembre 1947 modifié susvisé, le taux "
         "de 13 p. 100 est remplacé par le taux de 11,20 p. 100."),
    ]
    serie, dits = module.serie_de_1947(versions)
    assert 1978 not in serie and 1982 not in serie
    assert [d for d in dits if "un texte intermédiaire manque" in d]


def test_une_version_trop_longue_a_avale_un_decret():
    """Quinze ans sans modification, sur un taux qui bouge tous les deux ans."""
    module = _cnracl()
    serie, dits = module.serie_de_1947([_version("1962-01-01", "1977-01-01", "19,6")])
    assert serie == {}
    assert [d for d in dits if "avalé un décret" in d]


def test_les_annees_dont_la_chaine_est_sure_sont_rendues():
    """1984 à 1988 : versions courtes, datées au jour, que rien ne contredit."""
    module = _cnracl()
    versions = [
        _version("1984-01-01", "1984-12-22", "10,20"),
        _version("1984-12-22", "1987-01-01", "10,20"),
        _version("1987-01-01", "1987-12-31", "15,2"),
        _version("1987-12-31", "1989-01-03", "18,2"),
    ]
    serie, dits = module.serie_de_1947(versions)
    # Aucune version n'est écartée ; seule 1989 l'est, la chaîne s'arrêtant là.
    assert not [d for d in dits if "version du" in d]
    assert serie == {1984: 0.102, 1985: 0.102, 1986: 0.102, 1987: 0.152, 1988: 0.182}


def test_un_trou_dans_la_chaine_interdit_son_annee():
    """Après le 3 janvier 1989, la base ne reprend qu'en février 1991."""
    module = _cnracl()
    versions = [
        _version("1987-12-31", "1989-01-03", "18,2"),
        _version("1991-02-13", "1991-09-24", "21,30"),
    ]
    serie, _ = module.serie_de_1947(versions)
    assert 1988 in serie
    assert 1989 not in serie and 1990 not in serie and 1991 not in serie


def _aspa():
    return _charger_script("dila_legi_minimum_vieillesse", "scripts", "fetch",
                           "dila_legi_minimum_vieillesse.py")


def test_l_aspa_se_lit_en_montant_annuel_date():
    """« 9 998,40 euros par an à compter du 1er avril 2018 », et les suivants."""
    module = _aspa()
    article = (
        "Le montant annuel de l'allocation de solidarité aux personnes âgées est "
        "fixé : a) Pour les personnes seules, ou lorsque seul un des conjoints en "
        "bénéficie, à 9 998,40 euros par an à compter du 1er avril 2018, à "
        "10 418,40 euros par an à compter du 1er janvier 2019 et à 10 838,40 euros "
        "par an à compter du 1er janvier 2020 ; b) Lorsque les deux conjoints en "
        "bénéficient, à 15 522,54 euros par an à compter du 1er avril 2018."
    )
    par_date, griefs = module.montants_dates([article])
    assert griefs == []
    assert module.ancres(par_date) == {2018: 9998.40, 2019: 10418.40, 2020: 10838.40}


def test_le_bareme_du_couple_n_est_pas_celui_d_une_personne_seule():
    """Le b) de l'article ne doit pas déborder sur le a) : le modèle ne simule
    qu'un individu, et le plafond d'un couple n'est pas le double."""
    module = _aspa()
    article = (
        "allocation de solidarité aux personnes âgées est fixé : a) Pour les "
        "personnes seules à 9 600 euros par an à compter du 1er octobre 2014 ; "
        "b) Lorsque les deux conjoints en bénéficient, à 14 904 euros par an à "
        "compter du 1er octobre 2014."
    )
    par_date, _ = module.montants_dates([article])
    assert par_date == {datetime.date(2014, 10, 1): 9600.0}


def test_le_bareme_du_couple_se_lit_dans_le_b():
    """Le b) de l'article, un couple dont les deux membres sont allocataires :
    ses montants datés, sans ceux du a) ni la phrase qui le dit servi par
    moitié (rédaction du 1er avril 2018, LEGIARTI000036760292)."""
    module = _aspa()
    article = (
        "Le montant maximum servi au titre de l'allocation de solidarité aux "
        "personnes âgées est fixé : a) Pour les personnes seules, ou lorsque seul "
        "un des conjoints, concubins ou partenaires liés par un pacte civil de "
        "solidarité en bénéficie, à 9 998,40 euros par an à compter du 1er avril "
        "2018 ; b) Lorsque les deux conjoints, concubins ou partenaires liés par "
        "un pacte civil de solidarité en bénéficient, à 15 522,54 euros par an à "
        "compter du 1er avril 2018, à 16 174,59 euros par an à compter du "
        "1er janvier 2019 et à 16 826,64 euros par an à compter du 1er janvier "
        "2020. Dans ce cas, le montant est servi par moitié à chacun des deux "
        "allocataires concernés."
    )
    par_date, griefs = module.montants_dates([article], module.COUPLE)
    assert griefs == []
    assert module.ancres(par_date) == {2018: 15522.54, 2019: 16174.59, 2020: 16826.64}


def _aspa_cnav():
    return _charger_script("cnav_minimum_vieillesse", "scripts", "fetch",
                           "cnav_minimum_vieillesse.py")


def test_l_aspa_du_couple_garde_le_montant_que_l_annee_laisse_en_place():
    """Une ancre par année, celle du 31 décembre : octobre 2014 l'emporte sur
    avril, et 2015, sans revalorisation, garde le montant d'octobre 2014."""
    module = _aspa_cnav()
    lignes = [{"date": "2014-04-01", "couple": 14755.32},
              {"date": "2014-10-01", "couple": 14904.00},
              {"date": "2016-04-01", "couple": 14918.90}]
    assert module.ancres_annuelles(lignes, "couple") == {
        2014: 14904.00, 2015: 14904.00, 2016: 14918.90}


def test_le_bareme_de_l_aspa_est_refuse_s_il_contredit_l_article():
    """Le barème de la caisse doit redonner les montants de D. 815-1, et le
    plafond du couple son montant (D. 815-2) : sinon, rien ne s'écrit."""
    module = _aspa_cnav()

    def ligne(date, seule, couple):
        return {"date": date, "seule": seule, "seule_mensuel": round(seule / 12, 2),
                "couple": couple, "couple_mensuel": round(couple / 12, 2),
                "reference": "Circulaire Cnav"}

    montants = [ligne("2006-01-01", 7323.48, 13137.69),
                ligne("2009-04-01", 8125.59, 13765.73)]
    plafonds = [ligne("2006-01-01", 7500.53, 13137.69),
                ligne("2009-04-01", 8309.27, 13800.00)]
    erreurs = module.controler(montants, plafonds)
    assert any("2009-04-01 : le plafond du couple" in e for e in erreurs), erreurs
    assert any(e.startswith("couple|2014-10-01 : attendu 14904.00") for e in erreurs), erreurs
    assert not any("2006-01-01 : le plafond" in e for e in erreurs), erreurs


def _reversion_cnav():
    return _charger_script("cnav_reversion", "scripts", "fetch", "cnav_reversion.py")


def test_le_minimum_de_reversion_se_lit_en_euros_en_francs_et_en_anciens_francs():
    """Le barème de la Cnav écrit le minimum en anciens francs jusqu'en 1959, en
    francs jusqu'en 2001, en euros depuis ; une cellule qui porte deux montants
    — les grandes villes, puis les petites — donne le premier."""
    module = _reversion_cnav()
    assert module._montant("3 983,29 €") == 3983.29
    assert module._montant("14 800,00 F") == pytest.approx(14800 / 6.55957)
    assert module._montant(
        "72 380 AF 68 640 AF pour les villes de moins de 5 000 habitants") == pytest.approx(
        723.80 / 6.55957)
    assert module._montant("39000 AF 36 000 AF pour les villes") == pytest.approx(
        390 / 6.55957)


def test_le_minimum_de_reversion_garde_le_montant_que_l_annee_laisse_en_place():
    """Une ancre par année, celle du 31 décembre : juillet 2022 l'emporte sur
    janvier, et 2016, sans revalorisation, garde le montant d'octobre 2015."""
    module = _reversion_cnav()
    lignes = [{"date": "2015-10-01", "montant": 3406.47},
              {"date": "2017-10-01", "montant": 3433.72},
              {"date": "2022-01-01", "montant": 3530.78},
              {"date": "2022-07-01", "montant": 3672.01}]
    ancres = module.ancres_annuelles(lignes)
    assert (ancres[2016], ancres[2017], ancres[2021], ancres[2022]) == (
        3406.47, 3433.72, 3433.72, 3672.01)


def test_le_bareme_de_la_reversion_est_refuse_s_il_contredit_les_articles():
    """Le minimum doit redonner celui que D. 353-1 écrit pour 2025, le plafond
    celui de D. 353-4 pour 2010, la majoration pour enfant ceux de R. 353-11,
    et le plafond garder avec le minimum le rapport de 2010, puisqu'ils se
    revalorisent ensemble : sinon, rien ne s'écrit."""
    module = _reversion_cnav()

    def ligne(date, montant):
        return {"date": date, "montant": montant, "mensuel": None, "reference": "Circulaire"}

    minimums = [ligne("2009-04-01", 3193.90), ligne("2025-01-01", 3983.29)]
    plafonds = [ligne("2010-01-01", 2400.00), ligne("2025-01-01", 2993.14)]
    enfants = [ligne("1988-01-01", round(12 * 400 / 6.55957, 2)),
               ligne("2025-01-01", 12 * 112.58)]
    assert module.controler({"minimum": minimums, "plafond": plafonds, "enfant": enfants}) == []
    erreurs = module.controler({
        "minimum": [ligne("2009-04-01", 3193.90), ligne("2025-01-01", 3983.30)],
        "plafond": plafonds, "enfant": enfants})
    assert any(e.startswith("minimum|2025-01-01 : attendu 3983.29") for e in erreurs), erreurs
    erreurs = module.controler({
        "minimum": minimums, "enfant": enfants,
        "plafond": [ligne("2010-01-01", 2400.00), ligne("2025-01-01", 3100.00)]})
    assert any(e.startswith("plafond 2025-01-01 :") for e in erreurs), erreurs
    erreurs = module.controler({
        "minimum": minimums, "plafond": plafonds,
        "enfant": [enfants[0], ligne("2025-01-01", 12 * 112.59)]})
    assert any(e.startswith("enfant|2025-01-01 : attendu 1350.96") for e in erreurs), erreurs


def _avts_cnav():
    return _charger_script("cnav_avts", "scripts", "fetch", "cnav_avts.py")


def test_l_avts_se_lit_en_euros_en_francs_et_en_francs_cfa():
    """Le barème des seuils écrit 18 095 anciens francs, 180,95 F, 1 803 € et,
    pour La Réunion en 1948, 900 francs CFA, deux anciens francs chacun ; « - »
    et « 60 cotisations » ne sont pas des salaires."""
    module = _avts_cnav()
    assert module._montant("1 803,00 €") == 1803.0
    assert module._montant("18 095 AF") == pytest.approx(180.95 / 6.55957)
    assert module._montant("180,95 F") == pytest.approx(180.95 / 6.55957)
    assert module._montant("900 CFA") == pytest.approx(18 / 6.55957)
    assert module._montant("-") is None
    assert module._montant("60 cotisations") is None


def _francs(montant: float) -> float:
    return montant / 6.55957


def test_le_seuil_d_avant_1972_est_le_trimestre_de_l_avts_du_1er_janvier():
    """R. 351-9 : 18 F de 1946 à 1948, puis le quart de l'AVTS en vigueur au
    1er janvier — les 800 F d'avril 1962 ne comptent qu'en 1963."""
    module = _avts_cnav()
    avts = [{"date": d, "montant": _francs(f), "reference": ""}
            for d, f in (("1948-10-01", 340.0), ("1956-01-01", 723.80),
                         ("1962-04-01", 800.0), ("1970-10-01", 1_750.0))]
    seuils = module.seuil_trimestre(avts)
    assert sorted(seuils) == list(range(1946, 1972))
    for annee, francs in ((1946, 18.0), (1948, 18.0), (1949, 85.0), (1962, 180.95),
                          (1963, 200.0), (1970, 200.0), (1971, 437.50)):
        assert seuils[annee] == pytest.approx(_francs(francs)), annee


def _ligne_avts(date: str, francs: float) -> dict:
    return {"date": date, "montant": _francs(francs), "reference": ""}


def _series_avts() -> dict[str, list[dict]]:
    """Des séries datées que le récupérateur accepte : les montants que les
    textes écrivent à leur date, et l'ancre de 2006 de D. 815-1."""
    return {
        "avts": [_ligne_avts("1948-10-01", 340.0), _ligne_avts("1956-01-01", 723.80),
                 _ligne_avts("1962-04-01", 800.0), _ligne_avts("1970-10-01", 1_750.0),
                 _ligne_avts("1981-01-01", 8_500.0), _ligne_avts("1990-01-01", 14_800.0),
                 _ligne_avts("1990-07-01", 14_990.0),
                 {"date": "2006-01-01", "montant": 3_009.45, "reference": ""}],
        "as_seul": [_ligne_avts("1981-01-01", 8_500.0), _ligne_avts("1990-01-01", 19_920.0),
                    _ligne_avts("1990-07-01", 20_180.0),
                    {"date": "2006-01-01", "montant": 4_314.03, "reference": ""}],
        "as_couple": [_ligne_avts("1990-01-01", 39_840.0)],
        "plafond_seul": [_ligne_avts("1990-01-01", 35_620.0)],
        "plafond_couple": [_ligne_avts("1990-01-01", 62_300.0)],
    }


#: Les seuils de l'outre-mer du barème de la Cnav aux années où le Journal
#: officiel écrit le SMIC de chaque département ; la métropole n'y est pas
#: contrôlée, ces années n'ayant pas de SMIC dans le dépôt du test.
_SEUILS_OUTRE_MER = {
    annee: {"metropole": None, "antilles_guyane": _francs(antilles), "reunion": _francs(reunion)}
    for annee, antilles, reunion in ((1975, 1_103.70, 900.56), (1982, 2_966.80, 2_768.20),
                                     (1991, 5_379.07, 5_190.10), (1992, 5_612.15, 5_612.15))
}


def test_le_bareme_des_seuils_est_refuse_s_il_contredit_r_351_9():
    """Le barème des seuils doit redonner au centime le quart de l'AVTS de
    chaque 1er janvier de 1949 à 1971, et les montants que le Journal officiel
    écrit se retrouver à leur date : sinon, rien ne s'écrit. Les 216 anciens
    francs de 1946, où R. 351-9 en écrit 1 800, sont un écart déclaré."""
    module = _avts_cnav()
    series = _series_avts()
    seuils = module.seuil_trimestre(series["avts"])
    bareme = {annee: {"metropole": valeur, "antilles_guyane": None, "reunion": None}
              for annee, valeur in seuils.items()}
    bareme.update(_SEUILS_OUTRE_MER)
    bareme[1946]["metropole"] = _francs(2.16)
    erreurs, ecarts = module.controler(series, bareme)
    assert erreurs == []
    assert len(ecarts) == 1 and ecarts[0].startswith("seuil 1946 :"), ecarts
    bareme[1962]["metropole"] = _francs(200.0)
    erreurs, _ = module.controler(series, bareme)
    assert any(e.startswith("seuil 1962 :") for e in erreurs), erreurs
    series["avts"][4] = _ligne_avts("1981-01-01", 8_400.0)
    erreurs, _ = module.controler(series, bareme)
    assert any(e.startswith("avts|1981-01-01 : attendu") for e in erreurs), erreurs


def test_le_bareme_des_seuils_est_refuse_s_il_intervertit_l_outre_mer():
    """Les colonnes de l'outre-mer doivent redonner, au centime d'euro, 200 heures
    du SMIC que le Journal officiel écrit pour chaque département au 1er janvier
    (R. 351-9) : le barème « AVTS - Validation des années de salariat », qui
    intervertit les Antilles et La Réunion de 1975 à 1991, serait refusé. Depuis
    1996, le SMIC y est celui de la métropole (décret n° 95-1312) : un seuil
    outre-mer s'y refuse aussi."""
    module = _avts_cnav()
    series = _series_avts()
    bareme = {annee: {"metropole": valeur, "antilles_guyane": None, "reunion": None}
              for annee, valeur in module.seuil_trimestre(series["avts"]).items()}
    bareme[1946]["metropole"] = _francs(18.0)
    bareme.update(_SEUILS_OUTRE_MER)
    assert module.controler(series, bareme)[0] == []

    bareme[1982] = {"metropole": None, "antilles_guyane": _francs(2_768.20),
                    "reunion": _francs(2_966.80)}
    bareme[1996] = {"metropole": None, "antilles_guyane": _francs(6_484.0), "reunion": None}
    erreurs = module.controler(series, bareme)[0]
    assert any(e.startswith("seuil 1982 antilles_guyane :") for e in erreurs), erreurs
    assert any(e.startswith("seuil 1982 reunion :") for e in erreurs), erreurs
    assert any(e.startswith("seuil 1996 :") for e in erreurs), erreurs


def _avts_journal_officiel():
    return _charger_script("jorf_avts", "scripts", "fetch", "jorf_avts.py")


def _lus(module, texte: str, forme: str, titre: str):
    """Les énoncés d'un texte, en (série, date, francs), et ceux sans date."""
    enonces, sans_date = module.lire_enonces(texte, source="ID", decret="d",
                                             forme=forme, titre=titre)
    return ([(e.serie, e.date, round(e.euros * 6.55957, 2)) for e in enonces],
            [(serie, round(euros * 6.55957, 2)) for serie, euros, _ in sans_date])


AVANTAGES = ("Décret n°87-77 du 6 février 1987 fixant le montant de divers avantages "
             "de vieillesse et d'invalidité")
SUPPLEMENTAIRE = ("Décret n°87-78 du 6 février 1987 FIXANT LE MONTANT DE L'ALLOCATION "
                  "SUPPLEMENTAIRE DU FONDS NATIONAL DE SOLIDARITE")


def test_l_avts_se_relit_dans_l_article_la_notice_et_le_titre():
    """Chaque montant prend la date qui le suit (« à 13 470 F par an à compter
    du 1er janvier 1987 »), sauf celle qui l'annonce (« A COMPTER DU
    01-10-1970,LES TAUX SONT PORTES A 1750FRS ») ; la notice d'un décret « de
    divers avantages de vieillesse » qui ne nomme pas l'AVTS donne la sienne ;
    le montant servi « à titre prévisionnel » n'est pas une série."""
    module = _avts_journal_officiel()
    article = ("Sont portés à 13 470 F par an à compter du 1er janvier 1987 et à "
               "13 600 F par an à compter du 1er juillet 1987 : - le montant de "
               "l'allocation aux vieux travailleurs salariés ; - le montant de la "
               "pension minimum vieillesse visée à l'article L. 350")
    assert _lus(module, article, "article", AVANTAGES) == (
        [("avts", "1987-01-01", 13_470.0), ("avts", "1987-07-01", 13_600.0)], [])
    assert _lus(module, "(2 250 FRS PAR AN A COMPTER DU 01-07-1973).", "notice",
                AVANTAGES.upper())[0] == [("avts", "1973-07-01", 2_250.0)]
    notice = (
        "A COMPTER DU 01-10-1970,LES TAUX SONT PORTES A 1750FRS PAR AN (ALLOCATIONS "
        "AUX VIEUX TRAVAILLEURS SALARIES,MONTANT MINIMUM DU SECOURS VIAGER). POUR "
        "L'APPLICATION DES LIVRES VII,VIII ET IX DU CODE DE LA SECURITE SOCIALE,LES "
        "CHIFFRES LIMITES ANNUELS PREVUS AUX ART. L630,L675 ET L688 DUDIT CODE SONT "
        "REMPLACES,A COMPTER DU 01-10-1970,PAR 4500FRS POUR UNE PERSONNE SEULE ET "
        "6750FRS PAR MENAGE. PROVISOIREMENT,LES ORGANISMES SONT AUTORISES A PORTER,A "
        "TITRE PREVISIONNEL,LE MONTANT TOTAL DES AVANTAGES AU MONTANT ANNUEL DE "
        "3000FRS,A COMPTER DU 01-10-1970.")
    assert _lus(module, notice, "notice", AVANTAGES.upper())[0] == [
        ("avts", "1970-10-01", 1_750.0), ("plafond_seul", "1970-10-01", 4_500.0),
        ("plafond_couple", "1970-10-01", 6_750.0)]


def test_le_plafond_et_l_allocation_supplementaire_prennent_leur_libelle():
    """Le libellé d'un plafond suit son montant ; celui de l'allocation
    supplémentaire le suit dans une notice, le précède dans un article. Le
    « minimum vieillesse » d'une notice n'est pas lu, ni rien de ce qui suit ;
    une date suivie de « , et » ne s'étend pas au montant d'après."""
    module = _avts_journal_officiel()
    notice = (
        "MONTANT MAXIMUM: AU 01-01-1987: 18120FRS POUR UNE PERSONNE SEULE ET 14865FRS "
        "POUR UNE PERSONNE MARIEE; AU 01-07-1987: 18300FRS POUR UNE PERSONNE SEULE ET "
        "15020FRS POUR UNE PERSONNE MARIEE. PLAFOND DE RESSOURCE: AU 01-01-1987: "
        "32400FRS (PERSONNE SEULE) ET 56670FRS (DEUX EPOUX) ET RESPECTIVEMENT AU "
        "01-07-1987,32800FRS ET 57240FRS. MONTANT DU MINIMUM VIEILLESSE: AU "
        "01-01-1987: 31590FRS (PERSONNE SEULE). LES COUPLES MARIES: 56670FRS.")
    assert _lus(module, notice, "notice", SUPPLEMENTAIRE)[0] == [
        ("as_seul", "1987-01-01", 18_120.0), ("as_marie", "1987-01-01", 14_865.0),
        ("as_seul", "1987-07-01", 18_300.0), ("as_marie", "1987-07-01", 15_020.0),
        ("plafond_seul", "1987-01-01", 32_400.0), ("plafond_couple", "1987-01-01", 56_670.0)]
    article = (
        "Le montant maximum de l'allocation supplémentaire visée à l'article L. 815-4 "
        "est fixé : a) Pour les personnes seules, à 20 900 F par an à compter du "
        "1er janvier 1992 et à 21 280 F par an à compter du 1er juillet 1992 ; b) Pour "
        "les couples mariés, à 34 300 F par an à compter du 1er janvier 1992.")
    assert _lus(module, article, "article", AVANTAGES)[0] == [
        ("as_seul", "1992-01-01", 20_900.0), ("as_seul", "1992-07-01", 21_280.0),
        ("as_couple", "1992-01-01", 34_300.0)]
    plafonds = (
        "les montants limites annuels prévus aux articles L. 811-13, L. 814-1 et L. 815-8 "
        "dudit code sont fixés à 34 480 F pour une personne seule et à 60 260 F pour "
        "deux époux au 1er janvier 1989, et à 34 890 F pour une personne seule et à "
        "60 990 F pour deux époux au 1er juillet 1989.")
    assert _lus(module, plafonds, "article", SUPPLEMENTAIRE)[0] == [
        ("plafond_seul", "1989-01-01", 34_480.0), ("plafond_couple", "1989-01-01", 60_260.0),
        ("plafond_seul", "1989-07-01", 34_890.0), ("plafond_couple", "1989-07-01", 60_990.0)]


def test_le_menage_double_le_montant_d_un_article_qui_ne_nomme_pas_le_couple():
    """De 1983 à 1991, l'article fixe un montant pour tout allocataire : deux
    allocataires mariés le reçoivent chacun. En 1982, il fixe celui de
    l'allocataire marié, que le ménage reçoit deux fois. Une phrase sans date
    prend celle de son article ; « 17.48O F » est un zéro mal lu ; la note de
    la loi n° 93-936 que LEGI colle en tête ne nomme rien."""
    module = _avts_journal_officiel()
    note = ("[ Loi 93-936 du 22 juillet 1993 art. 12 JORF 23 / 7 / 93 : Toute référence "
            "au \" fonds spécial \" est remplacée par la référence au \" service de "
            "l'allocation spéciale vieillesse \". ")
    textes = [
        ("LEGIARTI1", "1983", "Article DECRET", SUPPLEMENTAIRE.replace("87-78", "82-1143"),
         note + "Le montant maximum de l'allocation supplémentaire est fixé à 15200 F à "
         "compter du 1er janvier 1983."),
        ("LEGIARTI2", "1982", "Article DECRET", SUPPLEMENTAIRE.replace("87-78", "82-560"),
         "A compter du 1er juillet 1982, le montant de l'allocation supplémentaire est "
         "fixé à 14600 F. Toutefois, lorsque le bénéficiaire est marié, ce montant est "
         "fixé à 12700 F."),
        ("LEGIARTI3", "1985", "Article DECRET", SUPPLEMENTAIRE.replace("87-78", "85-785"),
         "Le montant maximum de l'allocation supplémentaire est fixé à 17.48O F à "
         "compter du 1er juillet 1985."),
    ]
    lus = {(e.decret, e.serie, e.date): round(e.euros * 6.55957, 2)
           for e in module.enonces_des_textes(textes)}
    assert lus == {
        ("82-1143", "as_seul", "1983-01-01"): 15_200.0,
        ("82-1143", "as_couple", "1983-01-01"): 30_400.0,
        ("82-560", "as_seul", "1982-07-01"): 14_600.0,
        ("82-560", "as_marie", "1982-07-01"): 12_700.0,
        ("82-560", "as_couple", "1982-07-01"): 25_400.0,
        ("85-785", "as_seul", "1985-07-01"): 17_480.0,
        ("85-785", "as_couple", "1985-07-01"): 34_960.0,
    }


def test_une_annee_n_est_certifiee_que_si_toute_sa_ligne_l_est():
    """Un montant de la caisse est certifié si un texte le redit à sa date ; un
    texte qui dit autre chose est un écart, et la caisse qui cite un autre
    décret est signalée. Une année ne l'est que si chaque colonne de sa ligne,
    au 31 décembre, l'est ; le seuil d'un trimestre, si l'AVTS du 1er janvier
    l'est."""
    module = _avts_journal_officiel()
    cnav = {
        "datee": {"avts|1970-10-01": _francs(1_750.0), "avts|1982-07-01": _francs(10_900.0),
                  "as_seul|1982-07-01": _francs(14_600.0),
                  "plafond_seul|1982-07-01": _francs(26_400.0),
                  "plafond_couple|1982-07-01": _francs(47_200.0),
                  "avts|1983-01-01": _francs(11_300.0)},
        "references": {"avts|1982-07-01": "Décret 82/561 du 29/06/1982",
                       "as_seul|1982-07-01": "Décret 82/1143 du 29/12/1982"},
    }

    def enonce(serie, jour, francs, decret, forme="article"):
        return module.Enonce(serie, jour, _francs(francs), f"{francs} F", "ID", decret, forme)

    enonces = [enonce("avts", "1970-10-01", 1_750.0, "70-879", "notice"),
               enonce("avts", "1982-07-01", 10_900.0, "82-561"),
               enonce("as_seul", "1982-07-01", 14_600.0, "82-560"),
               enonce("plafond_seul", "1982-07-01", 26_400.0, "82-560"),
               enonce("plafond_couple", "1982-07-01", 47_200.0, "82-560"),
               enonce("avts", "1983-01-01", 10_300.0, "82-1142", "notice")]
    resultat = module.confronter(cnav, enonces)
    assert sorted(resultat["certifiees"]) == [
        "as_seul|1982-07-01", "avts|1970-10-01", "avts|1982-07-01",
        "plafond_couple|1982-07-01", "plafond_seul|1982-07-01"]
    assert [e.split(" : ")[0] for e in resultat["ecarts"]] == ["avts|1983-01-01"]
    assert [c.split(" : ")[0] for c in resultat["citations"]] == ["as_seul|1982-07-01"]
    annees, series = module.annees_certifiees(cnav, resultat["certifiees"])
    assert annees == [1970, 1971, 1972, 1973, 1974, 1975, 1976, 1977, 1978, 1979,
                      1980, 1981, 1982]
    assert series["supplementaire"] == {"1982": round(_francs(14_600.0), 6)}
    seuils = module.seuils_certifies(cnav, resultat["certifiees"], _francs(18.0))
    assert sorted(seuils) == ["1946", "1947", "1948", "1971"]
    assert seuils["1971"] == pytest.approx(_francs(1_750.0) / 4)


def test_l_avts_de_chaque_date_se_partage_entre_le_journal_officiel_et_la_caisse(
        verificateur, tmp_path, monkeypatch):
    """La table de la pension minimum et de R. 732-70 porte l'AVTS à chacune de
    ses dates : le Journal officiel certifie celles qu'un texte redit, l'AVTS
    seule ; la caisse garde les autres depuis 1945, jamais la loi de 1941."""
    (tmp_path / "cnav_avts.json").write_text(json.dumps({"datee": {
        "avts|1941-01-01": 1.0, "avts|1990-01-01": 2256.25, "avts|2010-04-01": 3181.67,
        "as_seul|1990-01-01": 2000.0}}), encoding="utf-8")
    (tmp_path / "jorf_avts.json").write_text(json.dumps({"certifiees": {
        "avts|1990-01-01": {"euros": 2256.25}, "as_seul|1990-01-01": {"euros": 2000.0}}}),
        encoding="utf-8")
    monkeypatch.setattr(verificateur, "BRUT", tmp_path)
    assert verificateur.source_pension_minimum_avant_1983_journal_officiel() == {
        ("1990-01-01",): 2256.25}
    assert verificateur.source_pension_minimum_avant_1983_cnav() == {("2010-04-01",): 3181.67}


def test_l_aspa_lit_l_annuel_du_texte_et_non_douze_fois_le_mensuel():
    """8 507,49 € par an, et non 708,95 × 12 = 8 507,40 €."""
    module = _aspa()
    article = (
        "allocation de solidarité aux personnes âgées est fixé : a) Pour les "
        "personnes seules, à : 8 507, 49 € par an à compter du 1er avril 2010 ;"
    )
    par_date, griefs = module.montants_dates([article])
    assert griefs == []
    assert par_date == {datetime.date(2010, 4, 1): 8507.49}


def test_un_transfert_coupe_ne_passe_pas_pour_une_lecture_complete():
    """Un dump à moitié lu n'a pas de trou : il a une fin prématurée.

    Les contrôles de continuité trouvent une telle série bonne — elle est
    simplement plus courte. C'est arrivé, et rien ne l'avait dit ; les quatre
    récupérateurs de la DILA vérifient donc le code de sortie de `curl`.
    """
    for nom in ("dila_legi_cnracl", "dila_legi_minimum_vieillesse",
                "jorf_plafond_securite_sociale", "sncf_contribution_employeur",
                "dila_legi_parametres_retraite"):
        module = _charger_script(nom, "scripts", "fetch", f"{nom}.py")
        source = (Path(__file__).resolve().parents[1] / "scripts" / "fetch"
                  / f"{nom}.py").read_text(encoding="utf-8")
        assert issubclass(module.TransfertIncomplet, RuntimeError), nom
        assert "if lecture.wait() != 0:" in source, nom
        assert "except TransfertIncomplet" in source, nom


def test_la_montee_en_charge_de_1993_est_codifiee():
    """R. 351-45 II porte la table que `docs/limites.md` croyait hors de portée."""
    module = _charger_script("dila_legi_parametres_retraite", "scripts", "fetch",
                             "dila_legi_parametres_retraite.py")
    article = (
        "I. - La durée d'assurance et de périodes reconnues équivalentes de 160 "
        "trimestres mentionnée au 1° de l'article R. 351-27 est applicable aux "
        "pensions prenant effet postérieurement au 31 décembre 2002, quelle que "
        "soit la date de naissance de l'assuré. II. - En ce qui concerne les "
        "pensions prenant effet avant le 1er janvier 2003, la durée d'assurance "
        "est de : 150 trimestres pour l'assuré né avant le 1er janvier 1934 ; "
        "151 trimestres pour l'assuré né en 1934 ; 152 trimestres pour l'assuré "
        "né en 1935 ; 159 trimestres pour l'assuré né en 1942."
    )
    table = module.duree_requise_1993([("1995-05-10", article)])
    # « né AVANT le 1er janvier 1934 » n'est pas « né en 1934 » : le premier
    # nombre de l'article ne doit pas se ranger sous la génération 1934.
    assert table == {1934: 151.0, 1935: 152.0, 1942: 159.0}


def _sre_mg():
    return _charger_script("sre_minimum_garanti", "scripts", "fetch",
                           "sre_minimum_garanti.py")


def test_le_service_publie_les_deux_bornes_du_minimum_garanti():
    """L'ancre de 2004 et le montant courant, que la page date elle-même."""
    module = _sre_mg()
    page = (
        "Le montant du minimum garanti est calculé sur la base : du traitement "
        "indiciaire brut au 1er janvier 2004 de l'indice majoré 227 (997,96 € "
        "par mois ou 11 975,57 € par an), revalorisé depuis cette date. Exemple "
        "pour 30 années de services : 16 396,19 € (montant du traitement "
        "indiciaire brut annuel de l'indice majoré 227 revalorisé au 01/01/2026) "
        "x 95 % = 15 576,38 €"
    )
    assert module.montants(page) == {2004: 11975.57, 2026: 16396.19}


def test_une_ancre_qui_se_contredit_est_refusee():
    """Le mensuel est l'arrondi de l'annuel divisé par douze ; sinon, mal lu."""
    module = _sre_mg()
    page = ("du traitement indiciaire brut au 1er janvier 2004 de l'indice "
            "majoré 227 (997,96 € par mois ou 13 000,00 € par an), revalorisé")
    with pytest.raises(module.PageIllisible):
        module.montants(page)


def test_une_page_reecrite_ne_passe_pas_en_silence():
    """Une source scrutée peut changer de rédaction : elle doit alors échouer."""
    module = _sre_mg()
    with pytest.raises(module.PageIllisible):
        module.montants("Le minimum garanti est calculé selon un barème.")


# -- les comptes du système de retraite, lus dans le rapport du COR ----------

#: Une feuille du COR réduite à son squelette : un en-tête d'années, deux
#: séries dont l'intitulé ne s'écrit qu'une fois, un marqueur « Obs » puis
#: « Sc. Ref », et — comme dans le vrai classeur — un SECOND bloc de données
#: complémentaires plus bas, sous une autre convention. Les indices sont ceux
#: que ``lecture_xlsx.feuilles`` rend : ``(ligne, colonne)``, à partir de zéro.
def _feuille_cor():
    grille = {
        (0, 0): "Figure 2.13 - Dépenses et ressources du système de retraite",
        (3, 3): 2002.0, (3, 4): 2003.0, (3, 5): 2004.0, (3, 6): 2005.0,
        (3, 7): 2006.0, (3, 8): 2007.0, (3, 9): 2008.0, (3, 10): 2009.0,
        (4, 1): "Dépenses", (4, 2): "Obs",
        (5, 2): "Sc. Ref",
        (6, 1): "Ressources", (6, 2): "Obs",
        (7, 2): "Sc. Ref",
        (9, 1): "Champ : ensemble des régimes légalement obligatoires.",
        # Second bloc, à ne jamais lire : son en-tête est plus bas.
        (12, 3): 2002.0, (12, 4): 2003.0, (12, 5): 2004.0, (12, 6): 2005.0,
        (12, 7): 2006.0, (12, 8): 2007.0, (12, 9): 2008.0, (12, 10): 2009.0,
        (13, 1): "Convention EEC", (13, 2): "Obs",
    }
    # Observé jusqu'en 2005, projeté ensuite ; 2005 est porté des deux côtés,
    # comme le fait le COR pour que sa courbe se raccorde sans trou.
    for colonne, valeur in zip(range(3, 7), (0.1178, 0.1188, 0.1196, 0.1213)):
        grille[(4, colonne)] = valeur
        grille[(6, colonne)] = valeur + 0.003
    for colonne, valeur in zip(range(6, 11), (0.1213, 0.1215, 0.1231, 0.1243,
                                              0.1332)):
        grille[(5, colonne)] = valeur
        grille[(7, colonne)] = valeur + 0.003
    for colonne in range(3, 11):
        grille[(13, colonne)] = 9.99
    return grille


def _cor():
    return _charger_script("cor_comptes_retraite", "scripts", "fetch",
                           "cor_comptes_retraite.py")


def test_l_intitule_du_cor_se_reporte_d_une_ligne_a_la_suivante():
    """« Dépenses » est écrit une fois, « Obs » et « Sc. Ref » sont dessous.

    Sans report, la ligne projetée n'aurait pas d'intitulé et la moitié de la
    série disparaîtrait — sans que rien ne le signale, puisque l'autre moitié
    serait complète.
    """
    series = _cor().lire_bloc(_feuille_cor())
    assert [(s["intitule"], s["marqueur"]) for s in series] == [
        ("Dépenses", "observe"), ("Dépenses", "projete"),
        ("Ressources", "observe"), ("Ressources", "projete"),
    ]


def test_le_second_bloc_d_une_feuille_du_cor_n_est_pas_lu():
    """Une feuille porte parfois des « données complémentaires » sous une autre
    convention, avec leur propre en-tête d'années. Seul le premier bloc est
    rendu : c'est celui que la figure trace, et celui dont les notes de bas de
    feuille disent le champ."""
    series = _cor().lire_bloc(_feuille_cor())
    assert len(series) == 4
    assert all(9.99 not in s["valeurs"].values() for s in series)


def test_l_annee_de_jonction_revient_a_l_observe():
    """Le COR porte l'année de jonction des DEUX côtés, pour que sa courbe se
    raccorde. Le critère 2 du manifeste tranche : l'observé prime, et il prime
    d'autant plus que le producteur donne la même valeur des deux côtés."""
    cor = _cor()
    rangees = cor._par_marqueur(cor.lire_bloc(_feuille_cor()), "Dépenses")
    assert max(rangees["observe"]) == "2005"
    assert min(rangees["projete"]) == "2006"
    assert set(rangees["observe"]) & set(rangees["projete"]) == set()
    assert rangees["observe"]["2005"] == pytest.approx(0.1213)


def test_la_serie_du_solde_se_prend_sans_la_nommer():
    """La figure du solde ne porte qu'une série marquée, sous un intitulé —
    « Convention EPR » — qui nomme une convention comptable et non la grandeur.
    On la prend donc comme la seule marquée de la feuille, et une feuille qui
    en porterait deux doit lever plutôt que d'en choisir une au hasard."""
    cor = _cor()
    seule = [s for s in cor.lire_bloc(_feuille_cor())
             if s["intitule"] == "Dépenses"]
    assert set(cor._par_marqueur(seule)["observe"]) == {
        "2002", "2003", "2004", "2005"}
    with pytest.raises(LookupError, match="ambigu"):
        cor._par_marqueur(cor.lire_bloc(_feuille_cor()))


def test_les_postes_du_cor_se_reconnaissent_sans_accent_ni_ponctuation():
    """Le COR reponctue ses libellés d'un rapport à l'autre — double espace,
    parenthèse ajoutée, accent perdu. Le code du poste se lit donc sur le début
    du libellé replié, et un libellé inconnu n'est pas deviné : il est écarté,
    et le contrôle de somme à un s'en apercevra."""
    verificateur = _verificateur()
    assert verificateur._code_poste(
        "Cotisations sociales hors contribution d'équilibre") == "cotisations"
    assert verificateur._code_poste(
        "Cotisations  sociales hors contribution d'equilibre (nouveau)"
    ) == "cotisations"
    assert verificateur._code_poste(
        "Subventions d'équilibre versées par l'État aux régimes spéciaux"
    ) == "subventions_equilibre"
    assert verificateur._code_poste("Produits exceptionnels") is None


def test_la_table_des_chaines_partagees_survit_a_une_coupure():
    """Une chaîne coupée en deux morceaux, et qui change de largeur au milieu.

    C'est le seul piège du lecteur BIFF, et il est silencieux : un
    enregistrement SST ne dépasse pas huit mille octets, la suite passe dans
    des CONTINUE, et la coupure peut tomber au milieu des CARACTÈRES d'une
    chaîne. La suite recommence alors par un octet qui redit leur largeur — une
    même chaîne peut donc être coupée en latin-1 et reprendre en UTF-16.

    Mal décodée, la table ne lève rien : elle DÉCALE. Toutes les chaînes
    suivantes glissent d'un cran, et un libellé se retrouve sous une autre
    ligne du tableau. D'où ce témoin synthétique, qui force les trois cas dans
    l'ordre où ils se présentent.
    """
    import struct
    module = _charger_script("lecture_xls", "scripts", "fetch", "lecture_xls.py")

    entete = struct.pack("<II", 3, 3)
    simple = struct.pack("<HB", 5, 0x00) + b"HELLO"          # huit bits
    large = struct.pack("<HB", 3, 0x01) + "ÉTÉ".encode("utf-16-le")
    # La troisième est coupée : quatre caractères ici, six dans le morceau
    # suivant, et la largeur change au passage. Dix caractères annoncés, dix
    # rendus — le compte est la moitié du test, puisqu'un décalage d'un seul
    # caractère fausserait toutes les chaînes suivantes.
    debut = struct.pack("<HB", 10, 0x00) + b"BONI"
    suite = bytes([0x01]) + "FICATI".encode("utf-16-le")

    chaines = module._chaines_partagees([entete + simple + large + debut, suite])
    assert chaines == ["HELLO", "ÉTÉ", "BONIFICATI"], chaines
    assert len(chaines[2]) == 10


def test_le_taux_des_militaires_est_date_par_l_entree_en_vigueur_du_decret():
    """La base ouvre la version de 2011 le 6 janvier ; le décret dit le 1er.

    Sans l'entrée en vigueur que le décret écrit, la règle du 1er janvier
    prêterait à 2011 le taux de 2010. Et une chaîne trouée — un décret que la
    base n'aurait pas gardé — est signalée, pas comblée en silence.
    """
    import sqlite3

    module = _charger_script("dila_legi_contribution_employeur", "scripts", "fetch",
                             "dila_legi_contribution_employeur.py")
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE doc (id TEXT, date TEXT, fin TEXT, nature TEXT, "
               "num TEXT, titre TEXT, texte TEXT)")
    fixation = ("portant fixation du taux de la contribution employeur due pour "
                "la couverture des charges de pension")
    db.executemany("INSERT INTO doc VALUES (?, ?, ?, ?, ?, ?, ?)", [
        ("A06", "2006-01-01", "2010-01-01", "Article DECRET", "2",
         "Décret n° 2006-23 du 5 janvier 2006 " + fixation,
         "Le taux de la contribution employeur à la charge de l'Etat pour les "
         "personnels militaires est fixé à 100 %."),
        ("A10", "2010-01-01", "2011-01-01", "Article DECRET", "1",
         "Décret n° 2010-53 du 14 janvier 2010 " + fixation,
         "Le taux […] est fixé à 62,14 % pour les personnels civils et à "
         "108, 63 % pour les personnels militaires."),
        ("A11", "2011-01-06", "2999-01-01", "Article DECRET", "1",
         "Décret n° 2011-11 du 4 janvier 2011 " + fixation,
         "Le taux […] est fixé à 65,39 % pour les personnels civils et à "
         "114,14 % pour les personnels militaires."),
        ("E11", "2011-01-06", "2999-01-01", "Article DECRET", "4",
         "Décret n° 2011-11 du 4 janvier 2011 " + fixation,
         "Les dispositions du présent décret entrent en vigueur à compter du "
         "1er janvier 2011."),
    ])
    serie, lus, griefs = module.serie_militaires(db)
    assert serie[2006] == pytest.approx(1.0)
    assert serie[2009] == pytest.approx(1.0)
    assert serie[2010] == pytest.approx(1.0863)
    assert serie[2011] == pytest.approx(1.1414)
    assert serie[module.DERNIERE_ANNEE] == pytest.approx(1.1414)
    assert lus == ["A06", "A10", "A11"]
    assert griefs == []

    db.execute("DELETE FROM doc WHERE id = 'A10'")
    _, _, griefs = module.serie_militaires(db)
    assert len(griefs) == 1
    assert "A06" in griefs[0] and "A11" in griefs[0]


def test_le_fspoeie_d_avant_2000_est_date_par_les_decrets_qui_fixent_son_taux():
    """L'article 28 du décret de 1965 dit 9 % jusqu'en 2002 ; deux décrets non.

    La base LEGI garde du décret n° 65-836 une version de l'article 28 ouverte
    le 31 décembre 1988, qui court jusqu'en 2002 et porte « le taux de la
    contribution de l'Etat est fixé à 9 % ». Les décrets n° 91-239 et
    n° 98-1169 fixent ce taux À CÔTÉ de l'article, sans le récrire : 10,34 %
    pour les rémunérations versées à compter du 1er février 1991, 24 % à
    compter du 1er janvier 1999. Ce sont eux qui datent le taux, par la date
    d'effet qu'ils écrivent, et la règle du 1er janvier laisse 1991 à 9 %.
    Avant la première version lue, rien ; depuis 2000, le jaune pensions prend
    le relais. La version que les décrets contredisent est signalée.
    """
    import sqlite3

    module = _charger_script("dila_legi_contribution_employeur", "scripts", "fetch",
                             "dila_legi_contribution_employeur.py")
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE doc (id TEXT, date TEXT, fin TEXT, nature TEXT, "
               "num TEXT, titre TEXT, texte TEXT)")
    decret_1965 = ("Décret n°65-836 du 24 septembre 1965 RELATIF AU REGIME DES "
                   "PENSIONS DES OUVRIERS DES ETABLISSEMENTS INDUSTRIELS DE L'ETAT")
    article_28 = ("I - Les personnels visés à l'article 1er supportent une retenue "
                  "de {} %, calculée sur les émoluments représentés […] IV - Le taux "
                  "de la contribution de l'Etat est fixé à {} % des mêmes émoluments. "
                  "V - La double contribution prévue aux paragraphes précédents est "
                  "versée au fonds spécial visé à l'article 2.")
    fixation = ("Le taux de la contribution prévue au IV de l'article 28 du décret "
                "du 24 septembre 1965 susvisé est fixé à {}. Cette disposition est "
                "applicable aux rémunérations versées à compter du {}.")
    db.executemany("INSERT INTO doc VALUES (?, ?, ?, ?, ?, ?, ?)", [
        ("A82", "1982-04-02", "1983-12-30", "Article DECRET", "28", decret_1965,
         article_28.format("6", "9")),
        ("A88", "1988-12-31", "2002-01-01", "Article DECRET", "28", decret_1965,
         article_28.format("8,9", "9")),
        ("A02", "2002-01-01", "2004-01-01", "Article DECRET", "28", decret_1965,
         article_28.format("7,85", "24")),
        ("D91", "1991-03-03", "1999-01-01", "Article DECRET", "3",
         "Décret n°91-239 du 1 mars 1991 relatif aux taux des cotisations du "
         "régime des pensions des ouvriers des établissements industriels de l'Etat",
         fixation.format("10,34 p. 100", "1er février 1991")),
        ("D98", "1998-12-22", "2009-01-01", "Article DECRET", "1",
         "Décret n°98-1169 du 21 décembre 1998 relatif au taux des cotisations du "
         "régime des pensions des ouvriers des établissements industriels de l'Etat",
         fixation.format("24 %", "1er janvier 1999")),
    ])
    serie, lus, griefs = module.serie_fspoeie(db)
    assert 1982 not in serie
    assert serie[1983] == pytest.approx(0.09)
    assert serie[1990] == pytest.approx(0.09)
    assert serie[1991] == pytest.approx(0.09)
    assert serie[1992] == pytest.approx(0.1034)
    assert serie[1998] == pytest.approx(0.1034)
    assert serie[1999] == pytest.approx(0.24)
    assert max(serie) == 1999
    assert lus == ["A82", "A88", "D91", "D98"]
    assert len(griefs) == 2
    assert all("A88" in grief for grief in griefs)
    assert "D91" in griefs[0] and "D98" in griefs[1]


# -- le recoupement aux barèmes de l'IPP (action 89) ---------------------------


def test_le_recuperateur_de_l_ipp_rend_chaque_parametre_a_son_chemin(tmp_path):
    """Ses dates en texte, la valeur nulle qui ferme le paramètre, son unité, et
    la référence que l'IPP donne à une marche : celles du fichier valent pour
    chacun de ses paramètres. Les fichiers d'index ne portent pas de valeur."""
    module = _charger_script("ipp_baremes_retraites", "scripts", "fetch",
                             "ipp_baremes_retraites.py")
    dossier = tmp_path / "retraites" / "secteur_prive" / "agirc"
    dossier.mkdir(parents=True)
    (dossier / "index.yaml").write_text("description: Agirc\n", encoding="utf-8")
    (dossier / "gmp.yaml").write_text(
        "description: Garantie minimale de points\n"
        "metadata:\n"
        "  reference:\n"
        "    1997-01-01:\n"
        "      title: BSP n° 36 du 31/01/1997\n"
        "garantie_minimale_points:\n"
        "  description: Garantie\n"
        "  values:\n"
        "    1947-01-01:\n"
        "      value: 144\n"
        "    1997-01-01:\n"
        "      value: 120\n"
        "    2018-01-12:\n"
        "      value: null\n"
        "  metadata:\n"
        "    unit: point\n",
        encoding="utf-8")
    assert module.feuilles(tmp_path, ("retraites",)) == {
        "retraites/secteur_prive/agirc/gmp/garantie_minimale_points": {
            "valeurs": {"1947-01-01": 144, "1997-01-01": 120, "2018-01-12": None},
            "unite": "point",
            "references": {"1997-01-01": ["BSP n° 36 du 31/01/1997"]},
        }
    }


def test_la_valeur_nulle_de_l_ipp_ferme_son_parametre(verificateur):
    valeurs = {"1947-01-01": 144, "1997-01-01": 120, "2018-01-12": None}
    assert verificateur._ipp_en_vigueur(valeurs, "1996-12-31") == ("1947-01-01", 144)
    assert verificateur._ipp_en_vigueur(valeurs, "2019-01-01") == ("2018-01-12", None)
    assert verificateur._ipp_en_vigueur(valeurs, "1946-12-31") == (None, None)


def test_un_ecart_a_l_ipp_n_est_admis_que_declare_et_tant_qu_il_dure(verificateur):
    """Le recoupement ne certifie rien. Il dit OK quand les deux lectures
    concordent à l'arrondi du dépôt, et compte les écarts que le dépôt a
    tranchés ; un écart que rien ne déclare est SUSPECT, et une déclaration
    que l'IPP rejoint, ou qui ne vise plus aucune marche, l'est aussi."""
    lignes = verificateur._verdict_ipp("revalorisation_salaires", [
        ("1983-01-01", 1.04, 1.04, 5e-4),
        ("1983-07-01", 1.04, 1.0, 5e-4),
        ("1984-01-01", 1.018, 1.0182, 5e-4),
        ("1989-01-01", 1.013, 1.0, 5e-4),
        ("1990-01-01", 1.0215, 1.0215, 5e-4),
    ], {"1983-07-01": "E11", "1990-01-01": "E11", "1995-01-01": "E11"})
    assert lignes[0].startswith("OK")
    assert "2 marches concordent" in lignes[0] and "1 écart tranché" in lignes[0]
    suspects = [ligne for ligne in lignes[1:] if ligne.startswith("SUSPECT")]
    assert len(suspects) == 3 and len(lignes) == 4
    assert "1989-01-01" in suspects[0] and "rien ne le déclare" in suspects[0]
    assert "1990-01-01" in suspects[1] and "concorde" in suspects[1]
    assert "1995-01-01" in suspects[2] and "aucune marche" in suspects[2]


def test_deux_series_datees_se_comparent_a_chaque_date_de_l_une_ou_de_l_autre(
        verificateur):
    """Une marche que l'IPP date six mois trop tôt se voit à sa date : la valeur
    en vigueur au dépôt n'y est pas encore la sienne. Hors de la période que
    les deux séries couvrent, rien ne se compare."""
    depot = {"2003-01-01": "7.7313", "2004-01-01": "7.8627",
             "2019-01-01": "9.2238", "2020-01-01": "9.3160"}
    ipp = {"2002-01-01": 7.6171, "2003-01-01": 7.7313, "2003-07-01": 7.8627,
           "2019-01-01": 9.2238}
    assert [c[:3] for c in verificateur._marches_datees(depot, ipp)] == [
        ("2003-01-01", 7.7313, 7.7313),
        ("2003-07-01", 7.7313, 7.8627),
        ("2004-01-01", 7.8627, 7.8627),
        ("2019-01-01", 9.2238, 9.2238),
    ]
    # Un coefficient vaut à sa date, et 1 là où rien n'est revalorisé ; les
    # francs de l'IPP se lisent en euros, à la parité légale.
    coefficients = verificateur._marches_datees(
        {"2008-01-01": "1.011", "2008-09-01": "1.008"},
        {"2008-01-01": 1.011, "2008-06-01": 1.002, "2008-09-01": 1.008},
        coefficient=True)
    assert [c[:3] for c in coefficients] == [
        ("2008-01-01", 1.011, 1.011), ("2008-06-01", 1.0, 1.002),
        ("2008-09-01", 1.008, 1.008)]
    (_, depot_francs, ipp_francs, tolerance), = verificateur._marches_datees(
        {"1972-07-01": "101.732278"}, {"1972-07-01": 667.32}, unite="francs")
    assert ipp_francs == pytest.approx(667.32 / 6.55957)
    # La tolérance est l'arrondi le plus large des deux lectures : ici le
    # centime de franc de l'IPP. Il écrit l'Arrco à quatre décimales, et en
    # euros dès 2001. Un entier de l'IPP est tenu pour exact : 1 593,67 €
    # contre 1 594 € reste un écart.
    assert tolerance == pytest.approx(0.005 / 6.55957)
    arrco = verificateur._marches_datees(
        {"2000-04-01": "1.017090", "2001-04-01": "1.036390"},
        {"2000-04-01": 6.6717, "2001-04-01": 1.0364}, unite="francs", euros_des=2001)
    assert [c[2] for c in arrco] == [pytest.approx(6.6717 / 6.55957), 1.0364]
    assert [c[3] for c in arrco] == [pytest.approx(5e-5 / 6.55957), pytest.approx(5e-5)]
    (_, _, _, tolerance), = verificateur._marches_datees(
        {"2014-01-01": "1593.67"}, {"2014-01-01": 1594})
    assert tolerance == pytest.approx(0.005)


def test_deux_colonnes_de_la_cnav_rendent_le_coefficient_que_l_ipp_date(verificateur):
    """La Cnav publie des colonnes, l'IPP des coefficients : le rapport de deux
    colonnes voisines, lu sur l'année du plus fort coefficient, est le produit
    des coefficients de l'IPP entre leurs dates — 1 quand il n'en date aucun —,
    à un demi pour mille près, ou à l'arrondi des deux valeurs s'il est plus
    large : toutes les colonnes de la Cnav ne sont pas le produit exact de la
    précédente, et la plus petite revalorisation, 1,001, reste au-dessus."""
    colonnes = {
        "1982-07-01": {1950: "100.00", 1960: "50.00"},
        "1983-01-01": {1950: "104.00", 1960: "52.00"},
        "1983-07-01": {1950: "108.16", 1960: "54.08"},
        "1984-01-01": {1950: "110.11", 1960: "55.05"},
    }
    comparaisons = verificateur._rapports_de_colonnes(
        colonnes, {"1983-01-01": 1.04, "1984-01-01": 1.018})
    assert [c[0] for c in comparaisons] == ["1983-01-01", "1983-07-01", "1984-01-01"]
    assert comparaisons[0][1:3] == (pytest.approx(1.04), pytest.approx(1.04))
    assert comparaisons[1][1:3] == (pytest.approx(1.04), 1.0)
    assert comparaisons[2][1:3] == (pytest.approx(110.11 / 108.16), pytest.approx(1.018))
    assert comparaisons[1][3] == pytest.approx(5e-4 * 1.04)
    (_, _, _, large), = verificateur._rapports_de_colonnes(
        {"1953-04-01": {1947: "3.26"}, "1955-04-01": {1947: "3.55"}},
        {"1955-04-01": 1.09})
    assert large == pytest.approx(3.55 / 3.26 * (0.005 / 3.26 + 0.005 / 3.55))


def test_une_generation_de_l_ipp_se_lit_a_la_feuille_de_sa_date_de_naissance(
        verificateur):
    """L'IPP range ses générations par date de naissance (« after_1961_09_01 ») ;
    le dépôt écrit 1961,667 les assurés nés à compter du 1er septembre 1961. La
    valeur est celle de la législation en vigueur au jour dit ; un âge se lit
    en années et en mois."""
    feuilles = {
        "p/before_1934_01_01": {"valeurs": {"1983-01-01": 150}},
        "p/after_1961_01_01": {"valeurs": {"1983-01-01": None, "2015-01-01": 168}},
        "p/after_1961_09_01": {"valeurs": {"1983-01-01": None, "2015-01-01": 168,
                                           "2023-09-01": 169}},
    }
    assert verificateur._ipp_generation(feuilles, "p", 1961.667, "2026-08-31") == 169
    assert verificateur._ipp_generation(feuilles, "p", 1961.667, "2023-08-31") == 168
    assert verificateur._ipp_generation(feuilles, "p", 1961, "2026-08-31") == 168
    assert verificateur._ipp_generation(feuilles, "p", 1930, "2026-08-31") == 150
    ages = {"a/after_1956_07_01/annee": {"valeurs": {"2011-07-01": 55}},
            "a/after_1956_07_01/mois": {"valeurs": {"2011-07-01": 4}}}
    assert verificateur._ipp_generation(ages, "a", 1956.5, "2026-12-31",
                                        age=True) == pytest.approx(55 + 4 / 12)


def test_le_controle_de_l_ipp_lit_les_tables_telles_qu_elles_sont_ecrites(
        verificateur, monkeypatch):
    """Une revalorisation des pensions que l'IPP daterait autrement que le
    dépôt est SUSPECTE ; les tables dont l'IPP ne porte pas le paramètre sont
    dites hors de sa portée, sans fausse réussite ; sans fichier, rien."""
    lignes = verificateur.charger_csv(
        verificateur.REFERENCE / "legislation" / "revalorisation_pensions.csv")
    pensions = {ligne["date_effet"]: float(ligne["coefficient"]) for ligne in lignes}
    pensions["1950-01-01"] = 1.20
    brut = {"commit": "fe2cdff", "date": "2026-09-21", "feuilles": {
        "retraites/secteur_prive/regime_general_cnav/revalorisation_pension": {
            "valeurs": pensions, "unite": "/1", "references": {}}}}
    monkeypatch.setattr(verificateur, "_lire_json", lambda nom, script: brut)
    messages = verificateur.controle_recoupement_ipp()
    suspects = [m for m in messages if m.startswith("SUSPECT")]
    assert len(suspects) == 1 and "revalorisation_pensions" in suspects[0]
    assert "1950-01-01" in suspects[0]
    assert any(m.startswith("IGNORÉ") and "valeurs_service_datees" in m for m in messages)

    def absent(nom, script):
        raise verificateur.SourceAbsente(f"{nom} absent (lancer {script})")

    monkeypatch.setattr(verificateur, "_lire_json", absent)
    (ignore,) = verificateur.controle_recoupement_ipp()
    assert ignore.startswith("IGNORÉ") and "ipp_baremes_retraites.py" in ignore
