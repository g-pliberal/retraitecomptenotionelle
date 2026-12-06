# Action 194 : l'inventaire de la traçabilité, chaque règle et son texte

Le propriétaire a choisi, le 6 décembre 2026, la traçabilité totale : chaque
paramètre et chaque règle du modèle renvoie au texte qui le fonde. Cette note
dresse l'inventaire de départ, sur `main` au commit `7db9989`, sans rien
corriger. Le sourçage suit, régime par régime, une étape par session.

## Ce qui se compte

Une **version** de fiche (`data/reference/regles/`) est l'unité de règle : ses
paramètres (`contenu.parametres`) valent ce que ses textes disent. Chaque
version se range au plus bas de ses textes :

- **citée** : chaque texte porte sa citation exacte (`citation`), la preuve
  que l'architecture demande (§ 3.2) ;
- **tracée** : chaque texte porte au moins sa date de lecture (`lu_le`), comme
  le veut `lecture_tracee` (`src/retraite_notionnelle/noyau/justesse.py`) ;
- **nommée seulement** : un texte au moins n'a qu'un identifiant ou une
  référence, sans date ni citation ;
- **sans texte** : la version ne cite rien (le plus souvent `supposee`).

S'y ajoutent trois cliquets que la suite tient déjà
(`tests/test_cliquets_du_droit_date.py`) : les renvois des blocs de régime
sans texte cité, les versions que le moteur lit sans trace de lecture, et les
constantes du moteur qui sont du droit sans fiche.

## Les chiffres

Sur 372 fiches, 61 n'ont pas encore de versions (relations, fiches
`pas_encore_modelisee`). Les 1 546 versions des 311 autres :

| Niveau | Versions | Part |
|---|--:|--:|
| citée | 701 | 45 % |
| tracée | 222 | 14 % |
| nommée seulement | 514 | 33 % |
| sans texte | 109 | 7 % |

Les 109 versions sans texte sont toutes `supposee` ou sans statut ; 70
versions citées le sont aussi, leur texte lu mais leur droit présumé.

Les cliquets, au même commit : 246 renvois sans texte cité (64 régimes) ;
154 versions lues par le moteur sans trace de lecture, sur ses 112 fiches
datées ; 166 constantes du moteur classées « droit », dont 103 sans fiche
désignée (`tests/cliquets_du_droit_date/constantes.yaml`). Ces 103 sont des
paramètres du modèle qui n'ont pas même une fiche où porter leur texte : leur
migration est celle de l'action 191.

## Par régime

Une version compte pour chaque régime que sa fiche vise : les lignes se
recoupent, et ne s'additionnent pas. Rangé par ce qui reste à sourcer.

| Régime | Versions | citées | tracées | nommées seulement | sans texte | renvois sans texte | lues sans trace (moteur) |
|---|--:|--:|--:|--:|--:|--:|--:|
| regime_general | 364 | 112 | 87 | 137 | 28 | 8 | 39 |
| msa_salaries | 216 | 60 | 31 | 108 | 17 | 9 | 28 |
| rsi | 195 | 48 | 31 | 105 | 11 | 10 | 24 |
| cancava | 182 | 42 | 28 | 101 | 11 | 10 | 21 |
| organic | 182 | 42 | 28 | 101 | 11 | 9 | 21 |
| fonction_publique_etat | 200 | 59 | 23 | 105 | 13 | 2 | 52 |
| cnracl | 162 | 28 | 17 | 105 | 12 | 2 | 58 |
| fspoeie | 124 | 28 | 16 | 68 | 12 | 4 | 26 |
| cnavpl | 119 | 37 | 12 | 63 | 7 | 6 | 14 |
| ircantec | 115 | 41 | 5 | 60 | 9 | 2 | 31 |
| cnbf | 92 | 27 | 8 | 53 | 4 | 3 | 14 |
| agirc_arrco | 104 | 50 | 3 | 39 | 12 | 4 | 24 |
| agirc | 97 | 52 | 0 | 34 | 11 | 7 | 21 |
| ieg | 70 | 11 | 9 | 43 | 7 | 1 | 6 |
| sncf | 70 | 12 | 9 | 40 | 9 | 0 | 6 |
| banque_de_france | 77 | 20 | 11 | 34 | 12 | 2 | 13 |
| arrco | 96 | 50 | 3 | 33 | 10 | 4 | 21 |
| crpcen | 66 | 14 | 8 | 36 | 8 | 1 | 11 |
| ratp | 57 | 11 | 5 | 35 | 6 | 0 | 4 |
| marins | 54 | 3 | 10 | 36 | 5 | 0 | 3 |
| msa_non_salaries | 111 | 63 | 13 | 27 | 8 | 5 | 14 |
| opera_de_paris | 58 | 10 | 8 | 36 | 4 | 0 | 14 |
| mines | 46 | 1 | 5 | 36 | 4 | 0 | 12 |
| arrco_tranche_2 | 84 | 47 | 2 | 25 | 10 | 4 | 21 |
| rci | 84 | 41 | 12 | 24 | 7 | 5 | 5 |
| cipav_complementaire | 76 | 46 | 1 | 26 | 3 | 5 | 3 |
| arrco_cultes | 66 | 37 | 0 | 18 | 11 | 5 | 13 |
| ipacte | 40 | 10 | 1 | 27 | 2 | 2 | 20 |
| agirc_entreprises_nouvelles | 75 | 48 | 0 | 17 | 10 | 4 | 13 |
| arrco_tranche_2_entreprises_nouvelles | 71 | 44 | 0 | 17 | 10 | 4 | 13 |
| rafp | 38 | 8 | 1 | 26 | 3 | 1 | 3 |
| igrante | 39 | 10 | 1 | 26 | 2 | 2 | 20 |
| assurances_sociales | 29 | 0 | 0 | 29 | 0 | 0 | 0 |
| cavec_complementaire | 51 | 25 | 1 | 23 | 2 | 3 | 3 |
| comedie_francaise | 46 | 10 | 8 | 24 | 4 | 0 | 3 |
| cancava_avant_1973 | 50 | 25 | 1 | 20 | 4 | 2 | 3 |
| cavimac | 72 | 39 | 15 | 10 | 8 | 8 | 3 |
| organic_avant_1973 | 50 | 25 | 1 | 20 | 4 | 2 | 3 |
| pensions_civiles_1853 | 44 | 18 | 0 | 23 | 3 | 0 | 8 |
| carpv_complementaire | 29 | 5 | 1 | 21 | 2 | 2 | 3 |
| carcom | 47 | 26 | 0 | 11 | 10 | 4 | 9 |
| nric | 58 | 29 | 8 | 15 | 6 | 4 | 2 |
| seita | 22 | 0 | 1 | 17 | 4 | 0 | 4 |
| carcdsf_complementaire | 38 | 26 | 1 | 6 | 5 | 8 | 3 |
| port_strasbourg | 22 | 1 | 2 | 16 | 3 | 0 | 3 |
| asv_conventionnes | 54 | 42 | 0 | 9 | 3 | 6 | 0 |
| rco_artisans | 45 | 23 | 8 | 8 | 6 | 4 | 2 |
| cavp_complementaire | 63 | 49 | 1 | 6 | 7 | 4 | 3 |
| carmf_complementaire | 51 | 40 | 1 | 6 | 4 | 7 | 3 |
| fonctionnaires_pacifique | 34 | 16 | 1 | 13 | 4 | 0 | 0 |
| msa_rco | 42 | 26 | 4 | 9 | 3 | 4 | 3 |
| carpimko_complementaire | 55 | 45 | 1 | 6 | 3 | 6 | 3 |
| cavamac_complementaire | 34 | 22 | 1 | 6 | 5 | 4 | 3 |
| cavom_complementaire | 31 | 20 | 1 | 6 | 4 | 4 | 3 |
| organic_conjoints_batiment | 33 | 23 | 0 | 8 | 2 | 3 | 0 |
| ircec_raap | 29 | 20 | 1 | 5 | 3 | 5 | 3 |
| cprn_complementaire | 43 | 32 | 1 | 6 | 4 | 3 | 3 |
| ircec_racl | 27 | 19 | 1 | 4 | 3 | 5 | 3 |
| ircec_racd | 25 | 17 | 1 | 4 | 3 | 4 | 3 |
| unirs | 40 | 29 | 2 | 4 | 5 | 2 | 0 |
| cnbf_complementaire | 25 | 17 | 1 | 4 | 3 | 3 | 3 |
| crpnpac_tranche_2 | 42 | 33 | 0 | 3 | 6 | 0 | 0 |
| cese_membres | 23 | 9 | 8 | 3 | 3 | 3 | 0 |
| crpnpac | 42 | 33 | 0 | 3 | 6 | 0 | 0 |
| regimes_professionnels_integres | 8 | 0 | 0 | 4 | 4 | 0 | 0 |
| ircec_raap_taux_amenage | 24 | 20 | 0 | 2 | 2 | 4 | 0 |
| enseignants_prive_additionnel | 22 | 17 | 0 | 3 | 2 | 3 | 0 |
| cps_saint_pierre_et_miquelon | 14 | 5 | 2 | 5 | 2 | 1 | 0 |
| asv_chirurgiens_dentistes | 20 | 15 | 0 | 3 | 2 | 2 | 0 |
| cssm_mayotte | 12 | 4 | 1 | 7 | 0 | 0 | 0 |
| gerants_debits_tabac | 36 | 29 | 0 | 7 | 0 | 0 | 6 |
| asv_sages_femmes | 14 | 9 | 0 | 3 | 2 | 2 | 0 |
| cprn_section_b | 10 | 8 | 0 | 2 | 0 | 4 | 0 |
| cci_paris | 22 | 12 | 5 | 0 | 5 | 1 | 0 |
| igrante_tranche_2 | 5 | 0 | 1 | 3 | 1 | 2 | 3 |
| chemins_fer_secondaires | 193 | 147 | 41 | 4 | 1 | 0 | 3 |
| asv_auxiliaires_medicaux | 11 | 6 | 0 | 3 | 2 | 0 | 0 |
| cafat_nouvelle_caledonie | 12 | 0 | 8 | 2 | 2 | 1 | 0 |
| asv_directeurs_laboratoire | 15 | 10 | 0 | 3 | 2 | 0 | 0 |
| canssm_personnel | 2 | 0 | 0 | 1 | 1 | 2 | 0 |
| wallis_et_futuna | 4 | 0 | 0 | 3 | 1 | 0 | 0 |
| assemblees_parlementaires | 4 | 0 | 0 | 4 | 0 | 0 | 0 |
| regies_ferroviaires_outre_mer | 3 | 0 | 0 | 3 | 0 | 0 | 0 |
| crfom | 3 | 0 | 0 | 3 | 0 | 0 | 0 |
| cci_roubaix | 3 | 0 | 1 | 1 | 1 | 1 | 0 |
| parlement_europeen | 3 | 0 | 0 | 2 | 1 | 0 | 0 |
| entrepreneurs_batiment | 7 | 3 | 1 | 3 | 0 | 0 | 0 |
| credit_foncier | 2 | 0 | 0 | 1 | 1 | 0 | 0 |
| crfm_mayotte | 2 | 0 | 0 | 1 | 1 | 0 | 0 |
| atc_icna | 35 | 3 | 30 | 1 | 1 | 0 | 0 |
| elus_pacifique | 2 | 0 | 0 | 1 | 1 | 0 | 0 |
| ortf | 2 | 0 | 0 | 2 | 0 | 0 | 0 |
| cps_polynesie | 19 | 17 | 1 | 1 | 0 | 0 | 0 |
| cultes_alsace_moselle | 12 | 12 | 0 | 0 | 0 | 1 | 0 |
| compagnie_generale_eaux | 3 | 3 | 0 | 0 | 0 | 1 | 0 |
| avts | 1 | 0 | 0 | 1 | 0 | 0 | 0 |
| cps_polynesie_tranche_b | 13 | 11 | 1 | 1 | 0 | 0 | 0 |
| retrep | 10 | 10 | 0 | 0 | 0 | 0 | 0 |
| elus_locaux_ircantec | 10 | 10 | 0 | 0 | 0 | 0 | 0 |
| imprimerie_nationale | 5 | 1 | 4 | 0 | 0 | 0 | 0 |
| (sans régime) | 9 | 9 | 0 | 0 | 0 | 0 | 0 |

## Les Journaux officiels déjà téléchargés

L'index des fac-similés (`sources/fac_similes.csv`, dossier du projet) compte
2 383 textes datés dans les numéros que le projet garde. 1 960 ne sont ni
cités par une fiche ni transcrits ; 1 945 ont leur identifiant JORF. La
plupart sont des arrêtés (1 043) et des décrets (774) étrangers aux
retraites, parus le même jour qu'un texte utile.

Cinquante-six de ces textes sont pourtant nommés, par leur numéro, dans une
fiche qui ne porte ni leur identifiant ni leur citation : c'est le travail le
plus rentable, le fac-similé étant déjà là. `projet` dit qu'il est dans le
dossier du projet, `github` dans le dépôt privé des fac-similés.

- `JORFTEXT000000326051`, n° 46-1378 (projet) : compagnie_generale_eaux_transfert_1991, trimestres_avant_1972, un_statut_par_annee
- `JORFTEXT000000685579`, n° 46-1433 (github) : limite_age_mines
- `JORFTEXT000000669623`, n° 48-1108 (projet) : cultes_alsace_moselle_reversion, marins_salaire_de_reference
- `JORFTEXT000000302112`, n° 48-1573 (github) : cultes_alsace_moselle_pension, cultes_alsace_moselle_reversion
- `JORFTEXT000000691682`, n° 48-486 (github) : revalorisation_chemins_fer_secondaires
- `JORFTEXT000000326835`, n° 48-593 (projet) : trimestres_avant_1972
- `JORFTEXT000000505131`, n° 49-1586 (github) : cnavpl_allocation_avant_2004
- `JORFTEXT000000675489`, n° 50-1225 (projet) : decote_avant_1983, majoration_duree_apres_65_ans, majorations_forfaitaires_1972_1982, minimum_contributif, pension_d_invalidite_substituee, pension_maximale_regime_general, taux_plein_travailleurs_manuels, trimestres_avant_1972, trimestres_retenus_1972_1974, versement_forfaitaire_unique
- `JORFTEXT000000675970`, n° 50-1318 (projet) : carpv_minoration_age_seul, cotisation_par_classes_liberales, decret_2026_418_liberaux
- `JORFTEXT000000878353`, n° 50-147 (projet) : trimestres_avant_1972
- `JORFTEXT000000688201`, n° 51-590 (projet) : cultes_alsace_moselle_reversion
- `JORFTEXT000000317886`, n° 51-721 (projet) : enfants_crpcen, majoration_apres_age_crpcen, reversion_crpcen
- `JORFTEXT000000491546`, n° 53-1298 (github) : ipacte_points
- `JORFTEXT000000508784`, n° 53-306 (projet) : marins_salaire_de_reference
- `JORFTEXT000000847493`, n° 53-711 (projet) : crfom_regime_du_decret_1950, limite_age_chemins_fer_secondaires, limite_age_fonction_publique, limite_age_ieg, limite_age_mines, limite_age_ouvriers_etat, limite_age_sncf_ratp, prolongation_activite_carriere_incomplete, prolongation_activite_categorie_active, recul_limite_age_enfants
- `JORFTEXT000000687459`, n° 55-753 (projet) : carriere_longue, cotisation_agricole_de_1952, majoration_dix_pour_cent
- `JORFTEXT000000325180`, n° 58-436 (projet) : minimum_contributif
- `JORFTEXT000000503213`, n° 61-1304 (projet) : versement_unique_ircec
- `JORFTEXT000000849424`, n° 61-272 (github) : assurance_volontaire_tierce_personne, pension_d_invalidite_substituee
- `JORFTEXT000000305256`, n° 62-420 (projet) : raap_classe_speciale, raap_seuil_d_affiliation, raap_taux_amenage_racd_racl, versement_unique_ircec
- `JORFTEXT000000509393`, n° 64-1377 (projet) : igrante_points
- `JORFTEXT000000672574`, n° 64-993 (github) : points_avant_1973_independants
- `JORFTEXT000000849963`, n° 65-773 (projet) : bonification_cinquieme_sapeurs_pompiers, decompte_des_services_fonction_publique, depart_anticipe_parents_trois_enfants, indemnite_de_feu_sapeurs_pompiers, interpenetration_fonction_publique, limite_age_fonction_publique, majoration_enfants_plafond_fonction_publique, minimum_garanti, prolongation_activite_carriere_incomplete, prolongation_activite_categorie_active, temps_partiel_fonction_publique
- `JORFTEXT000000850216`, n° 65-836 (projet) : decompte_des_services_fonction_publique, interpenetration_fonction_publique, majoration_enfants_plafond_fonction_publique, minimum_garanti, reversion_fspoeie
- `JORFTEXT000000870248`, n° 66-247 (github) : points_avant_1973_independants
- `JORFTEXT000000876792`, n° 67-65 (projet) : igrante_points
- `JORFTEXT000000868342`, n° 68-382 (projet) : decompte_des_services_regimes_speciaux, decote_opera_de_paris, limite_age_opera, majoration_enfants_regimes_speciaux, priorite_majorations_enfants, surcote_regimes_speciaux
- `JORFTEXT000000869089`, n° 68-566 (projet) : marins_salaire_de_reference
- `JORFTEXT000000304046`, n° 70-393 (projet) : marins_salaire_de_reference
- `JORFTEXT000000520300`, n° 71-123 (projet) : reversion
- `JORFTEXT000000510197`, n° 71-542 (projet) : asv_medecins_points
- `JORFTEXT000000335687`, n° 71-544 (projet) : asv_medecins_points
- `JORFTEXT000000695760`, n° 72-1098 (github) : reversion
- `JORFTEXT000000875410`, n° 72-1223 (projet) : services_passes_generalisation_1973
- `JORFTEXT000000329127`, n° 74-428 (projet) : coefficient_anticipation_ircantec
- `JORFTEXT000000703460`, n° 74-434 (projet) : points_avant_1973_independants
- `JORFTEXT000000500360`, n° 74-436 (projet) : cavamac_minoration_age_seul
- `JORFTEXT000000333963`, n° 75-1278 (projet) : crfom_regime_du_decret_1950
- `JORFTEXT000000502489`, n° 76-405 (projet) : majorations_forfaitaires_1972_1982, taux_plein_travailleurs_manuels
- `JORFTEXT000000856065`, n° 76-559 (projet) : majoration_conjoint_a_charge
- `JORFTEXT000000874390`, n° 78-319 (projet) : coefficient_anticipation_ircantec, majorations_forfaitaires_1972_1982
- `JORFTEXT000000879958`, n° 78-780 (projet) : majoration_apres_age_crpcen
- `JORFTEXT000000696805`, n° 80-552 (projet) : retrep_avantages_temporaires
- `JORFTEXT000000878282`, n° 81-755 (projet) : decret_2026_418_liberaux
- `JORFTEXT000000703628`, n° 82-1105 (github/projet) : marins_salaire_de_reference
- `JORFTEXT000000334845`, n° 82-1142 (github/projet) : minimum_contributif
- `JORFTEXT000000699274`, n° 82-625 (github/projet) : retrep_avantages_temporaires
- `JORFTEXT000000519979`, n° 82-629 (github/projet) : majorations_forfaitaires_1972_1982
- `JORFTEXT000000881780`, n° 84-127 (projet) : reversion
- `JORFTEXT000000337254`, n° 84-435 (projet) : raap_classe_speciale
- `JORFTEXT000000316789`, n° 85-1090 (projet) : cavom_assiette_2016
- `JORFTEXT000000316790`, n° 85-1092 (projet) : cotisation_par_classes_liberales
- `JORFTEXT000000867396`, n° 87-175 (projet) : enfants_mayotte, mayotte_pension_de_base
- `JORFTEXT000000402878`, n° 2000-1327 (github) : cnbf_cotisation_proportionnelle
- `JORFTEXT000000449503`, n° 2005-1233 (projet) : retrep_avantages_temporaires
- `JORFTEXT000024778955`, n° 2011-1500 (projet) : crpn_majoration_temporaire, crpn_ouverture_du_droit, crpn_pension_des_navigants, crpn_talon, decote_crpn, liquidation_regime_par_regime

## L'ordre du sourçage

1. Les 56 textes ci-dessus : lire le fac-similé, porter l'identifiant et la
   citation exacte dans la version qui le nomme ; corriger selon la règle 1
   du projet si le texte contredit la fiche.
2. Les 109 versions sans texte : chercher le texte dans l'index de la DILA
   (`scripts/fetch/dila_cherche.py`), puis dans les fac-similés.
3. Les 514 versions nommées seulement : relire chaque texte nommé et y porter
   sa citation, en commençant par les 154 que le moteur lit.
4. Les 246 renvois sans texte, en citant le texte de la version visée.

Avant chaque régime, vérifier qu'aucun autre chantier n'y travaille (règle 2
du projet) : le 6 décembre, l'action 191 avance sur les gérants de débits de
tabac, les militaires, Mayotte et la surcote agricole, et deux branches
d'attente touchent la CRPCEN.
