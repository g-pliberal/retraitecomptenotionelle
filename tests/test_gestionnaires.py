"""Le gestionnaire de chaque régime : la caisse, le service ou le fonds qui le gère.

Le 7 novembre 2026, le propriétaire le demande (action 188) : l'inventaire
nommait chaque régime, mais aucun fichier ne disait quel organisme le gère, et
le dépôt ne savait ni compter les caisses, ni dire laquelle gère quoi. Chaque
ligne d'inventaire porte désormais son `gestionnaire` — un code, ou plusieurs —
du référentiel `data/reference/regimes/_gestionnaires.yaml` : l'organisme qui
gère le régime aujourd'hui, ou le dernier qui l'a géré en propre, quand le
régime s'est éteint ou fondu dans un autre (`integre_dans` dit alors qui en
sert les droits). L'organisme qui en confie la gestion à un autre le dit par
son `operateur` : la Caisse des dépôts gère ainsi la CNRACL ou l'Ircantec.
"""

from __future__ import annotations

from retraite_notionnelle.config import RACINE_DONNEES
from retraite_notionnelle.donnees.caisses_du_site import regimes_des_fiches
from retraite_notionnelle.donnees.regimes import charger_gestionnaires, charger_inventaire

#: Les régimes dont aucune source du dépôt ne nomme l'organisme qui les gère,
#: déclarés un à un : aucun autre ne s'en dispense en silence. Les trois de
#: l'étape 1 (l'AVTS, le régime additionnel des enseignants du privé, la SEITA)
#: ont trouvé le leur dans les textes à l'étape 2 (action 188).
A_IDENTIFIER: dict[str, str] = {}

#: Ce que les sources du dépôt disent de qui gère quoi : chaque régime, et
#: l'organisme qui le gère ou pour qui il est géré, sous la phrase qui le dit.
LUS_AUX_SOURCES = {
    # `data/sources.yaml`, jeu `cdc_ircantec_baremes` : deux CSV « publiés par
    # le gestionnaire du régime », la Caisse des dépôts.
    "ircantec": "caisse_des_depots",
    # Jeu `cdc_mines_baremes` : « Trois tableaux en PDF du gestionnaire du
    # régime », sur le site de la Caisse des dépôts.
    "mines": "caisse_des_depots",
    # La « carte des régimes, fonds et mandats gérés par la direction des
    # politiques sociales » de la Caisse des dépôts (février 2026), que ces
    # trois fiches citent.
    "atc_icna": "caisse_des_depots",
    "sudac": "caisse_des_depots",
    "elus_locaux_avant_1992": "caisse_des_depots",
    # Les fiches elles-mêmes.
    "gerants_debits_tabac": "caisse_des_depots",  # « géré par la Caisse des dépôts »
    "canssm_personnel": "caisse_des_depots",  # « la Caisse des dépôts, qui gère le régime »
    "crcgmf": "caisse_des_depots",  # « gérée par la Caisse des dépôts »
    "cnrv": "caisse_des_depots",  # « gérée par la Caisse des dépôts »
    "fspoeie": "caisse_des_depots",  # « un fonds distinct géré par la Caisse des dépôts »
    "cantonniers_etat": "caisse_des_depots",  # « fonds spéciaux que la Caisse des dépôts gère »
    # Décret n° 2007-262, article 1er, depuis le décret n° 2016-1207 : « Ce régime
    # est géré, pour le compte de la Banque de France, par la Caisse des dépôts et
    # consignations » (LEGIARTI000047909408).
    "banque_de_france": "caisse_des_depots",
    "msa_salaries": "msa",  # « une gestion distincte confiée à la Mutualité sociale agricole »
    "cavimac": "cavimac",  # « géré par la CAMAVIC puis, depuis le 1er janvier 2000, par la CAVIMAC »
    "cafat_nouvelle_caledonie": "cafat",  # « régime d'assurance vieillesse de base géré par la CAFAT »
    "ircec_raap": "ircec",  # « (RAAP), géré par l'IRCEC »
    "cnavpl": "cnavpl",  # « La caisse gère pour le compte de la CNAVPL le régime de base »
    "regies_ferroviaires_outre_mer": "etat",  # « gérées par l'État depuis 1993 »
    # Projet annuel de performances 2023, programme 198, p. 35 : la caisse de la
    # SNCF sert les pensions des chemins de fer d'Afrique du Nord, celle de la
    # RATP celles des transports urbains de Tunisie et du Maroc.
    "chemins_fer_afrique_nord": "cprp_sncf",
    "transports_urbains_afrique_nord": "crp_ratp",
    # Le même, p. 36 : « La Caisse nationale d'assurance-vieillesse verse les
    # pensions », par son « département des régimes intégrés ou adossés ».
    "transports_lyonnais": "cnav",
    "chemin_fer_la_mure": "cnav",
    # Projet annuel de performances 2027, programme 195, p. 75 : la caisse des
    # industries électriques et gazières sert celles de l'électricité et du gaz.
    "electricite_gaz_afrique_nord": "cnieg",
    # Arrêté du 17 novembre 2006, article 29 : les fonds que gère la direction
    # des retraites de la Caisse des dépôts, dont celui de la préfecture.
    "prefecture_haut_rhin": "caisse_des_depots",
    "polynesie_milieu_rural": "cps_polynesie",  # « Sa gestion administrative et financière est confiée à la CPS »
    # Projet annuel de performances 2026, programme 195, p. 61 : « Ces prestations
    # sont servies par l'association pour la prévoyance collective (APC) », que
    # l'arrêté du 26 juin 1980 charge de les liquider et de les payer.
    "ortf": "apc",
    "cultes_alsace_moselle": "etat",  # « leur pension, servie par l'État »
    # L'État paie les avantages du RETREP ; l'arrêté du 24 mars 1987, que la
    # fiche cite, désigne l'APC « pour liquider et payer » (JORFTEXT000000495426).
    "retrep": "apc",
    # Arrêté du 9 mai 1995, article 1er : « L'Association pour la prévoyance
    # collective (A.P.C.) est chargée de la liquidation et du paiement des
    # pensions du régime de retraite du personnel » de la SEITA, en vigueur
    # (LEGIARTI000006789808).
    "seita": "apc",
    # Arrêté du 9 octobre 2013, article 1er : « L'Association pour la
    # prévoyance collective est désignée comme organisme chargé d'assurer la
    # gestion administrative et financière du régime additionnel de retraite »
    # (JORFARTI000028054250), qu'aucun arrêté n'a remplacé depuis que
    # R. 914-99 du code de l'éducation reprend la désignation par arrêté (2025).
    "enseignants_prive_additionnel": "apc",
    # Loi du 14 mars 1941, article 8 : « Le secrétaire d'Etat au travail est
    # chargé d'assurer l'application du présent titre et notamment la
    # liquidation des allocations » — lue sur une reproduction, le Journal
    # officiel de 1941 n'étant dans l'index que par son résumé.
    "avts": "etat",
    # Chaque assemblée a deux caisses, chacune à son règlement et à ses comptes
    # (rapports sur les comptes de 2025 : Assemblée, p. 16 à 18 ; Sénat, p. 99).
    "assemblees_parlementaires": "caisse_deputes",
    "senateurs": "caisse_senateurs",
    "personnel_assemblee_nationale": "caisse_personnel_assemblee_nationale",
    "personnel_senat": "caisse_personnel_senat",
    # L'Assemblée nationale paie sur son budget trois régimes fermés, « que la loi
    # a mis à la charge de l'Assemblée nationale » (rapport des Questeurs sur les
    # comptes de 2024) : la loi n° 62-698 a supprimé la caisse des conseillers de
    # l'Union française.
    "assemblee_union_francaise": "assemblee_nationale",
    "personnel_union_francaise": "assemblee_nationale",
    "assemblee_algerienne": "assemblee_nationale",
    "fonctionnaires_pacifique": "clr_nouvelle_caledonie",  # « la fiche est celle de la Caisse locale de retraites »
    "wallis_et_futuna": "cps_wallis_et_futuna",  # « affiliés à la Caisse des prestations sociales »
    "cci_roubaix": "caisse_cci_roubaix",  # « servi par la caisse de retraites des employés de la chambre »
    "compagnie_generale_eaux": "caisse_compagnie_generale_eaux",  # « servi par la caisse de retraites de la compagnie »
}


def _organismes_de(ligne, organismes) -> set[str]:
    """Les organismes qui gèrent la ligne, et ceux qui les gèrent pour eux."""
    return set(ligne.gestionnaires) | {
        organismes[code].operateur for code in ligne.gestionnaires
        if code in organismes and organismes[code].operateur}


def test_chaque_regime_nomme_l_organisme_qui_le_gere():
    organismes = charger_gestionnaires(RACINE_DONNEES)
    inventaire = charger_inventaire(RACINE_DONNEES)
    assert {ligne.code for ligne in inventaire if not ligne.gestionnaires} == set(A_IDENTIFIER)
    inconnus = sorted((ligne.code, code) for ligne in inventaire
                      for code in ligne.gestionnaires if code not in organismes)
    assert inconnus == []


def test_chaque_organisme_du_referentiel_gere_un_regime():
    """Un organisme gère un régime au moins, ou en gère un pour un autre ; celui
    à qui il confie sa gestion est au référentiel, et ne la confie à personne."""
    organismes = charger_gestionnaires(RACINE_DONNEES)
    inventaire = charger_inventaire(RACINE_DONNEES)
    employes = {code for ligne in inventaire for code in ligne.gestionnaires}
    operateurs = {o.operateur for o in organismes.values() if o.operateur}
    assert sorted(set(organismes) - employes - operateurs) == []
    for code, organisme in organismes.items():
        assert organisme.nom.strip(), code
        if organisme.operateur:
            assert organisme.operateur in organismes, code
            assert organisme.operateur != code
            assert organismes[organisme.operateur].operateur is None, code


def test_les_gestionnaires_sont_ceux_que_les_sources_nomment():
    organismes = charger_gestionnaires(RACINE_DONNEES)
    par_code = {ligne.code: ligne for ligne in charger_inventaire(RACINE_DONNEES)}
    ecarts = {code: sorted(_organismes_de(par_code[code], organismes))
              for code, attendu in LUS_AUX_SOURCES.items()
              if attendu not in _organismes_de(par_code[code], organismes)}
    assert ecarts == {}


def test_le_document_des_regimes_compte_les_gestionnaires_et_les_nomme():
    """`docs/regimes.md` dit combien d'organismes gèrent les régimes encore en
    vie — ceux qui ont une fiche sur le site — et les nomme chacun."""
    from pathlib import Path

    organismes = charger_gestionnaires(RACINE_DONNEES)
    vivantes = [ligne for ligne in charger_inventaire(RACINE_DONNEES)
                if ligne.code in regimes_des_fiches(RACINE_DONNEES)]
    actifs = {code for ligne in vivantes for code in ligne.gestionnaires}
    texte = (Path(__file__).resolve().parents[1] / "docs" / "regimes.md").read_text(encoding="utf-8")
    assert "<!-- gestionnaires:debut -->" in texte
    bloc = texte.split("<!-- gestionnaires:debut -->", 1)[1].split("<!-- gestionnaires:fin -->", 1)[0]
    assert f"**{len(actifs)} gestionnaires**" in bloc
    assert f"les {len(vivantes)} lignes" in bloc
    assert [organismes[code].nom for code in sorted(actifs)
            if organismes[code].nom not in bloc] == []
    if not A_IDENTIFIER:
        assert "Chaque régime de l'inventaire nomme le sien." in bloc


def test_un_regime_integre_garde_le_gestionnaire_qu_il_avait():
    """CANCAVA et ORGANIC ont géré les régimes des artisans et des commerçants
    jusqu'au RSI de 2006 ; leurs droits sont servis aujourd'hui par la Cnav,
    ce que la chaîne des intégrations dit, et non leur gestionnaire."""
    par_code = {ligne.code: ligne for ligne in charger_inventaire(RACINE_DONNEES)}
    assert par_code["cancava"].gestionnaires == ("cancava",)
    assert par_code["organic"].gestionnaires == ("organic",)
    assert par_code["rsi"].gestionnaires == ("rsi",)
    assert par_code["regime_general"].gestionnaires == ("cnav",)


def test_chaque_organisme_a_ses_dates_ou_dit_pourquoi_il_prend_celles_de_ses_regimes():
    """Le 7 décembre 2026, le propriétaire veut la page des caisses entière
    (action 193) : chaque organisme porte sa création ou sa fin, avec le
    texte qui la dit, ou la raison pour laquelle il garde les dates de ses
    régimes — un ensemble de caisses, une caisse d'employeur, un texte
    fondateur que le dépôt n'a pas. Aucun ne s'en dispense en silence."""
    for code, organisme in charger_gestionnaires(RACINE_DONNEES).items():
        date = organisme.creation or organisme.fin
        raison = organisme.dates_de_ses_regimes
        assert bool(date) != bool(raison), code
        if date:
            assert len(date["texte"]) > 20, code
        else:
            assert len(raison) > 20, code


def test_les_erreurs_de_classement_du_7_decembre_sont_corrigees():
    """Le constat du 7 décembre 2026 (action 196, étape C) : la caisse des
    mines est la CANSSM, que la Caisse des dépôts gère par mandat ; l'Urssaf
    et la CFE encaissent, aucune ne sert de pension ; la CPRP SNCF s'appelle
    CPRPF depuis le décret n° 2024-10 du 5 janvier 2024 ; la caisse locale des
    fonctionnaires ne couvre que la Nouvelle-Calédonie ; l'ASV de la CARMF
    est celle des seuls médecins, les autres professions ayant la leur."""
    organismes = charger_gestionnaires(RACINE_DONNEES)
    par_code = {ligne.code: ligne for ligne in charger_inventaire(RACINE_DONNEES)}
    assert organismes["canssm"].operateur == "caisse_des_depots"
    assert par_code["mines"].gestionnaires == ("canssm",)
    assert "urssaf" not in organismes and "cfe" not in organismes
    assert par_code["micro_entrepreneurs"].gestionnaires == ("cnav", "cnavpl")
    assert par_code["caisse_francais_etranger"].gestionnaires == ("cnav",)
    assert "personnel ferroviaire (CPRPF)" in organismes["cprp_sncf"].nom
    assert "2024-10" in organismes["cprp_sncf"].note
    pacifique = par_code["fonctionnaires_pacifique"]
    assert "Nouvelle-Calédonie" in pacifique.nom and "Polynésie" not in pacifique.nom
    assert "Nouvelle-Calédonie" in pacifique.population
    assert par_code["asv_conventionnes"].population.startswith("Les médecins libéraux conventionnés")
    assert "médecins" in par_code["asv_conventionnes"].nom


#: Les organismes qui ne sont pas des caisses (constat du 7 décembre 2026) :
#: la page les distingue par leur nature, et non plus par leur seul nom.
NATURES_ATTENDUES = {
    "etat": "etat", "assemblee_nationale": "etat",
    "caisse_des_depots": "operateur",
    "agirc_arrco": "federation", "agirc": "federation", "arrco": "federation",
    "unirs": "federation",
    "cci_paris": "employeur", "port_strasbourg": "employeur", "credit_foncier": "employeur",
}


def test_chaque_organisme_dit_s_il_est_une_caisse_ou_quoi_d_autre():
    organismes = charger_gestionnaires(RACINE_DONNEES)
    for code, nature in NATURES_ATTENDUES.items():
        assert organismes[code].nature == nature, code
    for code, organisme in organismes.items():
        assert organisme.nature in {"caisse", "ensemble", "etat", "operateur",
                                    "federation", "employeur"}, code
        assert (organisme.nature == "ensemble") == organisme.collectif, code
