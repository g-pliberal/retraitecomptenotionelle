"""Les fiches de régime confrontées, ligne à ligne, aux listes officielles.

Le propriétaire, le 25 décembre 2026 : « Est-ce qu'on a les bons régimes de retraite ? On
avait déjà des erreurs en fusionnant ou en séparant des régimes. » Les
vérifications d'avant partaient de nos fiches, et ne voyaient donc ni un régime
absent, ni deux régimes que nous seuls réunissions. Celle-ci part des listes que
l'État publie : ``data/reference/regimes/_listes_officielles.yaml`` en recopie
chaque ligne, avec la fiche qui la porte ou la raison pour laquelle ce n'est pas
un régime de retraite.

Trois fautes la font rougir : une ligne sans réponse, c'est un régime oublié ;
deux lignes d'une même liste sur une seule fiche, ou une ligne sur une fiche qui
en réunit d'autres, c'est une fusion que la source ne fait pas ; un régime
qu'aucune liste ne nomme et dont rien ne dit d'où il vient, c'est peut-être une
séparation de trop.

Cinq listes ont d'abord été comparées à l'œil : un sigle, au bas de celle des
impôts, a échappé à la lecture (UCREPPSA, les salariés des assurances). Une liste
se recopie donc ici avant qu'on dise ce qu'elle apprend.

Deux autres viennent du propriétaire, le même jour : « il ne faut pas
négliger les caisses qu'on aurait manquées ou les anciennes caisses. Il se peut
que nous ayons manqué des caisses qui délivrent encore des retraites. » Aucune des
listes d'avant ne dit les caisses de retraite supplémentaire, d'entreprise ou de
métier : le rapport du Gouvernement de 2010 nomme les soixante-dix-huit qui
devaient se transformer ou fermer, et le Journal officiel, un à un, les fonds agréés
depuis 2018.

La toute dernière, le tableau des quarante-deux situations de l'annexe « Pensions »
au budget de 2027, vient de deux recherches que le propriétaire a demandées à une
autre intelligence artificielle, le même jour. Trois corrections en sont nées, qui
ont ici leur test, écrit sur la source officielle, non sur la recherche.

Le 26 décembre 2026, l'analyse d'une troisième a conduit à un tableau de l'Union
Retraite qui dit QUI cotise à quelles caisses, métier par métier. Aucune des listes ne
le disait, et nos statuts s'en écartaient : le navigant cotisait à l'Agirc-Arrco en
plus de sa caisse, dont ce tableau fait sa seule complémentaire, et le maître de
l'enseignement privé recruté depuis 2017 aussi, qui est à l'Ircantec.

Le même jour, l'analyse de ChatGPT, une quatrième, n'a nommé aucun régime qui nous
manque. Elle a fait trouver, dans les textes qu'elle suit, ce que nos fiches disaient
mal de ceux qu'elles couvrent : leurs tests sont plus bas, chacun sur son texte.

Sa seconde analyse, le même jour, en nomme deux que nous n'avions pas : les transports
en commun lyonnais et le chemin de fer de La Mure. La page 36 du budget de 2023 les
disait déjà, et nous n'avions recopié que la page 35 ; les comptes de la Cnav les
nomment parmi les régimes fermés qu'elle équilibre, une liste qui manquait ici.

Celle de Perplexity, une cinquième, n'en nomme aucun que nous n'ayons pas. Elle donnait
pour la liste légale des régimes spéciaux celle d'un décret de 2014 sur la pénibilité, qui
entre ici pour ce qu'elle est ; la liste légale, R. 711-1, y était déjà. En cherchant
ailleurs les listes de la Cnav, dont le site ne répondait plus, on a trouvé celle dont se
sert chaque employeur : les codes de régime de la déclaration sociale nominative.

Celle de DeepSeek, le 27 décembre 2026, n'en nomme aucun non plus. De ses sources, une seule
liste n'était pas ici : les régimes complémentaires dont la loi approuve les comptes. Celle de
Muse Ember, le même jour, n'en nomme aucun, et sa seule liste nouvelle est un tableau de la DREES.

Le 28 décembre 2026, le site de la Cnav répond de nouveau : ses trois listes entrent, lues à la
source et non plus aux extraits d'un moteur de recherche, qui en cachaient deux lignes. Chaque
régime en cours y avait sa fiche. Mais l'une d'elles nomme le personnel de l'Assemblée de l'Union
française, que nous ne connaissions pas : les comptes de l'Assemblée nationale montrent qu'elle
paie encore les pensions de trois régimes fermés, dont nous n'avions qu'un, mal décrit.

Le propriétaire a demandé, le même jour, de fouiller « encore plus de cette manière » : partir
de qui paie. La Cnav publie, pour la déclaration que fait chaque mois quiconque verse une
pension, la table des régimes que son auteur peut y nommer. Ses quarante-huit codes entrent
ici, et tous avaient leur fiche. Ce que les comptes ont fait trouver n'est dans aucune liste :
la Sacem verse à ses auteurs et à ses compositeurs une allocation par points.
"""

from __future__ import annotations

import re

import pytest

from retraite_notionnelle.calendrier import DateMois
from retraite_notionnelle.config import RACINE_DONNEES
from retraite_notionnelle.donnees.affiliations import Affiliations, rang_borne
from retraite_notionnelle.donnees.caisses_du_site import bulles
from retraite_notionnelle.donnees.chargement import charger_yaml
from retraite_notionnelle.donnees.regimes import (
    charger_gestionnaires, charger_inventaire, fichiers_de_regimes)

FICHIER = RACINE_DONNEES / "reference" / "regimes" / "_listes_officielles.yaml"

#: Les listes qu'on relit, et le nombre de leurs lignes, compté dans la source.
LISTES = {
    # Annexe 1 du PLFSS 2027, tableau 2, p. 23 : trente et une lignes.
    "plfss_2027_annexe_1": 31,
    # L. 134-3 : le 1°, le 2°, et les douze lettres du 3°, de a à l.
    "css_l_134_3": 14,
    # Convention du GIP, 3° : trente-cinq membres.
    "gip_union_retraite": 35,
    # PAP 2023, programme 198 : les trois lignes de la colonne « Régime », p. 35, et
    # les « deux régimes » de la page 36, que cette liste oubliait.
    "budget_2023_programme_198": 3 + 2,
    # États financiers 2025 de la Cnav, p. 51 : les cinq régimes fermés en 2023, celui
    # de la SNCF, et les huit « autres régimes déjà fermés ».
    "cnav_2025_regimes_fermes": 5 + 1 + 8,
    # PAP 2027, programme 195 : ses neuf actions.
    "budget_2027_programme_195": 9,
    # R. 711-1 : du 1° au 10°.
    "css_r_711_1": 10,
    # Décret n° 2014-1617, article 1er : du 1° au 10°.
    "compte_penibilite_2014": 10,
    # Site de l'Assurance retraite, « Régimes spéciaux de retraite » : ses puces.
    "assurance_retraite": 19,
    # Base législative de l'Assurance retraite, « Régimes de base obligatoires de sécurité
    # sociale » : dix régimes, vingt et un « régimes spéciaux », six « intégrés au régime
    # général ». Elle répète ensuite les supprimés, qui ont leur page.
    "cnav_regimes_de_base": 10 + 21 + 6,
    # Même base, « Régimes spéciaux » : treize relèvent de l'article D. 173-1 du code de la
    # sécurité sociale, cinq sont intégrés au régime général, six relèvent de D. 173-15.
    "cnav_regimes_speciaux": 13 + 5 + 6,
    # Même base, le tableau « Régimes spéciaux supprimés » : une date et un décret par ligne.
    "cnav_regimes_supprimes": 22,
    # États financiers de l'Assemblée nationale pour 2025, note 15, p. 43 : les neuf lignes
    # de ses « engagements de pensions et retraites et engagements assimilés ».
    "assemblee_2025_engagements": 9,
    # BOI-ANNX-000341 : du « I » au « IV - Divers », une ligne par catégorie.
    "impots_france_italie": 42,
    # Budget de 2026, tableau 6 : sept subventions et sept compensations.
    "budget_2026_protection_sociale": 14,
    # Décret n° 93-426, article 2 : trente-sept organismes, puis les communes et
    # les établissements publics des trois départements d'Alsace-Moselle.
    "fonds_special_1993": 43,
    # Décret n° 84-104, article 2 : ce que la liste de 1993 ne nomme plus.
    "fonds_special_1984": 4,
    # Rapport du Gouvernement au Parlement d'octobre 2010, annexe 2, p. 34 à 36.
    # La direction de la sécurité sociale en compte autant, à part : `DEVENIR`.
    "institutions_supplementaires_2010": 78,
    # Journal officiel, de 2018 au 20 décembre 2026 : les décisions de l'Autorité
    # de contrôle prudentiel « portant agrément » d'un fonds de retraite
    # professionnelle supplémentaire.
    "fonds_supplementaires_agrees": 24,
    # Annexe « Pensions de retraite de la fonction publique » du projet de budget de
    # 2027, p. 25 : « 26 régimes de retraite de base », « 16 régimes de retraite
    # complémentaire et 3 régimes de retraite additionnels ». Son tableau 4 les nomme.
    "budget_2027_pensions": 26 + 16 + 3,
    # L'Union Retraite devant le Conseil d'orientation des retraites, le 24 septembre
    # 2026, p. 3 : cinq « régimes manquants » à son groupement, quatre « autres ».
    "union_retraite_hors_du_gip": 5 + 4,
    # Caisse des dépôts, notice d'information d'octobre 2025, partie 11 : les fonds du
    # traitement « Gérer les retraites », de l'Ircantec au supplément familial.
    "caisse_des_depots_2025": 25,
    # Cahier technique de la déclaration sociale nominative de 2027, p. 194 et 195 :
    # vingt-deux codes de régimes français, Monaco et le travailleur non assujetti, et
    # cinq absences d'affiliation.
    "declaration_sociale_2027_base": 22 + 2 + 5,
    # Le même, p. 293 : les codes de la retraite complémentaire.
    "declaration_sociale_2027_complementaire": 9,
    # Déclaration des pensions versées (PASRAU), norme de 2027 : la table « Régime
    # verseur » de la Cnav, un code par ligne.
    "cnav_regimes_verseurs": 48,
    # Annexe 4 du projet de loi d'approbation des comptes de la Sécurité sociale pour
    # 2025, p. 5 : les huit lignes de son tableau 1, sans le total.
    "comptes_2025_complementaires": 8,
    # DREES, « Les retraités et les retraites », édition 2026, p. 295 : les douze métiers
    # de son tableau « La diversité des régimes de retraite ».
    "drees_2026_diversite": 12,
}

#: Ce qu'une ligne nomme et qui n'a pas de fiche (``sans_fiche``). Un trou de plus
#: se déclare ici : il ne s'ouvre pas sans qu'on le voie.
CHAMBRES = "Chambres de commerce et d'industrie de Colmar, de Strasbourg, de Toulon, de la Moselle"
SANS_FICHE = {"assurance_retraite": [CHAMBRES], "cnav_regimes_speciaux": [CHAMBRES]}

#: Ce qu'étaient devenues, au 31 décembre 2009, les caisses de retraite
#: d'entreprise ou de métier : combien ont confié leur argent à un assureur, et
#: combien n'en avaient pas à confier. Tableau de la direction de la sécurité
#: sociale, note du 16 juin 2010, partie II (Conseil d'orientation des retraites,
#: document 1364) : 40 dissolutions, 34 institutions de gestion, un agrément et
#: trois fusions, soit 78.
DEVENIR = {"dissolution": (12, 28), "gestion": (21, 13), "agrément": (1, 0), "fusion": (3, 0)}

#: Ce que chaque caisse versait en 1993 au fonds spécial d'allocation vieillesse,
#: en francs, « pour chacun des avantages de vieillesse » qu'elle servait (décret
#: n° 93-426, article 1er ; code de la sécurité sociale, D. 814-23).
FRANCS_PAR_PENSION = 219


@pytest.fixture(scope="module")
def listes() -> dict:
    return {liste["code"]: liste for liste in charger_yaml(FICHIER)["listes"]}


@pytest.fixture(scope="module")
def qui_cotise_ou() -> dict:
    """Le tableau de l'Union Retraite : les caisses de chaque métier, et nos statuts."""
    return charger_yaml(FICHIER)["qui_cotise_ou"]


@pytest.fixture(scope="module")
def fiches() -> dict:
    """Le bloc de chaque fiche de la page, par code de régime."""
    return {bulle["regime"]: bulle for bulle in bulles(RACINE_DONNEES).values()}


def test_chaque_liste_est_recopiee_en_entier(listes):
    assert set(LISTES) <= set(listes)
    for code, nombre in LISTES.items():
        assert len(listes[code]["lignes"]) == nombre, code
    for code, liste in listes.items():
        assert liste["titre"] and liste["source"], code
        noms = [ligne["nom"] for ligne in liste["lignes"]]
        assert len(set(noms)) == len(noms), code


def test_chaque_ligne_a_sa_fiche_ou_dit_pourquoi_elle_n_est_pas_un_regime(listes):
    connus = {ligne.code for ligne in charger_inventaire(RACINE_DONNEES)}
    for code, liste in listes.items():
        for ligne in liste["lignes"]:
            assert ("regimes" in ligne) != ("hors" in ligne), (code, ligne["nom"])
            assert set(ligne.get("regimes") or ()) <= connus, (code, ligne["nom"])
            assert ligne.get("regimes") or len(ligne["hors"].split()) >= 4, (code, ligne["nom"])


def test_deux_lignes_d_une_liste_ne_tombent_pas_sur_la_meme_fiche(listes):
    """La source les compte à part : la fiche qui les réunirait les fusionne à
    tort. C'est ce qui était arrivé aux chemins de fer d'Afrique du Nord et aux
    régies d'outre-mer, i et j de l'article L. 134-3."""
    for code, liste in listes.items():
        portees: dict[str, str] = {}
        for ligne in liste["lignes"]:
            for regime in ligne.get("regimes") or ():
                if "ensemble" in ligne:
                    continue
                assert regime not in portees, (code, portees.get(regime), ligne["nom"])
                portees[regime] = ligne["nom"]


def test_une_ligne_ne_tombe_pas_sur_une_fiche_qui_en_reunit_d_autres(listes, fiches):
    """La préfecture du Haut-Rhin a sa ligne aux Comptes de la Sécurité sociale :
    la ranger parmi les collectivités d'Alsace-Moselle, que personne ne compte,
    effaçait un régime que l'État compte."""
    for code, liste in listes.items():
        for ligne in liste["lignes"]:
            for regime in ligne.get("regimes") or ():
                if fiches.get(regime, {}).get("reunit"):
                    assert "ensemble" in ligne, (code, ligne["nom"], regime)


def test_le_tableau_de_l_union_retraite_range_chaque_statut(qui_cotise_ou):
    """Onze métiers, les deux recrutements de sa note 1, les dix sections de la
    CNAVPL et la caisse des avocats, les dix régimes à statut particulier. Un statut
    qu'aucune ligne ne porte dit ce qui en décide."""
    lignes = qui_cotise_ou["lignes"]
    assert len(lignes) == 11 + 2 + (10 + 1) + 10
    assert len({ligne["nom"] for ligne in lignes}) == len(lignes)
    ranges = {statut for ligne in lignes for statut in ligne["statuts"]}
    hors = qui_cotise_ou["hors_du_tableau"]
    assert not ranges & set(hors)
    assert ranges | set(hors) == set(Affiliations(RACINE_DONNEES).codes)
    for statut, raison in hors.items():
        assert len(raison.split()) >= 4, statut


def test_chaque_statut_cotise_aux_caisses_que_l_union_retraite_lui_donne(qui_cotise_ou):
    """Le navigant : « L'Assurance retraite » et la « CRPN », et rien d'autre
    (``tests/test_regimes_du_navigant.py``). L'agent non titulaire de l'État et des
    collectivités publiques : « L'Assurance retraite » et l'« Ircantec », et le
    maître de l'enseignement privé, agent public contractuel, avec lui
    (``tests/test_regimes_des_maitres_du_prive.py``)."""
    affiliations = Affiliations(RACINE_DONNEES)
    organismes = {ligne.code: ligne.gestionnaires for ligne in charger_inventaire(RACINE_DONNEES)}
    ecarts = {}
    for ligne in qui_cotise_ou["lignes"]:
        entree = DateMois.depuis_rang(rang_borne(ligne.get("entres", "2026-01")))
        for statut in ligne["statuts"]:
            attendues = set(ligne["caisses"])
            if statut in ligne.get("en_plus", {}):
                caisse, raison = ligne["en_plus"][statut]
                assert len(raison.split()) >= 4, statut
                attendues.add(caisse)
            lues = {caisse for regime in affiliations.regimes(statut, 2026, entree)
                    for caisse in organismes[regime]}
            if lues != attendues:
                ecarts[ligne["nom"], statut] = (sorted(lues), sorted(attendues))
    assert not ecarts


def test_ce_qui_n_a_pas_de_fiche_se_declare(listes):
    sans = {}
    for code, liste in listes.items():
        for ligne in liste["lignes"]:
            if "sans_fiche" in ligne:
                sans.setdefault(code, []).append(ligne["nom"])
                assert len(ligne["sans_fiche"].split()) >= 4, (code, ligne["nom"])
    assert sans == SANS_FICHE


def test_le_decret_de_1993_compte_les_pensions_de_chaque_caisse(listes, fiches, notes):
    """Une caisse versait 219 F par pension servie : chaque montant en est un
    multiple, ce qui prouve la recopie, et dit combien de retraités avaient deux
    fiches dont personne ne publie l'effectif."""
    pensions: dict[str, int] = {}
    caisses = 0
    for ligne in listes["fonds_special_1993"]["lignes"]:
        francs = ligne["francs"]
        montants = francs if isinstance(francs, dict) else {ligne["nom"]: francs}
        for nom, montant in montants.items():
            assert montant % FRANCS_PAR_PENSION == 0, nom
        caisses += len(montants)
        regime, = ligne["regimes"]
        pensions[regime] = pensions.get(regime, 0) + sum(montants.values()) // FRANCS_PAR_PENSION
    assert caisses == 115
    assert pensions["regime_general"] == 7_939_526
    alsace = f"{pensions['caisses_locales_alsace_moselle']:,}".replace(",", " ")
    assert f"{alsace} pensions" in fiches["caisses_locales_alsace_moselle"]["effectifsManquent"]
    assert f"{pensions['cantonniers_etat']} pensions" in " ".join(
        notes["cantonniers_etat"]["notes"].split())


def test_un_fonds_que_son_gestionnaire_ne_nomme_plus_ne_verse_plus_de_pensions(listes, fiches):
    """La Caisse des dépôts nommait en 2006 les pensions des chemins de fer de l'Hérault
    et des cantonniers de l'Isère ; en octobre 2025, elle nomme jusqu'à la SUDAC et aux
    régies d'outre-mer, et plus elles. La fiche écrivait qu'elles se versaient encore."""
    de_2006, de_2025 = (
        {regime for ligne in listes[code]["lignes"] for regime in ligne.get("regimes") or ()}
        for code in ("caisse_des_depots_2006", "caisse_des_depots_2025"))
    # L'Imprimerie nationale a perdu son dernier pensionné en 2013 ; les fonctionnaires de
    # la Caisse des dépôts sont à l'État, que cette liste n'a pas à nommer.
    assert de_2006 - de_2025 == {
        "cantonniers_etat", "imprimerie_nationale", "fonction_publique_etat"}
    # Les articles 29 et 46 de l'arrêté de 2006 ne nommaient ni le RAFP ni les mines.
    assert de_2025 - de_2006 == {"rafp", "mines", "canssm_personnel"}
    lignes = {ligne.code: ligne for ligne in charger_inventaire(RACINE_DONNEES)}
    for code in ("cantonniers_etat", "imprimerie_nationale"):
        assert lignes[code].extinction is not None and code not in fiches, code


def test_les_caisses_d_entreprise_se_comptent_comme_l_etat_les_a_comptees(listes):
    """Le rapport de 2010 les nomme, la note de la direction de la sécurité sociale
    les compte : le tableau de l'une prouve la recopie de l'autre."""
    lus = {}
    for ligne in listes["institutions_supplementaires_2010"]["lignes"]:
        avec, sans = lus.get(ligne["devenir"], (0, 0))
        confie = ligne["argent"] != "aucun"
        lus[ligne["devenir"]] = (avec + confie, sans + (not confie))
    assert lus == DEVENIR


def test_une_caisse_d_entreprise_fermee_paie_encore_et_la_fiche_le_prouve(fiches):
    """« Des caisses qui délivrent encore des retraites » : la famille entière
    manquait. L'autorité de contrôle en comptait 80 en 2007 ; Esso et le groupe BPCE
    écrivent, dans leurs comptes de 2025, ce que leurs régimes fermés versent
    encore, et ce qu'il leur reste à verser."""
    fiche = fiches["caisses_entreprise_fermees"]
    # ACAM, rapport annuel 2007, p. 46 : « 80 IRS sont recensées comme actives »,
    # « des prestations de l'ordre d'un milliard d'euros à environ 400.000 bénéficiaires ».
    assert "80 caisses" in fiche["effectifsManquent"]
    assert "un milliard d'euros à 400 000 personnes" in fiche["effectifsManquent"]
    # North Atlantic Energies (Esso), rapport financier annuel 2025, note 5.1.3,
    # p. 162 : « Prestations versées (52,1) », en millions d'euros, indemnités de
    # départ comprises ; régimes « fermés aux nouveaux embauchés en 2019 ».
    assert "52 millions d'euros en 2025" in fiche["fait"]
    # Groupe BPCE, document d'enregistrement universel 2025, note 8.2.4, p. 690 :
    # « N+1 to N+5 », la caisse des Caisses d'épargne 1 015, celle des Banques
    # populaires 185, soit 1 200 millions d'euros.
    assert 1_015 + 185 == 1_200
    assert "1,2 milliard d'euros de 2026 à 2030" in \
        fiches["regimes_professionnels_integres"]["fait"]


def test_les_quatre_caisses_de_metier_disent_ce_qu_on_y_cotise(fiches):
    """Elles vivent, et l'employeur doit y cotiser : aucune des listes d'avant ne
    les nommait. Les taux viennent des accords, non de nos fiches."""
    # Convention collective des commissaires de justice, règlement de la CARCO :
    # 4,30 % du salaire brut sous le plafond, 2,27 % au salarié et 2,03 % à l'employeur.
    assert 2.27 + 2.03 == pytest.approx(4.30)
    for part in ("4,30 %", "2,27 %"):
        assert part in fiches["carco"]["argent"], part
    # Accord du 15 septembre 2020, article 5 : 1 % du salaire, moitié-moitié.
    assert "1 %" in fiches["cpcea_retraite_supplementaire"]["argent"]
    # Accord du 31 janvier 1996, article 2 : 1,24 % depuis 1997, moitié-moitié.
    assert "1,24 %" in fiches["ccpma_retraite_supplementaire"]["argent"]
    for code in ("carco", "kerialis", "cpcea_retraite_supplementaire",
                 "ccpma_retraite_supplementaire"):
        assert fiches[code].get("role") is None, code


def test_la_caisse_des_courses_est_payee_par_les_paris(fiches):
    """Décret n° 97-456, article 31, et arrêté du 25 mars 2015 : « 100 % » des
    gains que personne ne réclame vont à cette retraite et à la prévoyance."""
    fiche = fiches["orpesc"]
    assert fiche["role"] == "ferme"
    assert "gains" in fiche["argent"] and "2014" in fiche["droits"]


def test_les_assurances_sont_a_la_fiche_des_regimes_integres(fiches):
    """« IV - Divers : UCREPPSA », dit la liste des impôts : l'union des caisses
    du personnel des sociétés d'assurances. Son régime, fermé au 31 décembre 1995,
    paie encore ; la société qui en garde les provisions compte ses retraités."""
    fiche = fiches["regimes_professionnels_integres"]
    assert "des assurances" in fiche["pour"]
    # www.sacra.fr, « Bénéficiaires au 31 décembre 2025 » : 56 236 retraités,
    # une rente mensuelle moyenne de 190 €.
    assert "56 236 retraités" in fiche["effectifsManquent"]
    assert "190 € par mois" in fiche["effectifsManquent"]


def test_une_complementaire_changee_en_points_d_une_autre_n_a_plus_de_fiche(fiches):
    """Le bâtiment : « Ces points RCE sont convertis automatiquement en points RCI »
    « au 1er janvier 2023 » (Assurance retraite, page du 1er décembre 2022) ; ses droits « ont
    été migrés et convertis en points RCI », et ses retraités étaient 3 355 fin 2022
    (Conseil d'orientation des retraites, fiche du RCI, juillet 2024). La fiche le
    disait vivant « jusqu'à extinction »."""
    lignes = {ligne.code: ligne for ligne in charger_inventaire(RACINE_DONNEES)}
    batiment = lignes["entrepreneurs_batiment"]
    assert (batiment.fermeture, batiment.extinction, batiment.integre_dans) == \
        (1998, 2023, "rci")
    assert "entrepreneurs_batiment" not in fiches
    assert "bâtiment" in fiches["rci"]["droits"] and "2023" in fiches["rci"]["droits"]


def test_l_electricite_et_le_gaz_d_afrique_du_nord_sont_un_regime_ferme(listes, fiches):
    """Le Sénat les compte parmi les régimes (rapport spécial sur le budget de 2027,
    « l'intégration de deux nouveaux régimes »), et la même garantie de l'État a fait
    deux fiches, les chemins de fer et les transports urbains."""
    lignes = {ligne["nom"]: ligne for ligne in listes["budget_2027_programme_195"]["lignes"]}
    electricite, = (ligne for nom, ligne in lignes.items() if nom.startswith("13 "))
    assert electricite["regimes"] == ["electricite_gaz_afrique_nord"]
    fiche = fiches["electricite_gaz_afrique_nord"]
    assert fiche["role"] == "ferme"
    # Rapport annuel de performances 2019, programme 174 : 7 618 380,33 € remboursés à
    # la CNIEG. Projet annuel de performances 2027, programme 195, action 13 : 2 900 000 €.
    assert "7,6 millions d'euros en 2019" in fiche["fait"]
    assert "2,9 millions prévus en 2027" in fiche["fait"]


def test_la_caisse_de_nouvelle_caledonie_a_vide_ses_reserves(fiches):
    """« Les réserves financières du régime ont été épuisées en mai 2026. Le versement
    des pensions est depuis assuré grâce au soutien financier de l'État »
    (gouv.nc/retraite). La fiche écrivait qu'il y puisait encore."""
    argent = fiches["cafat_nouvelle_caledonie"]["argent"]
    assert "mai 2026" in argent and "l'État" in argent
    assert "puise dans ses réserves" not in argent


@pytest.fixture(scope="module")
def notes() -> dict:
    """Le fichier entier de chaque régime, par code : ce que sa fiche ne montre pas."""
    return {fiche["code"]: fiche for _, fiche in fichiers_de_regimes(RACINE_DONNEES)}


def test_l_agirc_arrco_se_choisit_a_mayotte_en_polynesie_et_a_wallis_et_futuna(fiches, notes):
    """Accord du 17 novembre 2017, article 13 (KALIARTI000036731886) : « L'accord peut
    être appliqué : aux salariés […] qui travaillent en Polynésie française, à Wallis et
    Futuna et à Mayotte ». Nous écrivions qu'il n'est pas applicable à Mayotte."""
    for lieu in ("Mayotte", "Polynésie", "Wallis-et-Futuna"):
        assert lieu in fiches["agirc_arrco"]["pour"], lieu
    assert "Agirc-Arrco" in fiches["cssm_mayotte"]["pour"]
    assert "n'y est pas applicable" not in " ".join(notes["cssm_mayotte"]["notes"].split())


def test_les_elus_de_paris_ont_leurs_caisses_d_avant_1992(fiches):
    """Conseil de Paris, projet de délibération 2025 DDCT 150 : deux associations de
    1959 paient les droits acquis avant le 30 mars 1992 ; les subventions de la ville
    « ont été fixées », pour 2025, à 1 270 000 € et 1 400 000 €."""
    fiche = fiches["elus_locaux_avant_1992"]
    assert "Paris" in fiche["pour"] and "deux associations" in fiche["calcul"]
    assert "2,67 millions" in fiche["argent"]


def test_les_ministres_polynesiens_cotisent_a_la_caisse_des_salaries(fiches, notes):
    """Arrêté n° 558 CM du 25 avril 2024, articles 1er, 12 et 13 : la caisse des salariés
    « constitue leur régime de base » depuis le 1er juin 2024, leur épargne reste « à titre
    de régime complémentaire obligatoire ». Chambre territoriale des comptes, rapport
    PFR2022005, p. 102 : la collectivité paie « les deux tiers » de cette épargne."""
    fiche = fiches["elus_pacifique"]
    assert "juin 2024" in fiche["droits"] and "deux tiers" in fiche["argent"]
    textes = " ".join(t["reference"] for t in notes["elus_pacifique"]["inventaire"]["textes"])
    assert "n° 558 CM du 25 avril 2024" in textes


def test_les_elus_de_wallis_et_futuna_sont_a_la_caisse_des_salaries(fiches):
    """Délibération n° 73/AT/2017 du 28 novembre 2017, « assujettissement des élus au
    régime local de retraite et de prestations sociales »."""
    assert "élus" in fiches["wallis_et_futuna"]["pour"]


def test_l_expert_comptable_et_l_avocat_salaries_sont_a_la_caisse_de_leur_metier(fiches, notes):
    """Décret n° 53-506, article 2 (LEGIARTI000054168240) : « Les experts-comptables
    salariés inscrits à l'ordre des experts-comptables sont tenus de cotiser en classe C. »
    Code de la sécurité sociale, D. 652-2 (LEGIARTI000038774438) : l'avocat salarié paie
    « 40 p. 100 du montant de la cotisation » à la caisse des barreaux, qui affilie « tous
    les avocats » (L. 651-1). La fiche de la CAVOM se disait la seule dont les salariés
    cotisent."""
    for regime in ("cavec_complementaire", "cnbf", "cnbf_complementaire"):
        assert "salariés" in fiches[regime]["pour"], regime
    assert "salariés" in fiches["cavec_complementaire"]["simulateur"]
    assert "la seule dont les affiliés salariés" not in " ".join(
        notes["cavom_complementaire"]["notes"].split())


def test_l_avocat_aux_conseils_est_a_la_caisse_des_avocats(fiches):
    """Code de la sécurité sociale, L. 651-1 (LEGIARTI000037062765, et L. 723-1 dès le
    code de 1985) : « Sont affiliés de plein droit à la caisse nationale des barreaux
    français, les avocats au Conseil d'Etat et à la Cour de cassation et tous les avocats ».
    R. 641-1, 2° (LEGIARTI000047265836), qui dit qui est à la CAVOM, ne les nomme pas : le
    menu les y envoyait pourtant."""
    statuts = Affiliations(RACINE_DONNEES)
    assert "Conseil" not in statuts.libelle("officier_ministeriel")
    assert "Conseil d'État" in statuts.libelle("avocat")
    assert "Conseil" not in fiches["cavom_complementaire"]["pour"]
    assert "Conseil d'État" in fiches["cnbf"]["pour"]


def test_le_clerc_d_alsace_moselle_a_sa_base_au_regime_general(fiches, notes):
    """Décret n° 90-1215, article 124 (LEGIARTI000019375494) : dans le Haut-Rhin, le
    Bas-Rhin et la Moselle, la caisse des notaires vient « en complément du régime général
    de sécurité sociale ». Son complément est « la différence » depuis 2008 (article 130),
    et avait avant cela sa formule, 0,667 % par année sous le plafond. La fiche rangeait
    ces clercs avec les autres sans le dire."""
    assert "Alsace-Moselle" in fiches["crpcen"]["pour"]
    assert "Alsace-Moselle" in fiches["crpcen"]["simulateur"]
    inventaire = notes["crpcen"]["inventaire"]
    assert {"LEGIARTI000019375494", "LEGIARTI000019375503", "JORFTEXT000000502181"} <= {
        texte["id"] for texte in inventaire["textes"]}
    assert "0,667 %" in " ".join(inventaire["manque"].split())


def test_l_ircantec_compte_les_fonctionnaires_a_temps_tres_partiel(fiches):
    """Annexe « Pensions » du projet de budget de 2027, tableau 4, p. 26 : les titulaires
    territoriaux et hospitaliers « à temps non complet » de moins de vingt-huit heures par
    semaine sont au régime général et à l'Ircantec, non à la CNRACL."""
    assert "vingt-huit heures" in fiches["ircantec"]["pour"]


def test_l_independant_caledonien_ne_cotise_que_s_il_le_demande(fiches):
    """cafat.nc, « Travailleurs indépendants, retraite » : « vous ne cotisez pas à la
    retraite de manière obligatoire », une assurance volontaire est ouverte à qui a été
    affilié « pendant 5 années au moins »."""
    pour = fiches["cafat_nouvelle_caledonie"]["pour"]
    assert "indépendants" in pour and "cinq ans" in pour


def test_les_transports_lyonnais_et_la_mure_ont_chacun_leur_regime(fiches):
    """Loi n° 2003-1312 du 30 décembre 2003, article 80, I, 23° (LEGIARTI000027669382) :
    l'État garantit les « régimes spécifiques de retraites versées aux personnels de
    chemins de fer secondaires d'intérêt général ou de voies ferrées d'intérêt local : le
    chemin de fer de La Mure et la ligne Lyon-Croix-Rousse ». Le budget de 2023 (programme
    198, p. 36) n'en compte les pensionnés qu'ensemble : 53 en 2022, 48 prévus en 2023."""
    for regime in ("transports_lyonnais", "chemin_fer_la_mure"):
        bulle = fiches[regime]
        assert bulle["role"] == "ferme", regime
        assert "LEGIARTI000027669382" in {ident for _, ident in bulle["textes"]}, regime
        assert "53" in bulle["effectifsManquent"] and "48" in bulle["effectifsManquent"], regime
        assert "Cnav" in bulle["argent"], regime
    assert "0,825 %" in fiches["transports_lyonnais"]["argent"]


def test_la_cavimac_remplace_la_camavic_au_1er_janvier_2000(notes):
    """Loi n° 99-641 du 27 juillet 1999, article 71, II (LEGIARTI000006758180) : ses
    dispositions « prennent effet le 1er janvier qui suit la promulgation de la présente
    loi », et « à partir de cette date, il est mis fin aux activités […] de la caisse
    mutuelle d'assurance vieillesse des cultes ». La fiche disait 1998."""
    assert "1er janvier 2000, par la CAVIMAC" in " ".join(notes["cavimac"]["notes"].split())
    gestionnaires = charger_yaml(FICHIER.with_name("_gestionnaires.yaml"))["gestionnaires"]
    assert "1999" in gestionnaires["cavimac"]["note"]


def test_la_cnav_equilibre_le_regime_franco_ethiopien(fiches):
    """États financiers 2025 de la Cnav, p. 51 : la « caisse de retraite du chemin de fer
    franco-éthiopien » est des « autres régimes déjà fermés » qu'elle équilibre depuis le
    1er janvier 2025. La fiche disait que l'État payait sur son budget."""
    assert "Cnav" in fiches["chemin_fer_franco_ethiopien"]["argent"]


def test_la_banque_de_france_paie_les_anciens_de_la_banque_de_l_algerie(fiches):
    """Loi n° 73-1128 du 21 décembre 1973, article 10 (LEGIARTI000006272872, en vigueur) :
    « Les anciens agents titulaires de l'ancienne Banque de l'Algérie, intégrés ou non à la
    Banque de France, […] seront […] pris en charge par le régime spécial de sécurité sociale
    de la Banque de France ». Qui y servait en 1962, à vingt ans, en a quatre-vingt-quatre en
    2026. La fiche ne nommait que les agents de la Banque de France."""
    fiche = fiches["banque_de_france"]
    assert "Banque de l'Algérie" in fiche["pour"]
    assert "LEGIARTI000006272872" in {ident for _, ident in fiche["textes"]}


def test_l_opera_paie_les_anciens_de_l_opera_comique(fiches):
    """Décret n° 68-382 du 5 avril 1968, article 1er (LEGIARTI000006765520, en vigueur) :
    « La caisse de retraites du personnel de l'Opéra-Comique est supprimée. Ses droits et
    obligations sont assumés par la caisse de retraites des personnels de l'Opéra national
    de Paris. » Et article 59 (LEGIARTI000006765664) : ceux « en fonctions à la salle Favart
    le 26 mars 1990 continuent de relever du régime ». Qui y entrait à vingt ans cette
    année-là en a cinquante-six en 2026. La fiche ne nommait que l'Opéra."""
    fiche = fiches["opera_de_paris"]
    assert "Opéra-Comique" in fiche["pour"]
    assert "mars 1990" in fiche["pour"]
    assert {"LEGIARTI000006765520", "LEGIARTI000006765664"} <= {i for _, i in fiche["textes"]}


def test_l_allocation_du_combattant_porte_son_nom_de_2023():
    """Code des pensions militaires d'invalidité, L. 321-2 (LEGIARTI000047770383), en
    vigueur le 1er juillet 2023 : « L'allocation de reconnaissance du combattant »."""
    inventaire = charger_yaml(RACINE_DONNEES / "reference" / "legislation"
                              / "avantages_non_contributifs.yaml")
    libelles = {a["code"]: a["libelle"] for a in inventaire["avantages"]}
    assert "llocation de reconnaissance du combattant" in libelles["retraite_du_combattant"]


def test_chaque_regime_special_supprime_a_sa_date_et_son_decret(listes):
    """La Cnav, « Régimes spéciaux supprimés » : vingt-deux lignes. Quatre sont les ports, que
    notre fiche ferme les mêmes années ; la Banque de France paie les anciens de la Banque
    d'Algérie ; les autres n'ont pas de fiche, et chaque ligne dit qui a repris leurs agents.
    Les extraits d'un moteur de recherche n'en montraient que vingt."""
    lignes = {ligne["nom"]: ligne for ligne in listes["cnav_regimes_supprimes"]["lignes"]}
    for nom, ligne in lignes.items():
        assert re.fullmatch(r"(1er|\d+) [a-zûé]+ 19[456]\d", ligne["supprime"]), nom
        assert re.search(r"19[4-9]\d$", ligne["decret"]), nom
        assert "regimes" in ligne or "repris" in ligne["hors"], nom
    # Les deux que les extraits cachaient.
    assert lignes["Maîtres auxiliaires de l'État"]["decret"] == "n° 54-983 du 13 septembre 1954"
    assert lignes["Office scientifique et technique des pêches maritimes"]["decret"] == \
        "n° 53-31 du 27 janvier 1953"
    ports = {nom: int(ligne["supprime"][-4:]) for nom, ligne in lignes.items()
             if ligne.get("regimes") == ["ports_autonomes_titulaires"]}
    assert ports == {"Port autonome de Bordeaux": 1952, "Chambre de commerce de Marseille": 1959,
                     "Compagnie des docks et entrepôts de Marseille": 1959,
                     "Chambre de commerce et port autonome du Havre": 1962}
    fermeture, = (ligne.fermeture for ligne in charger_inventaire(RACINE_DONNEES)
                  if ligne.code == "ports_autonomes_titulaires")
    assert fermeture == max(ports.values())


def test_l_assemblee_nationale_paie_encore_trois_regimes_fermes(listes, fiches):
    """États financiers 2025, note 15, p. 42 : « les pensions des anciens conseillers et
    retraités de l'Union française (ACUF, RUF) et des anciens délégués de l'Assemblée
    algérienne (ADAA) ». Rapport des Questeurs sur les comptes de 2025, p. 48 et 86 :
    « 247 506 € » pour 17 anciens conseillers, « 190 397 € » pour 13 anciens agents, dont
    onze ayants droit, « 53 792 € » pour les ayants droit de 2 anciens délégués. Le dépôt ne
    connaissait que les conseillers."""
    autres, = (ligne for ligne in listes["assemblee_2025_engagements"]["lignes"]
               if ligne["nom"].startswith("Autres pensions"))
    verse = {"assemblee_union_francaise": "247 506 €", "personnel_union_francaise": "190 397 €",
             "assemblee_algerienne": "53 792 €"}
    assert set(autres["regimes"]) == set(verse)
    gestionnaires = {ligne.code: ligne.gestionnaires for ligne in charger_inventaire(RACINE_DONNEES)}
    for regime, euros in verse.items():
        assert fiches[regime]["role"] == "ferme", regime
        assert gestionnaires[regime] == ("assemblee_nationale",), regime
        assert euros in fiches[regime]["argent"], regime
    # La liste de la Cnav nomme le personnel ; aucune ne nommait les délégués.
    ligne, = (ligne for ligne in listes["cnav_regimes_de_base"]["lignes"]
              if "Union française" in ligne["nom"])
    assert "personnel_union_francaise" in ligne["regimes"]


def test_chaque_regime_que_la_cnav_laisse_declarer_a_sa_fiche(listes, fiches):
    """La table « Régime verseur » de la déclaration des pensions, 9 juin 2026 : le code
    que l'organisme payeur inscrit pour dire à la Cnav sous quel régime il verse. Un code
    sans fiche serait un régime payé aujourd'hui, et que nous n'aurions pas."""
    lignes = listes["cnav_regimes_verseurs"]["lignes"]
    codes = [int(ligne["nom"].split()[0]) for ligne in lignes]
    assert len(set(codes)) == 48
    assert not [ligne["nom"] for ligne in lignes if "hors" in ligne]
    # Trois codes nomment un régime que d'autres ont repris, et qui n'a plus de fiche.
    repris = {ligne["nom"].split()[1] for ligne in lignes
              if not set(ligne["regimes"]) & set(fiches)}
    assert repris == {"CANCAVA", "ORGANIC", "IMPRIMERIE"}
    # Ce que la table ne dit pas : les trois régimes fermés que l'Assemblée nationale
    # paie sur son budget. Elle non plus n'est pas complète.
    nommes = {regime for ligne in lignes for regime in ligne["regimes"]}
    assert not nommes & {"personnel_union_francaise", "assemblee_union_francaise",
                         "assemblee_algerienne"}


def test_la_sacem_verse_a_ses_membres_une_allocation_par_points(fiches, notes):
    """Aucune liste ne la nomme : on l'a trouvée en cherchant qui paie.

    Statuts de la Sacem de 2026, articles 4 et 33 : une retenue sur les droits, d'un
    pourcentage « ne pouvant être supérieur à 10 », et une « comptabilité distincte ».
    Règlement du régime, à l'avis de convocation du 9 mai 2022 : chaque membre y « est
    inscrit d'office », dès que ses droits passent un minimum, et y gagne des points ;
    l'allocation se prend à 63 ans, dès 55 ans avec une minoration, et la réversion en
    est de 60 %. La loi ne l'impose à personne, et ses dirigeants la disaient, à
    l'Assemblée nationale, le 24 novembre 2010, « non pas un régime de retraite, mais un
    régime d'entraide » : la fiche la montre, le compte des régimes ne la prend pas
    (docs/definitions.md)."""
    fiche = fiches["sacem_entraide"]
    assert (fiche["role"], fiche["mode"]) == ("prestation", "points")
    assert "10 %" in fiche["argent"] and "32 millions" in fiche["argent"]
    assert "306 millions" in fiche["reserves"]
    assert all(age in fiche["calcul"] for age in ("63 ans", "55 ans", "60 %"))
    assert "Source cherchée" in fiche["effectifsManquent"]
    # Deux autres sociétés d'auteurs aident leurs membres âgés, sans points ni compte
    # individuel : la Scam, 3 668 personnes en 2025, et la SACD.
    assert "Scam" in fiche["fait"] and "SACD" in fiche["fait"] and "3 668" in fiche["fait"]
    assert "régime d'entraide" in " ".join(notes["sacem_entraide"]["notes"].split())


def test_la_caisse_de_l_union_francaise_est_supprimee_depuis_1962(fiches, notes):
    """Loi n° 62-698 du 27 juin 1962 (texte adopté par le Sénat le 19 juin 1962, n° 95).
    Article 2 : « Le service de ces pensions continue d'être assuré par la Caisse des
    retraites des membres de l'Assemblée Nationale ». Article 3 : « La Caisse des retraites
    des membres de l'Assemblée de l'Union française est supprimée. » La fiche écrivait que la
    loi « organise leur caisse », et que cette caisse payait toujours."""
    fiche = fiches["assemblee_union_francaise"]
    loi, = (reference for reference, ident in fiche["textes"] if ident == "JORFTEXT000000313963")
    assert "supprimée" in loi and "Assemblée nationale" in loi
    assert "caisse ne sert plus" not in fiche["fait"]
    assert "organise leur caisse" not in " ".join(notes["assemblee_union_francaise"]["notes"].split())
    assert "caisse_union_francaise" not in charger_gestionnaires(RACINE_DONNEES)


def test_l_ordonnance_de_1958_maintient_les_caisses_des_deux_assemblees(fiches):
    """Ordonnance n° 58-1210 du 13 décembre 1958, article 5 (LEGIARTI000006275772), en
    vigueur : « Les caisses établies par les résolutions de la Chambre des députés en date du
    23 décembre 1904 et du Sénat en date du 28 janvier 1905 sont maintenues ». Seule une loi
    organique peut donc les supprimer : aucune des deux fiches ne la citait."""
    for regime in ("assemblees_parlementaires", "senateurs"):
        assert "LEGIARTI000006275772" in {ident for _, ident in fiches[regime]["textes"]}, regime


def test_le_personnel_de_l_assemblee_cotise_10_85_pour_cent(fiches, notes):
    """Projet annuel de performances 2027 des pouvoirs publics, p. 25 : un « taux de
    prélèvement sur les traitements inchangé depuis 2020 (10,85 %) ». Rapport des Questeurs
    sur les comptes de 2020, p. 79 : l'Assemblée verse une part « réglementairement fixée au
    double des cotisations prélevées sur les traitements », et le taux « est passé de 9,34 %
    à compter du 1er juin 2015 jusqu'à 10,85 % ». La fiche disait la retenue inconnue."""
    assert "10,85 %" in fiches["personnel_assemblee_nationale"]["argent"]
    manque = " ".join(notes["personnel_assemblee_nationale"]["inventaire"]["manque"].split())
    assert "ni la retenue" not in manque


def test_les_comptes_des_ports_disent_ce_que_leurs_caisses_paient_encore(fiches):
    """Port du Havre, comptes consolidés de 2025 (11 juin 2026), § 3.4.2.3, p. 27 : la
    « Caisse de retraite » couvre 19 personnes, pour 230 562 € ; 27 personnes un an plus tôt.
    Port de Marseille, comptes consolidés de 2025, p. 24 et 32 : « Le GPMM verse tous les
    mois un complément de retraite aux allocataires qui n'atteignent pas ce montant minimum
    garanti », et une « Provision caisse de retraite locale » de 623 000 €. La fiche écrivait
    que ces comptes ne disent rien au public."""
    fiche = fiches["ports_autonomes_titulaires"]
    assert "19 personnes" in fiche["fait"] and "2025" in fiche["fait"]
    assert "623 000 euros" in fiche["effectifsManquent"]
    assert "ne disent pas au public" not in fiche["effectifsManquent"]


def test_chaque_regime_est_nomme_par_une_liste_ou_dit_d_ou_il_vient(listes, fiches):
    """Un régime que rien d'officiel ne nomme serait une séparation de trop, ou
    une invention : ceux que ces listes ne portent pas disent leur texte."""
    nommes = {regime for liste in listes.values() for ligne in liste["lignes"]
              for regime in ligne.get("regimes") or ()}
    ailleurs = charger_yaml(FICHIER)["nommes_ailleurs"]
    regimes = {code for code, bulle in fiches.items() if bulle.get("role") in (None, "ferme")}
    assert regimes - nommes == set(ailleurs), (
        "sans liste ni texte : " + ", ".join(sorted(regimes - nommes - set(ailleurs)))
        + " ; à retirer : " + ", ".join(sorted(set(ailleurs) & nommes)))
    for code, texte in ailleurs.items():
        assert len(texte.split()) >= 4, code
