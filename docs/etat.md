# État du dépôt

*Le tableau de bord (`docs/architecture.md`, § 9.1). Fabriqué par `scripts/tableau_de_bord.py` depuis la carte des règles, la liste de contrôle des textes et les registres qui ne sont pas encore des vues : aucun nombre n'y est écrit à la main. Pour le corriger, on corrige la fiche ou le registre, puis on relance le script ; un test refuse une copie périmée.*

## 1. Où en est-on

**Les régimes.** L'inventaire en compte 140 : 30 modélisés, 60 partiels, 2 prestations servies à côté de la pension, 37 hors champ, 3 routages.

Pesés par leurs retraités de droit direct (2024, enquête EACR de la DREES, où un polypensionné compte dans chacune de ses caisses) :

| Couverture | Retraités-caisses | Part |
|---|---|---|
| régime modélisé | 17 847 343 | 45 % |
| régime partiel | 21 518 213 | 54 % |
| sections libérales, couverture mêlée | 424 386 | 1 % |

*Modélisé ne veut pas dire exact* : les 316 règles approchées de la carte touchent aussi des régimes modélisés (section 2).

**La carte des règles** (`data/reference/regles/`) : 423 fiches, dont 2 relations. La veille en est une vue (`python scripts/veille_droit.py`).

| État | Fiches |
|---|---|
| conformes | 39 |
| transcrites | 30 |
| approchées | 316 |
| pas encore modélisées | 35 |
| manquantes | 1 |
| à vérifier | 2 |

- Confrontées à au moins un exemple officiel : **88 sur 423** (338 exemples : 322 reproduits, 16 en écart connu, section 2).
- Citées dans le code par leur identifiant : **261 sur 423**. Le lien entre une règle et le code qui l'applique n'existe pas encore pour les autres.
- Désignées par les interrupteurs des fichiers de régime : **76 sur 423**, par 1 235 renvois ; chacune déclare la valeur que le moteur lit (`code.interrupteurs`) et dit ce qu'il en fait.
- Mûres, sans rien qui manque à leur contrat : **327 sur 423**. Une fiche tirée d'un registre ne sait pas encore son domaine, ses régimes, son étape ni ses versions : ce qui lui manque est à faire (section 3).
- Découpées en versions : **363 sur 423**, soit 1801 versions, dont 258 supposées ; le partage des versions se contrôle sur chacune.
- Réformes du calendrier : 141, dont 18 déclarées non appliquées.

**Ce que l'extérieur prouve** (`scripts/etiquettes.py`, action 194). Un test vert dit que le calcul rend ce que nous attendions, non que nous attendions juste. Ne compte ici que ce que quelqu'un d'autre a publié pour le même cas : une caisse, une administration, une statistique.

**152 pensions entières** comparées à celles que quelqu'un d'autre publie, 133 retrouvées ; 128 en euros, dans des régimes qui servent 81 % des pensions que la DREES recense, et 24 en part du salaire de base : celles-là éprouvent le taux et la durée, non le salaire de référence.

| Régime | Pensions servies | Comparées en euros | En part du salaire | Retrouvées |
|---|---|---|---|---|
| Régime général de la Sécurité sociale (Cnav) | 14 744 736 | 43 | 21 | 57 |
| Retraite complémentaire Agirc-Arrco | 12 795 748 | 47 |  | 37 |
| Retraite complémentaire des agents non titulaires de l'État et des collectivités publiques (Ircantec) | 2 108 941 | **aucune** |  |  |
| Pensions civiles et militaires de retraite (Service des retraites de l'État) | 2 018 190 | 1 | 3 | 4 |
| Régime des salariés agricoles (MSA) | 1 678 770 | **aucune** |  |  |
| Régime des fonctionnaires territoriaux et hospitaliers (CNRACL) | 1 393 246 | 2 |  | 2 |
| Régime complémentaire des indépendants | 1 202 469 | **aucune** |  |  |
| Régime des non-salariés agricoles (MSA) | 1 023 064 | **aucune** |  |  |
| Retraite complémentaire obligatoire des non-salariés agricoles | 616 621 | **aucune** |  |  |
| Retraite additionnelle de la fonction publique | 603 362 | 17 |  | 15 |
| Régime de base des professions libérales (CNAVPL) | 460 991 | **aucune** |  |  |
| complémentaires des libéraux | 424 386 | 5 |  | 5 |
| Régime spécial de retraite du personnel de la SNCF (CPRPF) | 186 110 | **aucune** |  |  |
| Régime des industries électriques et gazières (CNIEG) | 136 781 | 1 |  | 1 |
| Régime spécial des mines (CANSSM) | 86 133 | 1 |  | 1 |
| Régime des clercs et employés de notaires (CRPCEN) | 70 377 | **aucune** |  |  |
| Régime des marins (ENIM) | 62 598 | **aucune** |  |  |
| Régime de retraite des ouvriers de l'État (FSPOEIE) | 62 155 | **aucune** |  |  |
| Régime spécial de retraite du personnel de la RATP (CRP RATP) | 39 206 | 1 |  | 1 |
| Régime des cultes (CAVIMAC) | 28 968 | **aucune** |  |  |
| Régime de base des avocats (CNBF) | 16 590 | 1 |  | 1 |
| Complémentaire des avocats (CNBF) | 15 731 | **aucune** |  |  |
| Régime spécial de retraite de la Banque de France | 14 769 | **aucune** |  |  |
| hors de l'enquête de la DREES |  | 9 |  | 9 |

**146 tests** sur 8 986 comparent au moins un morceau d'une pension à un tel chiffre ; 151 l'opposent à un autre modèle, qui peut se tromper avec nous, et 24 à une photo de ses propres résultats. Les autres tiennent notre lecture des textes, les données, la page Coût ou le programme : ils empêchent de casser une pension, ils ne la prouvent pas.

**La carte de justesse** (`src/retraite_notionnelle/noyau/justesse.py`, action 194). L'état de la carte des règles, ci-dessus, est un mot que la fiche déclare ; celui-ci se calcule depuis les preuves, et personne ne l'écrit. Une partie est une règle sur une période : une version de fiche, ou la fiche entière tant qu'elle n'est pas découpée. Elle est prouvée quand son texte est lu avec sa trace et qu'une grille indépendante — des valeurs attendues posées depuis le seul texte, sans lire le code, sur chaque seuil de la règle — est verte ; un exemple officiel, un autre moteur ou le simulateur d'une caisse en sont des témoins, qui ne prouvent pas seuls.

**22 parties prouvées sur 1861**, dont 12 avec témoin et 10 au texte seul. 21 fausses (section 2), 1257 approchées, 441 non vérifiées, 120 hors champ. Un cliquet tient les parties prouvées (`tests/cliquets_de_justesse/prouvees.yaml`) : aucune ne recule sans le dire.

| Famille de régimes | Parties | Prouvées | Fausses | Approchées | Non vérifiées | Hors champ | Texte tracé | Témoignées par un exemple officiel |
|---|---|---|---|---|---|---|---|---|
| salariés du privé, régimes de base | 492 | 22 | 6 | 279 | 106 | 79 | 363 | 57 |
| salariés du privé, complémentaires | 238 | 13 | 3 | 161 | 56 | 5 | 161 | 27 |
| fonction publique | 367 | 13 | 8 | 233 | 95 | 18 | 272 | 40 |
| artisans, commerçants et autres non-salariés | 275 | 20 | 4 | 172 | 59 | 20 | 196 | 49 |
| régimes agricoles | 303 | 22 | 6 | 192 | 70 | 13 | 216 | 52 |
| libéraux et avocats | 412 | 13 | 0 | 294 | 82 | 23 | 288 | 37 |
| régimes spéciaux | 694 | 22 | 1 | 473 | 182 | 16 | 554 | 54 |
| retraite additionnelle, en capitalisation | 40 | 5 | 3 | 11 | 10 | 11 | 33 | 13 |
| sans famille | 1 | 0 | 0 | 1 | 0 | 0 | 0 | 0 |
| toute la carte | 1861 | 22 | 21 | 1257 | 441 | 120 | 1411 | 128 |

Une partie compte dans chaque famille de ses régimes, et une fois dans le total. Parmi les 1861 parties, 258 sont des versions supposées, qu'aucune grille ne peut prouver tant que leur texte n'est pas retrouvé ; 57 ont un exemple officiel que leur fiche cite sans dire pour quelle version, et qui ne témoigne donc pour aucune. Les confrontations aux autres moteurs que 46 fiches racontent en prose ne valent pas témoin : rien n'y dit, cas par cas, ce qui concorde. La carte ne connaît encore que les règles : les barèmes, les régimes de bout en bout, les cas types et les totaux n'y ont pas leurs preuves (section 4).

**Un autre moteur, quantité par quantité.** TRAJECTOiRE (3.3.2) rejoue 85 carrières (`tests/temoins/trajectoire_3/ecarts.json`, `scripts/confronter_trajectoire.py`) : **524 quantités sur 824** concordent. Un écart n'est pas une erreur du dépôt, seul le texte tranche ; il dit où relire. Chaque cas est une carrière entière, que rien ne rattache encore à une règle : ce tableau ne change l'état d'aucune partie.

| Quantité | Cas | Concordent | En écart |
|---|---|---|---|
| pension_totale | 62 | 5 | 57 |
| fonction_publique | 29 | 4 | 25 |
| points_rafp | 29 | 4 | 25 |
| rafp | 29 | 4 | 25 |
| salaire_annuel_moyen | 31 | 6 | 25 |
| regime_general | 31 | 8 | 23 |
| traitement_de_reference | 29 | 6 | 23 |
| trimestres | 85 | 65 | 20 |
| taux | 75 | 63 | 12 |
| trimestres_requis | 75 | 64 | 11 |
| minimum | 62 | 55 | 7 |
| rafp_en_capital | 29 | 24 | 5 |
| carriere_longue | 85 | 81 | 4 |
| msa_non_salaries | 4 | 0 | 4 |
| msa_rco | 4 | 0 | 4 |
| points_msa_non_salaries | 4 | 0 | 4 |
| points_msa_rco | 4 | 0 | 4 |
| report_regime_general | 4 | 0 | 4 |
| age_ouverture | 68 | 65 | 3 |
| asv_conventionnes | 2 | 0 | 2 |
| carmf_complementaire | 2 | 0 | 2 |
| cnavpl | 2 | 0 | 2 |
| points_asv_conventionnes | 2 | 0 | 2 |
| points_carmf_complementaire | 2 | 0 | 2 |
| points_cnavpl | 2 | 0 | 2 |
| report_fonction_publique | 2 | 0 | 2 |
| points_arrco | 11 | 10 | 1 |
| majoration_complementaires | 2 | 2 | 0 |
| majoration_fonction_publique | 1 | 1 | 0 |
| majoration_regime_general | 2 | 2 | 0 |
| points_agirc | 2 | 2 | 0 |
| points_agirc_arrco | 20 | 20 | 0 |
| valeur_point_agirc | 2 | 2 | 0 |
| valeur_point_agirc_arrco | 20 | 20 | 0 |
| valeur_point_arrco | 11 | 11 | 0 |

**Les filets de la carte** (`src/retraite_notionnelle/noyau/filets.py`, `scripts/filets.py`, action 194, étape B). Ils ne prouvent rien, et leur section ne change l'état d'aucune partie : ils disent où regarder d'abord.

*Le balayage de cohérence* (2026-11-21) : 528 615 calculs des treize cas types, écrits en part du salaire moyen de chaque année, générations 1940 à 1990, départs par trimestre jusqu'à 70 ans. Cotiser plus ne baisse jamais la pension, sauf baisse qu'une liste rattache à un texte (`tests/cliquets_de_justesse/baisses_legales.yaml`) ; et aucun saut du taux de remplacement entre deux générations voisines au-delà de 1 %, hors des bornes que les tables et les versions du paquet posent, ou d'un trimestre validé de plus. **3052 anomalies à expliquer** : 1974 sauts ; baisses, 691 sous un salaire plus haut une année, 208 sous une année d'activité de plus, 179 sous un départ plus tard. Chacune est une piste, non une erreur établie ; le cliquet (`tests/cliquets_de_justesse/filets.yaml`) n'en laisse pas monter le nombre.

| Sorte | Cas type | Génération | Pensions | Âges | Écart le plus fort |
|---|---|---|---|---|---|
| baisse_a | exploitant_agricole | 1985-01 | 37 | 62,00 à 66,75 | -0,00 % |
| baisse_a | exploitant_agricole | 1986-01 | 37 | 62,00 à 66,75 | -0,00 % |
| saut | agent_sncf_conduite | 1949-10 | 35 | 50,25 à 69,75 | 1,63 % |
| baisse_a | exploitant_agricole | 1959-01 | 33 | 61,00 à 65,75 | -0,00 % |
| baisse_a | exploitant_agricole | 1984-01 | 33 | 63,00 à 66,75 | -0,00 % |
| baisse_a | exploitant_agricole | 1970-01 | 27 | 63,00 à 67,50 | -0,00 % |
| baisse_a | exploitant_agricole | 1972-01 | 27 | 62,00 à 67,50 | -0,00 % |
| baisse_a | exploitant_agricole | 1981-01 | 27 | 62,00 à 66,75 | -0,00 % |
| baisse_a | exploitant_agricole | 1973-01 | 26 | 63,00 à 67,50 | -0,00 % |
| baisse_a | exploitant_agricole | 1979-01 | 25 | 64,00 à 67,00 | -0,00 % |
| baisse_a | exploitant_agricole | 1983-01 | 25 | 62,00 à 66,75 | -0,00 % |
| baisse_a | exploitant_agricole | 1982-01 | 24 | 62,00 à 66,75 | -0,00 % |
| baisse_a | exploitant_agricole | 1958-01 | 23 | 61,00 à 65,50 | -0,00 % |
| baisse_a | exploitant_agricole | 1980-01 | 22 | 63,00 à 67,00 | -0,00 % |
| baisse_a | exploitant_agricole | 1990-01 | 22 | 63,00 à 66,25 | -0,00 % |

*La neutralisation* (2026-11-21) : chaque partie mutée — ses paramètres, la source que sa fiche nomme, ses interrupteurs —, les 937 témoins de simulation rejoués. Sur 949 parties, **494 gardées**, 192 non gardées (le paquet change, aucun témoin), 263 hors d'atteinte (aucune mutation ne change le paquet). Une partie non gardée n'est pas fausse : elle n'est pas surveillée. Les exemples officiels ne sont pas rejoués : la garde est une borne basse.

| Famille de régimes | Gardées | Non gardées | Hors d'atteinte |
|---|---|---|---|
| retraite additionnelle, en capitalisation | 5 | 0 | 19 |
| régimes agricoles | 24 | 22 | 11 |
| salariés du privé, régimes de base | 74 | 62 | 82 |
| salariés du privé, complémentaires | 94 | 22 | 24 |
| fonction publique | 39 | 37 | 53 |
| libéraux et avocats | 126 | 7 | 17 |
| artisans, commerçants et autres non-salariés | 39 | 10 | 23 |
| sans famille | 1 | 0 | 0 |
| régimes spéciaux | 92 | 32 | 34 |

Non gardées : `complement_differentiel_rco / avant_le_complement`, `complement_differentiel_rco / complement_de_2015`, `complement_differentiel_rco / complement_de_2016`, `complement_differentiel_rco / complement_de_2017`, `complement_differentiel_rco / complement_de_2026`, `complement_differentiel_rco / complement_de_novembre_2021`, `complement_differentiel_rco / complement_de_septembre_2023`, `majoration_retraite_proportionnelle / au_minimum_vieillesse`, `majoration_retraite_proportionnelle / pensions_dues_en_1998`, `majoration_retraite_proportionnelle / pensions_dues_en_1999`, `majoration_retraite_proportionnelle / pensions_dues_en_2000`, `majoration_retraite_proportionnelle / pensions_dues_en_2001`, `majoration_retraite_proportionnelle / pensions_dues_en_2007`, `majoration_retraite_proportionnelle / pensions_dues_en_2008`, `majoration_retraite_proportionnelle / plan_de_1997`, `pension_majoree_reference / pmr_de_2009`, `pension_majoree_reference / pmr_de_2011`, `pension_majoree_reference / pmr_de_2014`, `pension_majoree_reference / pmr_de_2026`, `pension_majoree_reference / pmr_de_septembre_2023`, `pension_majoree_reference / pmr_unique_de_2022`, `relevement_des_exploitants_2023 / pensions_d_avant_septembre_2023`, `carriere_longue_reputes_cotises_autres / deux_trimestres_de_chomage`, `carriere_longue_reputes_cotises_autres / l_assurance_des_parents_au_foyer`, `carriere_longue_reputes_cotises_autres / quatre_de_chomage_et_la_maternite`, `carriere_longue_reputes_cotises_autres / service_national_et_incapacite_temporaire`, `conge_supplementaire_naissance / cinquante_huit_jours`, `inaptitude_au_travail / incapacite_permanente_2015`, `inaptitude_au_travail / ordonnance_1945`, `limite_age_contractuels / code_general_2022`, `limite_age_contractuels / loi_de_1947`, `limite_age_contractuels / loi_de_2010`, `limite_age_contractuels / loi_de_2012`, `limite_age_contractuels / reforme_2023`, `majoration_conjoint_a_charge / decret_du_12_janvier_2007`, `majoration_conjoint_a_charge / loi_du_23_aout_1948`, `majoration_duree_assurance_enfants / sans_droit_avant_1972`, `majorations_forfaitaires_1972_1982 / en_1972`, `majorations_forfaitaires_1972_1982 / en_1973`, `majorations_forfaitaires_1972_1982 / en_1974`, `minimum_contributif / avpf_et_ava_2023`, `minimum_contributif / limitation_du_cumul_1984`, `minimum_contributif / majoration_des_periodes_cotisees_2005`, `minimum_contributif / majoration_sans_distinction_2004`, `minimum_contributif / minimum_de_1983`, `minimum_contributif / pension_minimum_de_1945`, `minimum_contributif / pension_minimum_de_1976`, `minimum_contributif / seuil_de_120_trimestres_2009`, `pension_d_invalidite_substituee / age_legal_2011`, `pension_d_invalidite_substituee / invalide_qui_travaille_2010`, `pension_d_invalidite_substituee / ordonnance_1945`, `pension_d_invalidite_substituee / plancher_avts_1983`, `pension_maximale_regime_general / quarante_pour_cent_du_plafond`, `residence_et_minimum_vieillesse / residence_neuf_mois_2023`, `residence_et_minimum_vieillesse / residence_six_mois_2006`, `retraite_anticipee_handicap / cinquante_pour_cent_2015`, `retraite_anticipee_handicap / decret_2004`, `retraite_anticipee_handicap / duree_cotisee_2023`, `retraite_anticipee_handicap / majoration_2006`, `retraite_anticipee_handicap / travailleurs_handicapes_2011`, `retraite_progressive / deux_ans_avant_2014`, `retraite_progressive / pension_complete_recalculee_2006`, `reversion / age_51_2009`, `reversion / age_55_2009`, `reversion / majoration_2010_age_51`, `reversion / minimum_2012_age_51`, `reversion / minimum_2026_age_51`, `reversion / reforme_2004`, `sportifs_haut_niveau / seize_trimestres`, `sportifs_haut_niveau / trente_deux_trimestres`, `stages_formation_professionnelle / cinquante_jours_depuis_2015`, `stages_formation_professionnelle / tuc_et_stages_d_insertion`, `taux_plein_anciens_combattants_prisonniers / decret_du_23_janvier_1974`, `taux_plein_anciens_combattants_prisonniers / decret_du_7_juillet_2024`, `taux_plein_anciens_combattants_prisonniers / pratique_de_la_caisse_depuis_2011`, `taux_plein_anciens_combattants_prisonniers / premiere_annee_1974`, `taux_plein_anciens_deportes_internes / decret_du_23_avril_1965`, `taux_plein_meres_de_famille_ouvrieres / loi_du_30_decembre_1975`, `taux_plein_travailleurs_manuels / quarante_deux_ans`, `taux_plein_travailleurs_manuels / quarante_trois_ans`, `totalisation_des_periodes_etrangeres / organisations_internationales_2010`, `versement_forfaitaire_unique / code_de_la_securite_sociale`, `versement_forfaitaire_unique / decret_du_24_fevrier_1975`, `versement_forfaitaire_unique / loi_du_20_janvier_2014`, `coefficients_anticipation_agirc_1947 / avant_le_1er_avril_1947`, `coefficients_anticipation_agirc_1947 / convention_du_14_mars_1947`, `coefficients_anticipation_agirc_1947 / table_des_accords_de_1955`, `garantie_minimale_points_agirc / cent_quarante_quatre_points`, `garantie_minimale_points_agirc / cent_vingt_points`, `garantie_minimale_points_agirc / eteinte_avec_la_fusion`, `garantie_minimale_points_agirc / sans_garantie_avant_1989`, `majoration_dix_pour_cent`, `majoration_enfants_a_charge_agirc_arrco / accord_du_18_mars_2011`, `reversion_ircantec / divorces_1980`, `reversion_ircantec / enfant_1994`, `reversion_ircantec / veufs_1976`, `reversion_ircantec / veuves_1971`, `versement_unique_agirc_arrco / accord_du_17_novembre_2017`, `versement_unique_agirc_arrco / dispositif_de_2004`, `versement_unique_agirc_arrco / table_de_2020`, `versement_unique_agirc_arrco / table_de_2023`, `versement_unique_agirc_arrco / table_de_2024`, `versement_unique_agirc_arrco / table_de_2025`, `versement_unique_agirc_arrco / table_de_2026`, `versement_unique_ircantec / arrete_de_1976`, `versement_unique_ircantec / arrete_du_30_decembre_1970`, `bonification_cinquieme_militaires / loi_de_finances_pour_1972`, `bonification_cinquieme_militaires / loi_du_21_aout_2003`, `bonification_cinquieme_police_penitentiaire / loi_de_1957`, `bonification_cinquieme_police_penitentiaire / loi_du_9_novembre_2010`, `bonification_cinquieme_sapeurs_pompiers / decret_de_1986`, `bonification_cinquieme_sapeurs_pompiers / decret_de_2003`, `bonification_cinquieme_sapeurs_pompiers / decret_du_30_decembre_2010`, `bonification_cinquieme_sapeurs_pompiers / decret_du_3_juin_2023`, `decompte_des_services_fonction_publique / code_de_1964`, `depart_anticipe_parents_trois_enfants / avant_1982`, `depart_anticipe_parents_trois_enfants / loi_du_30_decembre_2004`, `enfants_fonction_publique / l12b_2004`, `enfants_fonction_publique / l12b_avant_1964`, `indemnite_de_feu_sapeurs_pompiers / decret_du_30_decembre_2010`, `indemnite_de_feu_sapeurs_pompiers / decret_du_31_decembre_2024`, `indemnite_de_feu_sapeurs_pompiers / loi_du_28_novembre_1990`, `limite_age_fonction_publique / code_general_2022`, `limite_age_fonction_publique / loi_de_1936`, `limite_age_ouvriers_etat / loi_de_2010`, `limite_age_ouvriers_etat / transition_jusqu_en_2012`, `majoration_duree_hospitaliers_actifs / loi_de_2003`, `majoration_duree_hospitaliers_actifs / loi_du_14_avril_2023`, `majoration_duree_hospitaliers_actifs / loi_du_9_novembre_2010`, `plafond_limite_age_fonction_publique / soixante_dix_ans`, `prime_speciale_sujetion_aides_soignants / loi_de_financement_pour_2004`, `prime_speciale_sujetion_aides_soignants / loi_du_9_novembre_2010`, `prolongation_activite_carriere_incomplete / code_general_2022`, `recul_limite_age_enfants / avant_1986`, `recul_limite_age_enfants / code_general_2022`, `recul_limite_age_enfants / plafond_de_2023`, `retraite_pour_invalidite_fonction_publique / avant_1964`, `retraite_pour_invalidite_fonction_publique / code_1964`, `retraite_pour_invalidite_fonction_publique / reforme_2003`, `reversion_fonction_publique / avant_1980`, `reversion_fonction_publique / complement_aspa_2025`, `reversion_fonction_publique / veuves_1980`, `services_et_duree_fonction_publique`, `asv_auxiliaires_medicaux_coefficients_d_age / avant_le_reglement_de_2026`, `asv_auxiliaires_medicaux_coefficients_d_age / reglement_de_2026`, `reversion_carcdsf / reglement_de_2026`, `reversion_carcdsf / statuts_de_2007`, `reversion_carcdsf / statuts_de_2011`, `reversion_cavamac / reglement_de_2026`, `reversion_cavamac / statuts_de_2011`, `carriere_longue_sauvegarde_de_2023 / decret_du_3_juin_2023`, `exoneration_independants_outre_mer`, `points_invalidite_independants / avant_la_rco_des_artisans`, `points_invalidite_independants / rci_deux_points_sans_cotisation`, `points_invalidite_independants / rci_quotient`, `points_invalidite_independants / rco_des_artisans_et_nric`, `reversion_rci / reglement_2013`, `taux_plein_a_soixante_cinq_ans / loi_du_9_novembre_2010`, `versement_unique_rci / reglement_de_2013`, `versement_unique_rci / reglement_de_2024`, `age_ouverture_banque_de_france_actifs / decret_de_2012`, `age_ouverture_banque_de_france_actifs / decret_de_2023`, `age_ouverture_banque_de_france_actifs / reglement_de_2007`, `decote_banque_de_france / tableau_par_periode_de_liquidation`, `enfants_crpcen / annee_par_enfant_1990`, `enfants_crpcen / avant_1990`, `enfants_crpcen / majoration_2006`, `enfants_crpcen / majoration_2008`, `enfants_ieg / avant_juillet_2008`, `enfants_ieg / bonification_2008`, `enfants_ratp / avant_juillet_2008`, `enfants_sncf / avant_juillet_2008`, `limite_age_banque_de_france / statut_de_2012`, `limite_age_ieg / decret_de_2008`, `limite_age_ieg / decret_de_2023`, `limite_age_mines / article_125_de_1993`, `limite_age_mines / decret_de_1954`, `limite_age_opera / decret_de_2008`, `limite_age_sncf_ratp / decret_de_2010`, `limite_age_sncf_ratp / decret_de_2011`, `limite_age_sncf_ratp / reforme_2023`, `marins_bonification_enfants / code_de_1968`, `marins_bonification_enfants / loi_du_12_avril_1941`, `marins_bonification_enfants / neuf_ans_d_education`, `minimum_pension_sncf / anciennete_2008`, `minimum_pension_sncf / taux_plein_2017`, `reversion_crpcen / avant_1990`, `reversion_crpcen / veuves_1990`, `reversion_ieg / veuves_1946`, `reversion_sncf / avant_2008`, `reversion_sncf / minimum_2008`, `reversion_sncf / minimum_2009`.

**La loi, rédaction par rédaction** (`data/reference/textes/`, § 6.6) : 19 476 rédactions d'articles, de 422 textes, lues le 2026-12-28 (index LEGI du dépôt : Freemium_legi_global_20250713-140000.tar.gz, incréments appliqués jusqu'au 20261227-212704). C'est le dénominateur de l'avancement : ce que les fiches ont lu, contre ce que la loi a écrit.

| Statut | Rédactions |
|---|---|
| rattachées à une version | 3 165 |
| sans effet | 238 |
| à rattacher | 622 |
| à examiner | 6 708 |
| sans statut | 8 743 |

**La personne** (§ 5) : une chronologie de faits datés, dans un réseau de personnes — aujourd'hui l'assuré, ses enfants et son conjoint —, que le relevé et le parcours déclarent (`src/retraite_notionnelle/chronologie.py`, et son jumeau). La carrière que le moteur liquide en est la vue. Ce que la saisie ne dit pas est présumé : 35 présomptions au vocabulaire, dont 3 posent leur fait dans la chronologie ; les autres s'appliquent dans le code, jusqu'à l'étape qui posera le leur.

| Présomption | Valeur | Fiches qui la lisent | Où elle s'applique |
|---|---|---|---|
| `jour_de_naissance` | 15 du mois | `date_effet_mois_suivant`, `sam_indemnites_de_maternite` | posée par la chronologie |
| `naissance_des_enfants` | 30 ans | `depart_anticipe_parents_ieg`, `depart_anticipe_parents_ratp`, `depart_anticipe_parents_sncf`, `depart_anticipe_parents_trois_enfants`, `enfants_banque_de_france`, `enfants_chemins_fer_secondaires`, `enfants_comedie_francaise`, `enfants_crpcen`, `enfants_fonction_publique`, `enfants_ieg`, `enfants_ratp`, `enfants_sncf`, `majoration_duree_assurance_enfants`, `priorite_majorations_enfants`, `reversion_ircantec`, `sam_indemnites_de_maternite` | posée par la chronologie |
| `radiation_au_1er_janvier_suivant` | le 1er janvier qui suit la dernière année de services, ou le départ s'il part en fonctions | `enfants_fonction_publique`, `pension_differee_fonction_publique`, `priorite_majorations_enfants`, `retablissement_fonction_publique` | droitAPension, sur un relevé (droit/coordonner.js), et la revalorisation de la pension différée (droit/liquider.js) ; son fait entrera à l'étape `coordonner_les_affiliations` |
| `agent_en_activite` | en activité, avec services effectifs | `ouverture_chemins_fer_secondaires`, `services_et_duree_fonction_publique` | _ligne_annuelle, qui fait de toute année d'emploi une année de services (carriere.py, carriere.js) ; son fait entrera à l'étape `compter_les_durees` |
| `pas_d_accord_des_parents` | aucun accord ; le défaut légal les donne à la mère | `enfants_mayotte`, `majoration_duree_assurance_enfants` | le paramètre beneficiaire des versions de la fiche majoration_duree_assurance_enfants, lu par MajorationsPourEnfants.par_enfant ; son fait entrera à l'étape `compter_les_durees` |
| `enfant_eleve_neuf_ans` | élevé neuf ans | `cci_paris_enfants`, `enfants_chemins_fer_secondaires`, `enfants_mayotte`, `majoration_duree_assurance_enfants` | les versions mda_1972 et mda_1975 de la fiche majoration_duree_assurance_enfants, qui écartent l'enfant de moins de neuf ans et présument les autres élevés par leur mère ; son fait entrera à l'étape `compter_les_durees` |
| `interruption_d_activite_par_la_mere` | remplie par la mère seule | `depart_anticipe_parents_ieg`, `depart_anticipe_parents_ratp`, `depart_anticipe_parents_sncf`, `depart_anticipe_parents_trois_enfants`, `enfants_banque_de_france`, `enfants_comedie_francaise`, `enfants_crpcen`, `enfants_fonction_publique`, `enfants_ieg`, `enfants_ratp` | le paramètre beneficiaire (mere) des versions de la fiche enfants_fonction_publique, lu par MajorationsPourEnfants.par_enfant, et des fiches depart_anticipe_parents_trois_enfants, lu par departParentTroisEnfants (droit/ouvrir.js), et depart_anticipe_parents_ieg, depart_anticipe_parents_sncf et depart_anticipe_parents_ratp, lu par enfantsRetenus (droit/regimes_speciaux.js) ; son fait entrera à l'étape `compter_les_durees` |
| `demande_de_pension_avant_2011` | demandée avant le 1er janvier 2011 | `depart_anticipe_parents_trois_enfants` | le paramètre ancien_calcul_jusqu_a de la version loi_du_9_novembre_2010 de la fiche depart_anticipe_parents_trois_enfants, lu par depart_parent_trois_enfants (droit/ouvrir.py, ouvrir.js) ; son fait entrera à l'étape `ouvrir_le_droit` |
| `mariage_des_conjoints` | 27 ans | `reversion`, `reversion_chemins_fer_secondaires`, `reversion_crpcen`, `reversion_fonction_publique`, `reversion_fspoeie`, `reversion_ieg`, `reversion_ircantec`, `reversion_sncf` | posée par la chronologie |
| `ressources_du_survivant` | 0 euros par an | `reversion`, `reversion_rci` | reversion (droit/reversion.py), qui ne compte au plafond du régime général, et à celui de la complémentaire des indépendants, que les réversions des autres régimes de base ; son jumeau JavaScript ; son fait entrera à l'étape `liquider_chaque_regime` |
| `survivant_seul` | seul | `reversion`, `reversion_rci`, `reversion_sncf` | reversion (droit/reversion.py), qui compare ses seules ressources au plafond d'une personne seule, au régime général et à la complémentaire des indépendants ; son jumeau JavaScript ; son fait entrera à l'étape `liquider_chaque_regime` |
| `retraites_du_survivant_servies` | dès la date d'effet | `majoration_forfaitaire_reversion`, `reversion` | reversion (droit/reversion.py), qui y applique la limite de cumul d'avant juillet 2004, compte ces retraites aux ressources depuis, refuse la majoration pour enfant à charge, et tient la réversion attribuée depuis pour non révisable dès sa date d'effet (_derniere_revision) ; son jumeau JavaScript ; son fait entrera à l'étape `liquider_chaque_regime` |
| `survivant_sans_droit_propre` | aucune retraite personnelle | `reversion` | _derniere_revision (droit/reversion.py), qui ne révise plus sa réversion du régime général à partir du premier jour du mois qui suit son âge légal (R. 353-1-1, b) ; son jumeau JavaScript ; son fait entrera à l'étape `liquider_chaque_regime` |
| `charge_jusqu_a_l_age_limite` | l'âge limite | `majoration_forfaitaire_reversion` | _jours_a_charge (droit/reversion.py), qui ne prolonge la charge que des périodes d'études, d'apprentissage et d'infirmité que la chronologie porte ; son jumeau JavaScript ; son fait entrera à l'étape `liquider_chaque_regime` |
| `majoration_demandee_des_sa_condition` | le premier jour du mois qui suit | `majoration_forfaitaire_reversion` | _parts_de_l_enfant (droit/reversion.py), qui la sert le premier jour du mois qui suit le jour où l'enfant naît ou redevient à charge ; son jumeau JavaScript ; son fait entrera à l'étape `liquider_chaque_regime` |
| `ressources_du_conjoint` | 0 euros par an | `minimum_vieillesse` | foyer_et_net (droit/foyer.py), qui compte au plafond de l'allocation de solidarité aux personnes âgées du couple les ressources que la saisie prête au conjoint, et aucune sinon ; son jumeau JavaScript ; son fait entrera à l'étape `foyer_et_net` |
| `domicile_fiscal_au_pays_de_residence` | le pays de résidence que la saisie dit | `cotisation_maladie_des_non_residents` | le net (moteur/js/contexte.js, Montants.duFoyer), qui ne prélève alors ni CSG, ni CRDS, ni CASA (L. 136-1) ; son fait entrera à l'étape `foyer_et_net` |
| `aucun_autre_revenu_que_ses_pensions` | la pension du système 1, et les ressources du conjoint déclaré, abattues de 10 % | `csg_des_pensions_selon_le_revenu` | le net (moteur/js/contexte.js, Montants.duFoyer), quand la saisie ne dit pas le revenu fiscal ; son fait entrera à l'étape `foyer_et_net` |
| `conjoint_de_l_autre_sexe` | l'autre sexe | `reversion_agirc_arrco`, `reversion_chemins_fer_secondaires`, `reversion_crpcen`, `reversion_fonction_publique`, `reversion_fspoeie`, `reversion_ieg`, `reversion_ircantec` | la saisie, qui donne au conjoint l'autre sexe quand elle ne le dit pas (moteur/js/saisie.js, Saisie.conjointDeclare) ; son fait entrera à l'étape `preparer_la_chronologie` |
| `reversion_demandee_dans_l_annee` | dans l'année | `majoration_forfaitaire_reversion`, `reversion`, `reversion_agirc_arrco`, `reversion_asv_medecins`, `reversion_carcdsf`, `reversion_carmf`, `reversion_cavamac`, `reversion_cci_paris`, `reversion_cese`, `reversion_cnavpl`, `reversion_ircantec`, `reversion_nrco`, `reversion_rafp`, `reversion_rci` | la date d'effet de la réversion (droit/reversion.py), au premier jour du mois qui suit le décès, ou qui suit l'âge requis ; son jumeau JavaScript ; son fait entrera à l'étape `liquider_chaque_regime` |
| `paye_dans_l_etat_de_residence` | la résidence que la saisie dit, la France sinon | `reversion_agirc_arrco` | la date d'effet de la réversion de l'Agirc-Arrco (moteur/js/droit/reversion.js, periodeSuivante), au premier jour du trimestre civil qui suit le décès d'un défunt payé au trimestre ; son fait entrera à l'étape `liquider_chaque_regime` |
| `reversion_demandee_le_mois_avant_sa_date_d_effet` | le mois qui précède la date d'effet | `reversion` | _ressources_a_la_date_d_effet (droit/reversion.py), qui examine les ressources d'une réversion du régime général d'avant juillet 2004 sur les trois ou douze mois civils qui précèdent ce mois, puis, la condition non remplie, sur ceux qui précèdent le décès (R. 353-1) ; son jumeau JavaScript ; son fait entrera à l'étape `liquider_chaque_regime` |
| `deces_apres_le_depart` | au départ | `reversion`, `reversion_agirc_arrco`, `reversion_asv_medecins`, `reversion_carcdsf`, `reversion_carmf`, `reversion_cavamac`, `reversion_cci_paris`, `reversion_cese`, `reversion_crpcen`, `reversion_fonction_publique`, `reversion_fspoeie`, `reversion_ieg`, `reversion_ircantec`, `reversion_nrco`, `reversion_rafp`, `reversion_rci`, `reversion_sncf` | l'échéancier (echeancier.py), qui liquide alors une réversion d'essai, hors du journal ; son jumeau JavaScript ; son fait entrera à l'étape `echeancier` |
| `validation_ircantec_demandee` | demandée | `retablissement_fonction_publique` | retablir (droit/coordonner.py), et l'assiette de l'Ircantec des années rétablies (droit/acquerir.py) ; leurs jumeaux JavaScript ; son fait entrera à l'étape `coordonner_les_affiliations` |
| `depart_de_chaque_regime` | au départ déclaré, à l'ouverture du régime, ou à la sortie de l'armée | `limite_age_contractuels`, `liquidation_regime_par_regime` | departs (droit/departs.py), que l'échéancier et le scénario 1 lisent ; son jumeau JavaScript ; son fait entrera à l'étape `echeancier` |
| `exceptions_a_la_limite_d_age` | demandées et accordées autant que le départ saisi le demande | `limite_age_banque_de_france`, `limite_age_chemins_fer_secondaires`, `limite_age_contractuels`, `limite_age_fonction_publique`, `limite_age_ieg`, `limite_age_militaires`, `limite_age_mines`, `limite_age_opera`, `limite_age_ouvriers_etat`, `limite_age_seita`, `limite_age_sncf_ratp`, `maintien_en_fonctions_jusqu_a_70_ans`, `prolongation_activite_carriere_incomplete`, `prolongation_activite_categorie_active` | radiation (droit/limite_age.py), que les départs, l'échéancier et le scénario 1 lisent ; son jumeau JavaScript ; son fait entrera à l'étape `echeancier` |
| `pension_d_invalidite_de_la_periode` | depuis le 1er janvier de la première année de la période d'invalidité finale | `pension_d_invalidite_substituee` | Carriere.pension_d_invalidite (carriere.py), et son jumeau JavaScript ; son fait entrera à l'étape `ouvrir_le_droit` |
| `categorie_de_la_pension_d_invalidite` | la première à qui travaille à l'âge de la substitution, la deuxième sinon | `pension_d_invalidite_substituee` | categorie_de_la_pension (droit/invalidite.py), que le plancher de la pension substituée lit (droit/completer.py) ; leurs jumeaux JavaScript ; son fait entrera à l'étape `completer_tous_regimes` |
| `opposition_a_la_substitution` | opposée, la pension demandée au départ déclaré | `pension_d_invalidite_substituee` | substitution (droit/invalidite.py), et son jumeau JavaScript ; son fait entrera à l'étape `echeancier` |
| `pas_de_pension_etrangere` | aucune | `minimum_contributif_international` | pensions_a_l_ecretement (droit/etranger.py), que l'écrêtement du minimum contributif lit (droit/completer.py) ; leurs jumeaux JavaScript ; son fait entrera à l'étape `preparer_la_chronologie` |
| `pas_de_reversion_agricole` | aucune | `majoration_retraite_proportionnelle`, `pension_majoree_reference` | reversion_agricole_servie (droit/completer.py), que la pension majorée de référence lit, et les plans de revalorisation de 1997 à 2008 (majoration_retraite_proportionnelle, _points_des_conjoints, _minimum_du_veuf) ; leurs jumeaux JavaScript ; son fait entrera à l'étape `preparer_la_chronologie` |
| `pas_de_periode_assimilee` | aucune | `apprentissage`, `conge_supplementaire_naissance`, `sportifs_haut_niveau`, `stages_formation_professionnelle` | aucune étape encore : les fiches apprentissage, stages_formation_professionnelle, sportifs_haut_niveau et conge_supplementaire_naissance sont pas_encore_modelisee, et le moteur compte comme aujourd'hui. Une période déclarée (chronologie.avec_periodes_assimilees, et son jumeau JavaScript) ou un emploi en apprentissage (l'attribut apprentissage d'un métier) prend la place de la présomption ; son fait entrera à l'étape `compter_les_durees` |
| `services_actifs_des_ieg` | 17 ans | `age_ouverture_ieg_actifs`, `bonification_services_classes_ieg`, `duree_requise_ieg`, `limite_age_ieg` | bonificationDesServicesClasses (moteur/js/droit/compter.js) et servicesClasses (moteur/js/droit/ieg.js), qui en lisent le nombre dans les fiches bonification_services_classes_ieg et age_ouverture_ieg_actifs ; son fait entrera à l'étape `preparer_la_chronologie` |
| `atelier_du_tableau_a` | seconde partie | `bonification_emplois_actifs_ratp` | anneesBonifiees (moteur/js/droit/sncf_ratp.js), qui lit dans la fiche bonification_emplois_actifs_ratp l'emploi tableau_a, sans ses parties ; son fait entrera à l'étape `preparer_la_chronologie` |
| `residence_en_france` | en France, là où finit la carrière | `residence_et_minimum_vieillesse` | foyer_et_net (moteur/js/droit/foyer.js), qui ne sert l'allocation de solidarité aux personnes âgées qu'à qui réside en France, et, dans une collectivité d'outre-mer, le minimum qu'elle sert (moteur/js/droit/outre_mer.js, collectiviteDeResidence) ; son fait entrera à l'étape `preparer_la_chronologie` |

**Le relevé des droits** (§ 7.2 et 7.6) : pour chaque demande, quatre étapes le construisent, une par module dans `moteur/js/droit/`, chacune écrivant la donnée que son schéma décrit (`data/reference/etapes/`) ; la liquidation du scénario 1 ne lit que lui. Les relevés des 13 cas types, à chacune de leurs générations — 91 relevés —, comptent 23 089 lignes, dont 782 citent la fiche qui les écrit (3 %) et 14 sa version.

| Étape | Module | Ce qu'elle écrit | Fiches qui disent l'appliquer |
|---|---|---|---|
| `preparer_la_chronologie` | `droit/preparer.js` | la chronologie, présomptions posées (contrat C.1) | `affiliation_a_dix_huit_ans_sncf_ratp`, `conjoint_collaborateur_independants`, `limite_age_banque_de_france`, `limite_age_chemins_fer_secondaires`, `limite_age_contractuels`, `limite_age_fonction_publique`, `limite_age_ieg`, `limite_age_militaires`, `limite_age_mines`, `limite_age_opera`, `limite_age_ouvriers_etat`, `limite_age_seita`, `limite_age_sncf_ratp`, `maintien_en_fonctions_jusqu_a_70_ans`, `maintiens_en_fonctions_de_certains_corps`, `plafond_limite_age_fonction_publique`, `prolongation_activite_carriere_incomplete`, `prolongation_activite_categorie_active`, `recul_limite_age_enfants` |
| `coordonner_les_affiliations` | `droit/coordonner.js` | les régimes qui reçoivent chaque ligne, les rétablissements, les groupes | `cci_paris_transfert_2006`, `cci_roubaix_transfert_1998`, `chomage_apres_un_regime_special`, `compagnie_generale_eaux_transfert_1991`, `coordination_des_regimes_speciaux`, `credit_foncier_transfert_1989`, `crfm_mayotte_pension_unique`, `crfom_regime_du_decret_1950`, `disponibilite_pour_elever_un_enfant`, `droit_a_pension_canssm_personnel`, `elus_locaux_affiliation`, `elus_nouvelle_caledonie_cafat`, `interpenetration_fonction_publique`, `liquidation_unique_regimes_alignes`, `maintien_affiliation_crpcen_ieg`, `parlement_europeen_affiliation`, `rafp_beneficiaires`, `ravgdt_duree_d_assurance`, `regies_ferroviaires_pensions_en_extinction`, `retablissement_fonction_publique`, `service_national_regimes_speciaux`, `totalisation_des_periodes_etrangeres`, `un_statut_par_annee` |
| `compter_les_durees` | `droit/compter.js` | les trimestres de chaque compte, par régime et par année ; ceux des enfants | `accident_du_travail_periodes_assimilees`, `apprentissage`, `assurance_volontaire_indemnite_de_soins_aux_tuberculeux`, `bonification_cinquieme_icna`, `bonification_cinquieme_militaires`, `bonification_cinquieme_police_penitentiaire`, `bonification_cinquieme_sapeurs_pompiers`, `bonification_cinquieme_surveillance_penitentiaire`, `bonification_conduite_sncf`, `bonification_emplois_actifs_ratp`, `bonification_service_national_ieg`, `bonification_services_classes_ieg`, `bonifications_campagne_services_aeriens`, `cci_paris_enfants`, `cnavpl_majoration_duree_assurance`, `cnbf_majoration_duree_assurance`, `conge_supplementaire_naissance`, `crpn_annees_sans_vol`, `cultes_alsace_moselle_services`, `enfants_banque_de_france`, `enfants_comedie_francaise`, `enfants_crpcen`, `enfants_fonction_publique`, `enfants_ieg`, `enfants_mayotte`, `enfants_ratp`, `enfants_sncf`, `fin_indemnisation_chomage`, `majoration_duree_assurance_enfants`, `majoration_duree_elus_locaux`, `majoration_duree_hospitaliers_actifs`, `majoration_duree_sapeurs_pompiers_volontaires`, `mayotte_trimestres_1987_2002`, `priorite_majorations_enfants`, `rachat_des_periodes_d_indemnite_de_soins_aux_tuberculeux`, `rachat_des_periodes_non_salariees_hors_de_france`, `rachat_des_periodes_salariees_hors_de_france`, `service_civique`, `services_et_duree_fonction_publique`, `sportifs_haut_niveau`, `stages_formation_professionnelle`, `trimestres_au_revenu`, `validation_des_periodes_d_indemnite_de_soins_aux_tuberculeux`, `volontariat_civil_et_international` |
| `acquerir_les_droits` | `droit/acquerir.js` | les points et les cotisations, la durée plafonnée, les points gratuits | `agirc_arrco_valeur_achat`, `assiette_minimale_agricole`, `assiette_minimale_independants`, `assiette_rco_independants`, `assurance_volontaire_categories`, `assurance_volontaire_continuee`, `assurance_volontaire_non_salaries_hors_de_france`, `assurance_volontaire_parent_charge_de_famille`, `assurance_volontaire_parent_charge_de_famille_assiette`, `assurance_volontaire_salaries_hors_de_france`, `assurance_volontaire_tierce_personne`, `assurance_volontaire_volontaires_de_solidarite_internationale`, `asv_autres_professions_de_sante`, `asv_medecins_ajustement`, `asv_medecins_points`, `cafat_valeurs_du_point`, `carmf_points_d_invalidite`, `carpimko_assiette_2026`, `cavom_assiette_2016`, `cavp_capitalisation`, `chomage_retraite_complementaire`, `cipav_seconde_tranche`, `cnavpl_points_d_accouchement`, `cnavpl_points_d_incapacite`, `cnbf_cotisation_forfaitaire`, `cnbf_cotisation_proportionnelle`, `cnbf_droits_de_plaidoirie`, `cotisation_agricole_de_1952`, `cotisation_chemins_fer_secondaires`, `cotisation_par_classes_liberales`, `cotisation_rco_agricole_2026`, `cotisation_vieillesse_agricole_avant_2003`, `cprn_section_b_classes`, `crpn_cotisation`, `cultes_retraite_complementaire`, `cultes_retraite_complementaire_taux_specifiques`, `cultes_salaire_annuel_moyen`, `droits_apres_la_premiere_pension`, `exoneration_independants_outre_mer`, `financement_chomage_complementaire`, `garantie_minimale_points_agirc`, `igrante_points`, `ipacte_points`, `ircantec_limite_de_l_assiette`, `ircantec_valeurs_point`, `ircec_points_de_l_annee`, `micro_social_abattement`, `organic_conjoints_de_commercants`, `periodes_assimilees_mines`, `plafond_partage_entre_employeurs`, `points_agricoles_au_revenu_cadastral`, `points_au_prorata_des_cotisations`, `points_invalidite_independants`, `raap_seuil_d_affiliation`, `rachat_des_periodes_de_tierce_personne`, `rafp_assiette_plafond`, `rafp_compte_epargne_temps`, `rafp_cotisation_volontaire_outre_mer`, `rafp_gipa_hors_plafond`, `ravgdt_allocation_viagere`, `rci_seuil_premiere_tranche`, `rco_points_gratuits`, `rco_points_gratuits_66`, `retraite_proportionnelle_msa`, `services_passes_cadres_1974`, `services_passes_generalisation_1973`, `services_passes_outre_mer`, `services_passes_unirs`, `taux_complementaires_des_maitres_du_prive`, `taux_des_entreprises_agirc_arrco` |

**La liquidation** (§ 7.3, 7.4 et 7.7) : `liquider(demande, état, contexte)`, une fonction pure (`moteur/js/droit/liquidation.js`), enchaîne l'acquisition et trois étapes, et mesure par des liquidations d'essai ce qu'apporte chaque avantage. L'échéancier (`moteur/js/echeancier.js`) l'appelle au départ, applique à l'échéance les deux étapes qui ne liquident rien, et inscrit tout à son journal (`journal.js`) ; le pilote (`pilote.js`) date les départs des cas types sans rien liquider. Les 1076 témoins font chacun de 1 à 12 appels de `liquider`, liquidations d'essai comprises, et au plus 8 par départ ; aucun ne dépasse les 6 par départ que le nombre déclaré accorde (§ 7.8).

| Étape | Module | Ce qu'elle écrit | Fiches qui disent l'appliquer |
|---|---|---|---|
| `ouvrir_le_droit` | `droit/ouvrir.js` | l'âge d'ouverture et son motif, la durée requise, les trimestres cotisés | `age_annulation_decote`, `age_legal_par_generation`, `age_minore_icna`, `age_ouverture_banque_de_france_actifs`, `age_ouverture_ieg_actifs`, `age_ouverture_sncf_ratp`, `carriere_longue`, `carriere_longue_reputes_cotises_autres`, `carriere_longue_sauvegarde_de_2023`, `cci_paris_departs_anticipes`, `cci_paris_droit_a_pension`, `cnbf_date_d_effet`, `crpn_ouverture_du_droit`, `depart_anticipe_parents_ieg`, `depart_anticipe_parents_ratp`, `depart_anticipe_parents_sncf`, `depart_anticipe_parents_trois_enfants`, `duree_requise_ieg`, `duree_requise_par_generation`, `duree_requise_sncf_ratp`, `inaptitude_au_travail`, `marins_ouverture_cinquante_ans`, `ortf_position_speciale_1974`, `ouverture_chemins_fer_secondaires`, `ouverture_pension_militaire`, `pension_a_la_limite_d_age`, `retraite_anticipee_handicap`, `retraite_anticipee_handicap_regimes_speciaux`, `services_des_emplois_classes` |
| `liquider_chaque_regime` | `droit/liquider.js` | la pension de chaque régime et sa formule, les régimes qui portent les minima | `abattement_nrco`, `age_reference_decote_ieg`, `age_reference_decote_sncf_ratp`, `age_surcote_sncf_ratp`, `agirc_arrco_taux_plein_outre_mer`, `agirc_arrco_valeur_service`, `asv_auxiliaires_medicaux_coefficients_d_age`, `asv_auxiliaires_medicaux_valeur_de_service`, `asv_chirurgiens_dentistes_valeur_de_service`, `asv_directeurs_laboratoire_valeur_de_service`, `asv_medecins_valeur_de_service`, `asv_sages_femmes_valeur_de_service`, `atc_icna_allocation`, `atc_icna_complement_individuel`, `cafat_pension_de_base`, `carcdsf_minoration_age_seul`, `carmf_asv_minoration_enfants`, `carpimko_ages_2015`, `carpv_minoration_age_seul`, `cavamac_minoration_age_seul`, `cavec_minoration_age_seul`, `cavom_ages_minoration`, `cavp_capitalisation_rente`, `cavp_minoration_deux_pentes`, `cavp_valeur_par_generation`, `cci_paris_calcul_de_la_pension`, `cese_pension_des_membres`, `clr_nouvelle_caledonie_pension_des_fonctionnaires`, `cnavpl_allocation_avant_2004`, `cnavpl_montant_allocation`, `cnavpl_valeur_service`, `cnbf_decote`, `cnbf_pension_de_base`, `cnbf_surcote`, `coefficient_anticipation_ircantec`, `coefficients_anticipation_agirc_1947`, `coefficients_anticipation_agirc_arrco`, `coefficients_anticipation_unirs`, `cprn_ages_decote_enfants`, `cps_polynesie_pension_de_tranche_b`, `cps_polynesie_pension_des_salaries`, `crpn_bonification_enfants`, `crpn_majoration_temporaire`, `crpn_pension_des_navigants`, `crpn_talon`, `cultes_alsace_moselle_pension`, `cultes_alsace_moselle_reversion`, `cultes_fractions_de_pension`, `decompte_des_services_fonction_publique`, `decompte_des_services_regimes_speciaux`, `decote_avant_1983`, `decote_banque_de_france`, `decote_crpn`, `decote_des_militaires`, `decote_opera_de_paris`, `decote_regime_general`, `decote_regimes_speciaux`, `deputes_pension_des_anciens_deputes`, `dernier_salaire_regimes_speciaux`, `dernier_traitement_fonction_publique`, `enfants_chemins_fer_secondaires`, `entrepreneurs_du_batiment_complementaire`, `exemptions_de_decote_ieg`, `exemptions_de_decote_regimes_speciaux`, `indemnite_de_feu_sapeurs_pompiers`, `indemnite_speciale_qualification_icna`, `indemnite_sujetions_speciales_police`, `majoration_apres_age_crpcen`, `majoration_duree_apres_65_ans`, `majoration_forfaitaire_reversion`, `marins_salaire_de_reference`, `mayotte_pension_de_base`, `minimum_garanti_banque_de_france`, `minimum_garanti_comedie_francaise`, `minimum_garanti_opera_de_paris`, `minimum_garanti_ratp`, `minoration_ircec_avant_2014`, `minoration_racl_2014_2024`, `pension_chemins_fer_secondaires`, `pension_maximale_regime_general`, `pension_non_salaries_agricoles_2026`, `pension_proratisee`, `points_avant_1973_independants`, `prime_speciale_sujetion_aides_soignants`, `rafp_garantie_outre_mer`, `rafp_majoration_capital`, `ravgdt_age_et_reduction`, `ravgdt_rente_ou_capital`, `ravgdt_reversion`, `retraite_forfaitaire_du_conjoint_agricole`, `retraite_pour_invalidite_fonction_publique`, `retrep_avantages_temporaires`, `revenu_annuel_moyen_independants`, `reversion`, `reversion_agirc_arrco`, `reversion_asv_medecins`, `reversion_carcdsf`, `reversion_carmf`, `reversion_cavamac`, `reversion_cci_paris`, `reversion_cese`, `reversion_chemins_fer_secondaires`, `reversion_cnavpl`, `reversion_crpcen`, `reversion_fonction_publique`, `reversion_fspoeie`, `reversion_ieg`, `reversion_ircantec`, `reversion_nrco`, `reversion_rafp`, `reversion_rci`, `reversion_sncf`, `saint_pierre_et_miquelon_pension_de_base`, `salaire_annuel_moyen`, `sam_annees_d_avant_1947`, `sam_indemnites_de_maternite`, `seconde_pension`, `senateurs_pension_des_anciens_senateurs`, `surcote_banque_de_france`, `surcote_ircantec`, `surcote_par_age_seul`, `surcote_regime_general`, `surcote_regimes_speciaux`, `surcote_sans_bonifications`, `taux_plein_a_soixante_cinq_ans`, `taux_plein_agents_non_titulaires_de_1982`, `taux_plein_anciens_combattants_prisonniers`, `taux_plein_anciens_deportes_internes`, `taux_plein_carriere_longue`, `taux_plein_chomeurs_de_1982`, `taux_plein_et_proratisation`, `taux_plein_meres_de_famille_ouvrieres`, `taux_plein_travailleurs_manuels`, `wallis_et_futuna_pension_des_salaries` |
| `completer_tous_regimes` | `droit/completer.js` | les minima, la surcote parentale, la majoration pour enfants | `assiette_minimale_ieg`, `cafat_minimum_de_pension`, `capital_unique_cavamac`, `clr_nouvelle_caledonie_minimum_de_pension`, `complement_differentiel_rco`, `ircantec_majoration_enfants`, `majoration_conjoint_a_charge`, `majoration_dix_pour_cent`, `majoration_enfants_a_charge_agirc_arrco`, `majoration_enfants_agirc_arrco`, `majoration_enfants_debut`, `majoration_enfants_plafond_crpcen`, `majoration_enfants_plafond_fonction_publique`, `majoration_enfants_plafond_regimes_speciaux`, `majoration_retraite_proportionnelle`, `marins_bonification_enfants`, `minimum_contributif`, `minimum_contributif_international`, `minimum_garanti`, `minimum_pension_chemins_fer_secondaires`, `minimum_pension_ieg`, `minimum_pension_sncf`, `organic_conjoints_prestations`, `pension_majoree_reference`, `sections_liberales_majoration_enfants`, `surcote_parentale`, `versement_forfaitaire_unique`, `versement_unique_agirc_arrco`, `versement_unique_ircantec`, `versement_unique_ircec`, `versement_unique_rci` |
| `faire_vivre` | `revalorisation.js` | le coefficient de chaque pension, du départ à l'échéance | `clr_nouvelle_caledonie_minoration_des_pensions`, `clr_nouvelle_caledonie_revalorisation_des_pensions`, `majoration_exceptionnelle_2023`, `majorations_forfaitaires_1972_1982`, `relevement_des_exploitants_2023`, `revalorisation_chemins_fer_secondaires`, `revalorisation_des_pensions`, `revalorisation_regimes_speciaux` |
| `foyer_et_net` | `droit/foyer.js` | l'ASPA, ou le minimum de la collectivité d'outre-mer, au départ puis à chaque échéance | `allocation_complementaire_de_retraite_polynesie`, `allocation_speciale_personnes_agees_mayotte`, `aspa_saint_pierre_et_miquelon`, `assiette_sociale_independants`, `complement_retraite_de_solidarite_nouvelle_caledonie`, `cotisation_maladie_des_non_residents`, `cotisation_maladie_pensions_complementaires`, `cotisation_vieillesse_independants`, `cotisation_vieillesse_independants_mayotte`, `cps_polynesie_cotisation_vieillesse`, `csg_des_pensions_selon_le_revenu`, `minimum_vieillesse`, `ravgdt_cotisation`, `residence_et_minimum_vieillesse` |

**La théorie et la proposition, en univers de droit** (§ 4.8 et 8) : chaque scénario est une pile de couches posée sur le droit réel, que l'univers déclare (`data/reference/univers/`, `data/reference/couches/`, et le dossier de la proposition, `proposition/`) ; le simulateur en tire ses scénarios, et le paquet du site les porte résolus. 5 fiches de la théorie (`data/reference/regles/theorie/`) et 6 de la proposition (`proposition/data/reference/regles/proposition/`) décrivent ce que les couches ajoutent, chacune en citant son texte. Les fiches du droit réel qu'aucune couche d'un univers ne garde, ne remplace ni ne neutralise sont ses domaines sans décision (section 3).

| Scénario | Univers | Couches posées sur le droit réel | Fiches ajoutées | Fiches du droit réel sans décision |
|---|---|---|---|---|
| 1 | `actuel` | aucune : c'est l'étalon | 0 | — |
| 2 | `notionnel_retroactif` | `comptes_notionnels` | 4 | 167 sur 423 |
| 3 | `notionnel_prospectif` | `contributif_seul`, `valorisation_des_droits_acquis`, `comptes_notionnels` | 5 | 167 sur 423 |
| 4 | `notionnel_retroactif_employeur` | `comptes_notionnels`, `part_patronale` | 4 | 167 sur 423 |
| 5 | `notionnel_prospectif_employeur` | `contributif_seul`, `valorisation_des_droits_acquis`, `comptes_notionnels`, `part_patronale` | 5 | 167 sur 423 |
| 6 | `notionnel_liberal` | `comptes_notionnels`, `part_patronale`, `regime_unique`, `taux_unique`, `capitalisation_obligatoire`, `garantie_vieillesse`, `age_legal_de_la_proposition`, `transition_des_pensions_en_cours`, `fonds_des_mauvaises_annees` | 10 | 167 sur 423 |

**La réorganisation** (§ 6.5, § 11). Les registres devenus des vues de la carte : la veille. Restent des registres : la frontière contributive, l'inventaire des régimes.

**Ce qui est hors de la page Coût.** La réversion, par exemple, pèse 10,4 % de la masse des prestations en 2024 (COR) : le modèle en calcule une pour une personne (scénario 1), mais la page Coût n'en connaît que cette part publiée, qu'elle ne calcule pas.

**La feuille de route** compte 201 actions : 141 fait, 34 en cours, 22 à faire, 2 archivée, 2 abandonnée. Les closes sont dans son archive, `docs/archives/feuille_de_route.md` ; ce qui reste à faire est ailleurs, dispersé.

## 2. Ce qui ne va pas encore

**Les régimes partiels, du plus peuplé au moins peuplé**

| Régime | Retraités | Ce qui manque |
|---|---|---|
| Régime général de la Sécurité sociale (Cnav) | 14 744 736 | Les rachats de trimestres et les versements pour la retraite (fiche `rachats_et_versements`) |
| Pensions civiles et militaires de retraite (Service des retraites de l'État) | 2 018 190 | Les bonifications de SERVICE — dépaysement, campagne, services aériens — ne sont pas servies, faute de connaître le corps et le détail des services |
| Régime des salariés agricoles (MSA) | 1 678 770 | Les rachats de trimestres et les versements pour la retraite (fiche `rachats_et_versements`) |
| Régime des non-salariés agricoles (MSA) | 1 023 064 | Le barème en points de 1981 à 1989 se lit sur un revenu cadastral que le modèle n'a pas, et déduit du revenu par convention |
| Retraite complémentaire obligatoire des non-salariés agricoles | 616 621 | Les points gratuits des chefs d'exploitation pour leurs années d'avant 2003 sont servis |
| Retraite additionnelle de la fonction publique | 603 362 | Des points que le simulateur ne demande pas : ceux des jours du compte épargne-temps (fiche `rafp_compte_epargne_temps`), ceux de l'indemnité de garantie du pouvoir d'ac… |
| Régime de base des professions libérales (CNAVPL) | 460 991 | Le libéral non réglementé installé depuis 2019 relève du régime général et du RCI, celui installé avant reste à la CNAVPL et à la Cipav : le statut `liberal_non_reglemen… |
| Régime des industries électriques et gazières (CNIEG) | 136 781 | Les départs anticipés du père qui a interrompu ou réduit son activité pour chaque enfant, ce que la saisie ne demande pas (fiche `depart_anticipe_parents_ieg`) |
| Régime spécial des mines (CANSSM) | 86 133 | La complémentaire des ouvriers est routée depuis le 3 décembre 2026 : la CARCOM, « caisse de retraites complémentaires des ouvriers mineurs » (protocole du 25 avril 1960… |
| Régime des clercs et employés de notaires (CRPCEN) | 70 377 | Deux âges avant 2008 — soixante ans, ou cinquante-cinq pour l'assurée justifiant de vingt-cinq années de cotisations — et le moteur n'en porte qu'un : la fiche garde le… |
| Régime des marins (ENIM) | 62 598 | La grille de 1951, estimée de la plus proche lue par le salaire moyen : le décret de 1951 n'a pas de texte indexé. |
| Régime de base des avocats (CNBF) | 16 590 | La pension et la cotisation forfaitaires sont lues en 1978, puis depuis 2014 et 2012 |

Et 48 régimes partiels sans effectif dans l'enquête (outre-mer, sections libérales, régimes fermés…).

**Les règles approchées, absentes ou à vérifier**, avec ce que leur fiche dit de leur effet :

| Règle | État | Qui est touché |
|---|---|---|
| `bonifications_campagne_services_aeriens` | manquante | Le militaire liquidant de 2025 porte en moyenne 17,2 trimestres de ces bonifications, que le modèle omet : pour l'adjudant né en 1972 et ra… |
| `assurance_volontaire_continuee` | pas_encore_modelisee | Non portée par le modèle : l'assuré qui quitte l'assurance obligatoire et continue à cotiser n'a rien à son compte. |
| `assurance_volontaire_indemnite_de_soins_aux_tuberculeux` | pas_encore_modelisee | Non saisissable : la saisie n'a pas de période d'indemnité de soins aux tuberculeux, et « tubercul » n'a aucune occurrence dans src/ ni dan… |
| `assurance_volontaire_non_salaries_hors_de_france` | pas_encore_modelisee | Non portée par le modèle : la saisie refuse l'assurance volontaire d'une activité non salariée hors de France. |
| `assurance_volontaire_parent_charge_de_famille` | pas_encore_modelisee | Non portée par le modèle : le parent au foyer qui adhère n'a rien à son compte. |
| `assurance_volontaire_parent_charge_de_famille_assiette` | pas_encore_modelisee | Non portée par le modèle, faute de l'assurance du parent chargé de famille : l'assiette de son trimestre, 507 heures de SMIC, soit 6 094 €… |
| `assurance_volontaire_tierce_personne` | pas_encore_modelisee | Non portée par le modèle : l'aidant bénévole d'un proche invalide n'a rien à son compte. |
| `atc_icna_complement_individuel` | pas_encore_modelisee | pour le cas 6 (radié par limite d'âge en 2025 avec 156 trimestres sur 167), 5 021,38 € par an pendant treize ans, 65 277,92 € en tout, que… |
| `cavp_capitalisation` | pas_encore_modelisee | Le modèle ne porte pas ce volet : ni au scénario 1, ni au compte notionnel, qui ne reçoit que la part répartie (`hors_repartition`, comme l… |
| `cavp_capitalisation_rente` | pas_encore_modelisee | Le modèle ne porte pas ce volet : la rente que la part capitalisée achète n'est ni au scénario 1, ni au compte notionnel. |
| `credit_foncier_transfert_1989` | pas_encore_modelisee | Les anciens agents du Crédit foncier entrés avant 1989, nés avant 1929 pour les pensionnés et jusqu'aux générations des années 1960 pour le… |
| `crfm_mayotte_pension_unique` | pas_encore_modelisee | Les agents publics de Mayotte titulaires avant 2003, nés pour la plupart de 1945 à 1985 : le modèle simule leur carrière aux règles du régi… |
| `crfom_regime_du_decret_1950` | pas_encore_modelisee | Les fonctionnaires des anciens cadres de la France d'outre-mer encore en activité en 1976, nés pour la plupart de 1915 à 1945 : le modèle s… |
| `cultes_alsace_moselle_services` | pas_encore_modelisee | Le taux de la pension de chaque ministre des cultes d'Alsace-Moselle : chaque année entière de service en plus ajoute 1/60 de ses émolument… |
| `elus_nouvelle_caledonie_cafat` | pas_encore_modelisee | Les élus calédoniens qui n'ont pas d'autre activité : le modèle ne simule pas leurs mandats, quand ils valent des points de la CAFAT depuis… |
| `entrepreneurs_du_batiment_complementaire` | pas_encore_modelisee | Les entrepreneurs du bâtiment affiliés avant 1998 et leurs conjoints survivants : une pension complémentaire en points, versée depuis 2023… |
| `inaptitude_invalidite_penibilite_amiante` | pas_encore_modelisee | Assurés concernés déclarés non ouverts ou décotés à tort. |
| `maintiens_en_fonctions_de_certains_corps` | pas_encore_modelisee | Les membres de ces corps, que le simulateur ne distingue pas : il les simule comme tout fonctionnaire de l'État, sans limite d'âge. |
| `majoration_duree_elus_locaux` | pas_encore_modelisee | Les anciens et actuels élus exécutifs locaux — maires, adjoints, présidents et vice-présidents de départements, de régions et d'intercommun… |
| `majoration_duree_sapeurs_pompiers_volontaires` | pas_encore_modelisee | Tout assuré qui a été sapeur-pompier volontaire au moins dix ans et liquide depuis le 1er juillet 2026 : un à trois trimestres de durée d'a… |
| `ortf_position_speciale_1974` | pas_encore_modelisee | Les agents de l'Office nés en 1919 ou avant, mis en position spéciale de 1975 à leur limite d'âge, et leurs conjoints survivants : quelques… |
| `parlement_europeen_affiliation` | pas_encore_modelisee | Les représentants français au Parlement européen de 1979 à 2009 qui n'étaient pas parlementaires nationaux : leurs années de mandat ouvrent… |
| `rachat_des_periodes_d_indemnite_de_soins_aux_tuberculeux` | pas_encore_modelisee | Non saisissable : la saisie n'a pas de période d'indemnité de soins aux tuberculeux, et « tubercul » n'a aucune occurrence dans src/ ni dan… |
| `rachat_des_periodes_de_tierce_personne` | pas_encore_modelisee | Non saisissable dans le simulateur, comme tous les rachats (fiche rachats_et_versements). |
| `rachat_des_periodes_non_salariees_hors_de_france` | pas_encore_modelisee | Non saisissable dans le simulateur, comme tous les rachats (fiche rachats_et_versements). |
| `rachat_des_periodes_salariees_hors_de_france` | pas_encore_modelisee | Non saisissable dans le simulateur, comme tous les rachats (fiche rachats_et_versements). |
| `rachats_et_versements` | pas_encore_modelisee | Non saisissables dans le simulateur. |
| `rafp_compte_epargne_temps` | pas_encore_modelisee | Les fonctionnaires qui ont versé des jours de compte épargne-temps au RAFP ont des points que le modèle ne compte pas : quinze jours en cat… |
| `rafp_cotisation_volontaire_outre_mer` | pas_encore_modelisee | Les agents de l'État affectés depuis avril 2024 à Wallis-et-Futuna, en Polynésie, à Saint-Pierre-et-Miquelon ou en Nouvelle-Calédonie, qui… |
| `rafp_garantie_outre_mer` | pas_encore_modelisee | Les agents de l'État partis depuis 2024 qui vivent à Wallis-et-Futuna, en Polynésie, à Saint-Pierre-et-Miquelon ou en Nouvelle-Calédonie :… |
| `rafp_gipa_hors_plafond` | pas_encore_modelisee | Les fonctionnaires qui ont touché la GIPA ont, pour la part qui dépasse le plafond de leurs primes, des points RAFP que le modèle ne compte… |
| `rco_points_gratuits_66` | pas_encore_modelisee | Les conjoints, aides familiaux et collaborateurs d'exploitation d'avant 2011 — près de 450 000 retraités en 2017, sept sur dix des femmes —… |
| `regies_ferroviaires_pensions_en_extinction` | pas_encore_modelisee | Les anciens agents des chemins de fer d'outre-mer et d'Afrique du Nord, nés pour la plupart avant 1940 : le modèle ne simule pas leurs serv… |
| `service_civique` | pas_encore_modelisee | Tout assuré qui a accompli un service civique en France depuis le 14 mai 2010 : un contrat de six à douze mois valide aujourd'hui autant de… |
| `validation_des_periodes_d_indemnite_de_soins_aux_tuberculeux` | pas_encore_modelisee | Non saisissable : la saisie n'a pas de période d'indemnité de soins aux tuberculeux, et « tubercul » n'a aucune occurrence dans src/ ni dan… |
| `volontariat_civil_et_international` | pas_encore_modelisee | Tout assuré qui a accompli un volontariat civil, depuis le 15 mars 2000, ou un volontariat international en entreprise ou en administration… |
| `cultes_retraite_complementaire_taux_specifiques` | a_verifier | Le ministre dont la collectivité applique un taux spécifique cotise de 11 à 113 % de plus qu'au taux de base, et le modèle ne lui compte qu… |
| `fin_de_la_suspension_2028` | a_verifier | Tout changement de calendrier touche les générations 1965 et suivantes. |
| `abattement_nrco` | approchee | Les commerçants partis avant le taux plein de 2004 à 2012. |
| `abattement_rci` | approchee | Toute retraite du RCI liquidée avant le taux plein du régime de base. |
| `accident_du_travail_periodes_assimilees` | approchee | Carrières coupées d'un accident du travail ou d'une maladie professionnelle. |
| `affiliation_a_dix_huit_ans_sncf_ratp` | approchee | Jusqu'au 27 décembre 2026, le modèle affiliait ces agents au régime spécial dès leur admission. |
| `age_minore_icna` | approchee | L'ancien ICNA, sédentaire à sa radiation avant septembre 2023, n'a pas l'âge minoré |
| `age_ouverture_banque_de_france_actifs` | approchee | L'agent qui déclare un emploi de ces catégories liquide sa pension de la Banque dès son départ, cinq ans avant les autres : né en janvier 1… |
| `age_ouverture_ieg_actifs` | approchee | L'agent de bureau, et celui qui a moins de quinze ans de services actifs, ouvraient au modèle leur droit à l'âge de qui en a dix-sept. |
| `age_ouverture_sncf_ratp` | approchee | Le modèle ouvrait à cinquante ans ou un peu plus le droit de tout agent des deux entreprises, quels que fussent son emploi et ses années de… |
| `age_reference_decote_ieg` | approchee | La fiche portait l'âge d'ouverture majoré de CINQ ans — 63,75 ans pour les liquidations de 2025-2026, 64 ans ensuite —, règle d'avant la ré… |
| `age_reference_decote_sncf_ratp` | approchee | Les deux fiches faisaient monter l'âge de référence avec l'âge d'ouverture, cinq ans au-dessus : 57,25 ans pour les liquidations de 2025, j… |
| `age_surcote_sncf_ratp` | approchee | Le modèle comptait la surcote depuis l'âge d'ouverture de la fiche — cinquante-quatre ans pour un agent de conduite né en 1980. |
| `agirc_arrco_taux_plein_outre_mer` | approchee | Les salariés de Nouvelle-Calédonie et de Saint-Pierre-et-Miquelon partis avant l'âge du taux plein de métropole sans la durée de métropole. |
| `agirc_arrco_valeur_achat` | approchee | Toute carrière qui cotise à l'Agirc-Arrco après 2026 : ses points de ces années coûtent le salaire moyen et non les prix, environ 0,7 % de… |
| `agirc_arrco_valeur_service` | approchee | Tout départ antérieur au relèvement de son année : la complémentaire baisse de 4,87 % pour un départ de janvier à octobre 2022, de 4,67 % a… |
| `allocation_complementaire_de_retraite_polynesie` | approchee | Les retraités de Polynésie à petite pension : 712,30 € par mois au plus en 2026 pour une personne seule, au lieu des 1 043,59 € de l'alloca… |
| `allocation_speciale_personnes_agees_mayotte` | approchee | Les retraités de Mayotte à petite pension : 684,68 € par mois au plus en 2026 pour une personne seule, au lieu des 1 043,59 € de l'allocati… |
| `apprentissage` | approchee | Les apprentis depuis 2014 : 878 871 contrats commencés en 2024 (DARES). |
| `aspa_saint_pierre_et_miquelon` | approchee | Les retraités de Saint-Pierre-et-Miquelon à petite pension : 1 385,22 € par mois au plus en 2026 pour une personne seule, au lieu des 1 043… |
| `assiette_minimale_agricole` | approchee | Les chefs d'exploitation aux revenus faibles, et, à la complémentaire, tous les chefs qui cotisent depuis 2017. |
| `assiette_minimale_ieg` | approchee | Les plus bas salaires de la branche : au 1er janvier 2026, 4 655 pensions de vieillesse sur 136 001 et 5 134 réversions sur 38 310 (CNIEG). |
| `assiette_minimale_independants` | approchee | Un indépendant à 3 000 € validait un trimestre au lieu de trois et n'avait ni le salaire ni les points du minimum. |
| `assiette_rco_independants` | approchee | Les artisans de 1979 à 2012 et les commerçants de 2004 à 2012. |
| `assiette_sociale_independants` | approchee | Les indépendants non agricoles, pour leurs revenus depuis 2025 : rien sur leurs droits, que la caisse calcule sur l'assiette que la carrièr… |
| `assurance_volontaire_categories` | approchee | Le salaire forfaitaire de chaque catégorie, porté au compte du régime général. |
| `assurance_volontaire_salaries_hors_de_france` | approchee | Le public et le délai de la demande des salariés hors de France |
| `assurance_volontaire_volontaires_de_solidarite_internationale` | approchee | Non portée par le modèle : le volontaire affilié par son association n'a rien à son compte au titre de sa mission |
| `asv_autres_professions_de_sante` | approchee | Un infirmier né en 1960, au salaire moyen de 25 à 65 ans : ses PCV valent 1 642 € par an, un dixième de sa pension, qui les ignorait |
| `asv_auxiliaires_medicaux_valeur_de_service` | approchee | Infirmière née en janvier 1955, conventionnée de 25 à 67 ans, partie en 2022 : le modèle servait 1 563,08 € par an (1 132,78 points × 1,379… |
| `asv_chirurgiens_dentistes_valeur_de_service` | approchee | Chirurgien-dentiste né en janvier 1935, conventionné de 1978 à 1999 : le modèle servait 4 152,83 € (220 points × 18,88 €), le texte 7 329,7… |
| `asv_directeurs_laboratoire_valeur_de_service` | approchee | Directeur de laboratoire né en janvier 1945, conventionné de 1982 à 2009, parti en 2010 : le modèle servait 2 267,19 € (7 372,89 points × 0… |
| `asv_medecins_ajustement` | approchee | La fiche servait 36 points à tout médecin, soit jusqu'à 7,75 points de trop sous 70 000 €. |
| `asv_medecins_points` | approchee | Les médecins libéraux conventionnés : près du tiers de la pension d'un médecin de secteur 1 |
| `asv_medecins_valeur_de_service` | approchee | Médecin né en janvier 1943, 981,2 points dont 54 depuis 2006, parti en 2008 à 15 257,66 € par an : le modèle lui servait 19 411,88 € en 202… |
| `asv_sages_femmes_valeur_de_service` | approchee | Sage-femme née en janvier 1950, 558 points, partie en 2015 à 3 403,80 € par an : le modèle lui servait 4 020,04 € en 2026, le texte 3 403,8… |
| `atc_icna_allocation` | approchee | 1 166 allocataires au 31 décembre 2024 (rapport de la caisse) |
| `baremes_cnbf` | approchee | Tout avocat. |
| `bonification_cinquieme_icna` | approchee | L'ICNA : un cinquième de ses années de services dans le corps, vingt trimestres au plus, sans condition de durée |
| `bonification_cinquieme_militaires` | approchee | Le militaire qui réunit dix-sept ans de services, quinze avant juillet 2011 : vingt trimestres à qui en a servi vingt-cinq, soit un cinquiè… |
| `bonification_cinquieme_police_penitentiaire` | approchee | Le policier qui réunit la durée de l'âge minoré, ou qui part à sa limite d'âge : vingt trimestres de services à qui en a servi vingt-cinq,… |
| `bonification_cinquieme_sapeurs_pompiers` | approchee | Le sapeur-pompier professionnel qui réunit ses durées : vingt trimestres à qui a servi vingt-cinq ans en cette qualité, sous le maximum de… |
| `bonification_cinquieme_surveillance_penitentiaire` | approchee | Le surveillant de prison qui prend sa retraite dans son corps depuis 1996 : né en juin 1950, entré à vingt-cinq ans et parti à cinquante an… |
| `bonification_conduite_sncf` | approchee | Le conducteur né en janvier 1970, entré à la SNCF en 1995, au salaire moyen : parti en janvier 2026, à cinquante-six ans, ses 124 trimestre… |
| `bonification_emplois_actifs_ratp` | approchee | Le conducteur de bus ou de métro né en janvier 1970, entré à la RATP en 1995, au salaire moyen : parti en janvier 2026, à cinquante-six ans… |
| `bonification_service_national_ieg` | approchee | L'agent recruté avant 2009 et appelé, qui n'a pas la durée maximale : un trimestre de plus à sa pension le plus souvent. |
| `bonification_services_classes_ieg` | approchee | L'agent recruté avant 2009 qui n'a pas la durée maximale : onze trimestres de plus à sa pension sans déclaration, un par année et demie de… |
| `cafat_minimum_de_pension` | approchee | Les pensions courtes ou de bas salaire prises avant 2007 : cinq années de salariat en ouvraient 264,72 € par mois en 2006, quand les points… |
| `cafat_pension_de_base` | approchee | Les salariés de Nouvelle-Calédonie : leur pension est simulée en points au bon âge de liquidation, avec l'anticipation depuis 2009, et dès… |
| `cafat_valeurs_du_point` | approchee | La pension de la CAFAT de qui a cotisé avant 2026. |
| `capital_unique_cavamac` | approchee | Le modèle servait la pension de la CAVAMAC quel qu'en soit le nombre de points. |
| `carcdsf_minoration_age_seul` | approchee | La fiche lisait 62 et 67 ans et la décote du régime de base, que la durée annule : un dentiste parti à 64 ans avec sa durée ne perdait rien… |
| `carmf_asv_minoration_enfants` | approchee | De 2000 à 2016, la fiche disait l'âge seul sans que le moteur le lise : un médecin parti à 64 ans avec sa durée n'était pas minoré. |
| `carmf_points_d_invalidite` | approchee | Les médecins libéraux invalides, ou malades plus de six mois, avant leur départ. |
| `carpimko_ages_2015` | approchee | La fiche lisait 67 ans dès la génération 1955 |
| `carpimko_assiette_2026` | approchee | La fiche retranchait un demi-plafond de tout revenu et reconduisait le rendement de 2025, 7,36 % : un tiers de points de trop au-dessus d'u… |
| `carpv_minoration_age_seul` | approchee | La fiche écrivait la règle d'âge en laissant sa durée requise vide |
| `cavamac_minoration_age_seul` | approchee | La fiche opposait la décote du régime de base, que la durée annule : un agent général parti à l'âge légal avec sa durée ne perdait rien de… |
| `cavec_minoration_age_seul` | approchee | La note de la fiche disait la règle, mais la période laissait la durée annuler la minoration, et lisait avant 2008 les âges du régime génér… |
| `cavom_ages_minoration` | approchee | La fiche lisait les tables du régime général et la décote du régime de base, que la durée annule : un officier ministériel parti à l'âge lé… |
| `cavp_minoration_deux_pentes` | approchee | La fiche lisait la décote du régime de base, que la durée annule : un pharmacien parti à 64 ans avec sa durée ne perdait rien de sa complém… |
| `cavp_valeur_par_generation` | approchee | Jusqu'au 2 décembre 2026, le modèle servait à toutes les générations la valeur des nés depuis 1956 (rendement de 4,66 % calé sur 320,75 €,… |
| `cci_paris_calcul_de_la_pension` | approchee | Depuis le 4 décembre 2026, l'agent de la chambre (statut agent_cci_paris) a la pension du régime spécial pour une date d'effet d'avant 2006 |
| `cci_paris_departs_anticipes` | approchee | Depuis le 4 décembre 2026, l'agent de la chambre part dès cinquante-sept ans depuis le 1er juillet 1998, et la mère de trois enfants à tout… |
| `cci_paris_droit_a_pension` | approchee | Depuis le 4 décembre 2026, l'agent de la chambre (statut agent_cci_paris) a la pension du régime spécial pour une date d'effet d'avant 2006 |
| `cci_paris_enfants` | approchee | Depuis le 4 décembre 2026, la mère qui relève du titre A a ses années de bonification, et l'agent du titre B n'a plus la majoration pour en… |
| `cci_paris_transfert_2006` | approchee | Les agents titulaires de la chambre partis avant 2006 touchent depuis leur pension en deux parts, une rente du régime général et ce que la… |
| `cci_roubaix_transfert_1998` | approchee | Les agents de la chambre de Roubaix recrutés avant 1967 : leurs années d'avant 1998 valent au régime général une rente forfaitaire, 62 150… |
| `cese_pension_des_membres` | approchee | Les anciens membres du CESE désignés avant le 1er septembre 2023 : leurs annuités d'avant 2014 se liquident désormais à leur pourcentage, a… |
| `chomage_apres_un_regime_special` | approchee | Tout agent public qui déclare un chômage sous son statut. |
| `chomage_retraite_complementaire` | approchee | Une année de solidarité vaut, depuis 2019, un tiers de points de moins sur la tranche 1 et les trois quarts de moins sur la tranche 2 qu'un… |
| `cipav_seconde_tranche` | approchee | Un libéral de la Cipav au-delà de trois plafonds achetait trop peu de points depuis 2024 : la fiche coupait la seconde tranche à trois. |
| `clr_nouvelle_caledonie_minimum_de_pension` | approchee | Les pensions des bas traitements et, sous le taux plein, des départs anticipés : en 2026, un fonctionnaire de trente-quatre ans de services… |
| `clr_nouvelle_caledonie_minoration_des_pensions` | approchee | Toutes les pensions que la caisse sert : 6 % de moins depuis octobre 2023, 9 % d'août 2024 à décembre 2025, 8 % en 2026 et 2027, puis de no… |
| `clr_nouvelle_caledonie_pension_des_fonctionnaires` | approchee | Les fonctionnaires de Nouvelle-Calédonie : leur pension est simulée à l'âge de la date d'effet et à 2 % par annuité, sans condition de duré… |
| `clr_nouvelle_caledonie_revalorisation_des_pensions` | approchee | Toutes les pensions de la caisse, d'autant plus que le départ est ancien : en 2026, 13 % de moins que la série du régime général pour un dé… |
| `cnavpl_allocation_avant_2004` | approchee | Tout libéral parti de 60 à 64 ans avant 2004 : le modèle le disait non ouvert à la base, qu'il n'ouvrait qu'à 65 ans, et la lui servait pou… |
| `cnavpl_majoration_duree_assurance` | approchee | La fiche les disait non portés, et le moteur ne cherchait la majoration de durée que dans les régimes en annuités : une libérale qui n'avai… |
| `cnavpl_montant_allocation` | approchee | Jusqu'au 26 décembre 2026, le modèle servait cent points par trimestre cotisé depuis 1949 à la valeur de 2004 ramenée par les prix. |
| `cnavpl_points_d_accouchement` | approchee | Le modèle ne servait aucun de ces points : une libérale avait les mêmes points avec ou sans naissance. |
| `cnavpl_points_d_incapacite` | approchee | Les libéraux invalides, ou malades plus de six mois, avant leur départ. |
| `cnavpl_valeur_service` | approchee | Le dépôt ne lisait la valeur que dans les recueils, depuis 2021, et ramenait celle de 2021 vers le passé par les prix : les pensions de bas… |
| `cnbf_cotisation_forfaitaire` | approchee | Corrigé le 2 décembre 2026. |
| `cnbf_cotisation_proportionnelle` | approchee | Corrigé le 2 décembre 2026. |
| `cnbf_droits_de_plaidoirie` | approchee | Corrigé le 2 décembre 2026. |
| `cnbf_majoration_duree_assurance` | approchee | Corrigé le 2 décembre 2026. |
| `cnbf_pension_de_base` | approchee | Corrigé le 2 décembre 2026. |
| `coefficient_anticipation_ircantec` | approchee | Toute liquidation anticipée de l'Ircantec, et des points de l'IPACTE et de l'IGRANTE qu'elle a repris. |
| `coefficients_anticipation_agirc_1947` | approchee | Le cadre dont la pension de l'Agirc prend effet avant le 1er juillet 1955 : 0,72 au lieu de 0,78 à soixante ans, 0,93 au lieu de 0,96 à soi… |
| `coefficients_anticipation_agirc_arrco` | approchee | Toute liquidation anticipée d'une complémentaire des salariés du privé : 1 % à 22 % de moins sur vingt trimestres, jusqu'à 57 % dix ans ava… |
| `coefficients_anticipation_unirs` | approchee | Le non-cadre parti avant 65 ans de 1958 à 1964 : sur ses points de l'UNIRS, 0,75 au lieu de 0,78 à 60 ans, 3,8 % de cette part |
| `compagnie_generale_eaux_transfert_1991` | approchee | L'agent de la compagnie entré avant 1991 : ses années d'avant 1991 valent une rente forfaitaire du régime général, 64 650 F au 1er janvier… |
| `complement_differentiel_rco` | approchee | Les chefs d'exploitation de dix-sept ans et demi liquidant au taux plein depuis 2015 : le moteur servait leurs points de RCO seuls |
| `complement_retraite_de_solidarite_nouvelle_caledonie` | approchee | Les retraités de la CAFAT à petite pension : 989,68 € par mois au plus après vingt-deux années d'activité en 2026, sous condition, au lieu… |
| `conge_supplementaire_naissance` | approchee | Les parents qui prennent le congé supplémentaire de naissance depuis le 1er juillet 2026 : un trimestre par cinquante-huit jours, que le mo… |
| `coordination_des_regimes_speciaux` | approchee | Tout agent parti de la SNCF ou de la RATP avant juillet 2008 à moins de quinze ans de services, ou depuis à moins d'un an, et, pour une pen… |
| `cotisation_chemins_fer_secondaires` | approchee | Le compte des scénarios 2 à 6 reçoit 7 % du salaire hors primes de 1930 à 1954, rien avant ni après |
| `cotisation_maladie_des_non_residents` | approchee | Tout retraité qui déclare résider hors de France : plus de CSG ni de CRDS ni de CASA |
| `cotisation_maladie_pensions_complementaires` | approchee | Tout salarié ou contractuel dont la pension du système actuel comprend une complémentaire : sa pension nette baisse de 1 % de cette part, s… |
| `cotisation_par_classes_liberales` | approchee | Les vétérinaires, les experts-comptables et commissaires aux comptes, et les affiliés de la Cipav jusqu'en 2022. |
| `cotisation_rco_agricole_2026` | approchee | Tous les chefs d'exploitation qui cotisent depuis 2026. |
| `cotisation_vieillesse_agricole_avant_2003` | approchee | Les chefs d'exploitation et les membres de leur famille. |
| `cotisation_vieillesse_independants` | approchee | Artisans, commerçants et libéraux non réglementés, depuis 2018 : sous le plafond, presque rien (17,75 % des deux côtés jusqu'en 2023, 0,12… |
| `cotisation_vieillesse_independants_mayotte` | approchee | L'artisane de Mayotte à 10 000 € par an cotise 585 € en 2019, au lieu de 1 775 €, et 935 € en 2024 |
| `cprn_ages_decote_enfants` | approchee | La fiche lisait les âges du régime général et laissait la durée annuler la décote : un notaire parti à l'âge légal avec sa durée ne perdait… |
| `cprn_section_b_classes` | approchee | tous les notaires libéraux : la section B fait 34,74 % de la cotisation moyenne de 30 469 € en 2023 (rapport d'activité 2023), soit 10 585… |
| `cps_polynesie_cotisation_vieillesse` | approchee | Les salariés de Polynésie française : leurs cotisations de tranche A au compte notionnel, au taux de l'année au lieu de celui de 2023 sur t… |
| `cps_polynesie_pension_de_tranche_b` | approchee | Les salariés de Polynésie française payés au-dessus du plafond de la tranche A : depuis juillet 2019, un départ à l'âge légal sans la durée… |
| `cps_polynesie_pension_des_salaries` | approchee | Les salariés de Polynésie française : la pension au plafond pour 35 années, 170 100 F par mois en janvier 2011 et 174 020 F en janvier 2020… |
| `crpn_annees_sans_vol` | approchee | Les navigants qui ont cessé de voler avant leur départ. |
| `crpn_bonification_enfants` | approchee | Les navigants parents de trois enfants : 120,15 € par mois en 2026 pour vingt-cinq annuités (1 441,80 € par an), avant la décote, que la ca… |
| `crpn_cotisation` | approchee | Les navigants en activité, sur la cotisation qui alimente leur compte : depuis le 4 décembre 2026, la fiche de régime porte le taux appelé… |
| `crpn_majoration_temporaire` | approchee | Les navigants partis sans décote avant l'âge légal, que le modèle sert sans la majoration : 801 € par mois en 2026 pour vingt-cinq annuités… |
| `crpn_ouverture_du_droit` | approchee | Depuis 2012, le moteur oppose les annuités de l'ouverture, comptées sur les services valables dans la caisse, sans les rachats (voir approx… |
| `crpn_pension_des_navigants` | approchee | Les navigants de plus de vingt-cinq annuités. |
| `crpn_talon` | approchee | Les navigants de vingt-cinq annuités et plus aux salaires modestes, que le modèle servait sous le minimum jusqu'au 4 décembre 2026 : né le… |
| `csg_des_pensions_selon_le_revenu` | approchee | Tout retraité en mode net : un foyer d'une part sous 13 048 € de revenu fiscal n'est plus prélevé |
| `cultes_alsace_moselle_pension` | approchee | Les quelque 1 400 ministres et employés des cultes rémunérés par l'État en Alsace-Moselle. |
| `cultes_alsace_moselle_reversion` | approchee | Les veuves et orphelins des pasteurs et rabbins d'Alsace-Moselle : la veuve reçoit 50 % de la pension du mari depuis 1928 (40 % avant), cha… |
| `cultes_fractions_de_pension` | approchee | Les ministres des cultes et les membres des congrégations, au scénario 1, partis à soixante-quatre ans : + 98 % nés en 1925, + 30 % en 1945… |
| `cultes_retraite_complementaire` | approchee | Ministres des cultes rémunérés, depuis 2006 : le modèle ne leur routait que la CAVIMAC. |
| `cultes_salaire_annuel_moyen` | approchee | Le salaire annuel moyen est fait du forfait de chaque année, dans les deux moteurs (`assiette_de_reference`) : le ministre déclaré à une fo… |
| `cumul_emploi_retraite_complementaire_des_independants` | approchee | L'artisan ou le commerçant qui travaille avant le taux plein : sa complémentaire, que le modèle servait entière, est suspendue avec sa base… |
| `cumul_emploi_retraite_complementaires_des_liberaux` | approchee | Le libéral qui reprend une activité libérale avant le taux plein, au-delà du plafond de la sécurité sociale : la dentiste partie avant 2015… |
| `cumul_emploi_retraite_et_retraite_progressive` | approchee | Le retraité qui travaille avant le taux plein : la salariée née en 1960, partie à 62 ans en 2022 sans la durée requise, qui reprend un empl… |
| `cumul_emploi_retraite_fonction_publique` | approchee | Le fonctionnaire retraité qui travaille avant le taux plein : payé par un employeur public, ou par tout employeur s'il est civil et parti d… |
| `cumul_emploi_retraite_ircantec` | approchee | L'agent contractuel qui reprend un emploi de contractuel public avant le taux plein : de 2004 à 2020, son allocation, que le modèle servait… |
| `cumul_emploi_retraite_marins` | approchee | Partie à cinquante-cinq ans avec 18 000 € de pension, l'assurée née en 1962 gagne 24 000 € dans l'année de ses cinquante-six ans : salariée… |
| `cumul_emploi_retraite_rco_agricole` | approchee | L'exploitant qui reprend une activité agricole non salariée : sa complémentaire, comme sa base, est servie entière, le résultat disant que… |
| `decompte_des_services_fonction_publique` | approchee | Les fonctionnaires dont l'année d'entrée et celle du départ sont entamées : la fraction qu'elles laissent fait un trimestre de plus au déco… |
| `decompte_des_services_regimes_speciaux` | approchee | Les agents dont l'année d'entrée et celle du départ sont entamées : un trimestre liquidable de plus, et un trimestre de décote de moins ou… |
| `decote_avant_1983` | approchee | Les pensions du régime général et des salariés agricoles qui prennent effet avant le 1er avril 1983, et celles des artisans et commerçants… |
| `decote_banque_de_france` | approchee | Le dépôt opposait à l'agent le barème de l'article L. |
| `decote_crpn` | approchee | Les navigants partis avant soixante ans. |
| `decote_des_militaires` | approchee | Au scénario 1, l'officier parti entre cinquante-deux ans et sa limite sans la durée a jusqu'à vingt trimestres de décote au lieu de dix au… |
| `depart_anticipe_parents_ieg` | approchee | La mère de deux enfants nés avant juillet 2008, née en juillet 1962, employée de bureau depuis juillet 1990, ouvre son droit à cinquante-ne… |
| `depart_anticipe_parents_ratp` | approchee | Le modèle ne lisait pas les enfants de l'agente. |
| `depart_anticipe_parents_sncf` | approchee | Le modèle ouvrait le droit de ces mères à l'âge des agents de conduite, de cinquante à cinquante-quatre ans. |
| `depart_anticipe_parents_trois_enfants` | approchee | La mère de trois enfants fonctionnaire qui avait quinze ans de services avant 2012 : son droit s'ouvre à la date où elle réunit les conditi… |
| `deputes_pension_des_anciens_deputes` | approchee | Les anciens députés : leur pension est simulée au droit lu |
| `dernier_salaire_regimes_speciaux` | approchee | Le départ d'un 1er janvier, et toute pension qu'un ancien agent attend. |
| `dernier_traitement_fonction_publique` | approchee | Toutes les pensions de la fonction publique prises l'année d'une hausse du point, ou la suivante, et celles d'avant 2004. |
| `disponibilite_pour_elever_un_enfant` | approchee | Le fonctionnaire qui finit sa carrière à élever un enfant. |
| `droit_a_pension_canssm_personnel` | approchee | Avant le 2 décembre 2026, le modèle n'avait pas de statut pour l'agent de la caisse. |
| `droits_apres_la_premiere_pension` | approchee | Toute personne qui travaille après sa première pension, dans le même régime ou dans un autre : le fonctionnaire de catégorie active parti à… |
| `duree_requise_ieg` | approchee | La durée suit les services actifs de l'agent. |
| `duree_requise_sncf_ratp` | approchee | Les deux fiches lisaient la table commune, suspension de 2026 comprise. |
| `elus_locaux_affiliation` | approchee | Tout élu local indemnisé : le conseiller général, régional ou municipal d'avant 1992 que le statut affilie à tort |
| `enfants_banque_de_france` | approchee | Les mères de la Banque de France : une année de services, et non deux trimestres de durée, par enfant né de 2004 à mars 2007 |
| `enfants_chemins_fer_secondaires` | approchee | Les agents, pères ou mères, de trois enfants et plus : 10 % de la pension, 5 % par enfant au-delà, dans la limite du dernier salaire d'acti… |
| `enfants_comedie_francaise` | approchee | Les mères de la Comédie-Française : une année de services, et non deux trimestres de durée, par enfant né de 2004 à juin 2008 |
| `enfants_crpcen` | approchee | Toute mère clerc ou employée de notaire : quatre trimestres au taux par enfant né avant le 1er juillet 2006 |
| `enfants_fonction_publique` | approchee | Toute mère fonctionnaire ou agente d'un régime spécial : quatre trimestres par enfant né avant 2004, en services, donc au prorata de la pen… |
| `enfants_ieg` | approchee | Toute mère agente des IEG : quatre trimestres de services par enfant né avant le 1er juillet 2008, et non avant 2004, huit pour le second d… |
| `enfants_mayotte` | approchee | Toute mère dont la caisse de Mayotte porte les enfants : la règle commande la durée d'assurance, donc le taux plein et le prorata de sa pen… |
| `enfants_ratp` | approchee | Toute mère agente de la RATP : quatre trimestres de services par enfant né avant le 1er juillet 2008, et non avant 2004 |
| `enfants_sncf` | approchee | Toute mère agente de la SNCF : deux trimestres de durée par enfant né après son recrutement, et plus aucun trimestre de services |
| `exemptions_de_decote_ieg` | approchee | L'agent de bureau né en janvier 1960, entré à vingt-quatre ans, invalide ou handicapé et parti à soixante-deux ans : quatorze trimestres de… |
| `exemptions_de_decote_regimes_speciaux` | approchee | L'agent de la Comédie-Française né en janvier 1962, entré à vingt-sept ans, invalide ou handicapé et parti à soixante-deux ans : dix-huit t… |
| `exoneration_independants_outre_mer` | approchee | Un artisan de La Réunion qui déclare 300 € en 2010 validait un trimestre sur l'assiette minimale, 200 SMIC horaires (1 772 €), portée à son… |
| `fin_indemnisation_chomage` | approchee | Les carrières qui finissent au chômage après le taux plein : jusqu'au 3 octobre 2026, le modèle servait l'allocation jusqu'au départ, si ta… |
| `financement_chomage_complementaire` | approchee | Le compte d'une année chômée descend, aux scénarios 2, 4 et 6, de la cotisation entière à ce que l'Unédic ou l'État versait : treize témoin… |
| `garantie_minimale_points_agirc` | approchee | Tout cadre payé sous le salaire charnière entre 1989 et 2018 — 1,11 plafond en 2018 —, surtout en début de carrière. |
| `igrante_points` | approchee | Les agents non titulaires de l'État et des collectivités de 1960 à 1970, et ceux qui ont validé des services antérieurs : leurs points IGRA… |
| `inaptitude_au_travail` | approchee | Les retraités partis au taux plein pour inaptitude : 1,36 million fin 2016 (DREES, EIR), et avec les ex-invalides 19 % des nouveaux retrait… |
| `indemnite_de_feu_sapeurs_pompiers` | approchee | Le sapeur-pompier professionnel : sa pension se liquide sur son traitement majoré de l'indemnité au prorata de ses années de sapeur-pompier |
| `indemnite_sujetions_speciales_police` | approchee | Le policier : sa retenue pour pension passe de 11,10 à 13,30 % de son traitement et de son indemnité |
| `ipacte_points` | approchee | Les agents contractuels de l'État et des collectivités payés au-dessus du plafond de 1949 à 1970, aujourd'hui nés avant 1950 environ : leur… |
| `ircantec_limite_de_l_assiette` | approchee | Les contractuels payés plus de 4,75 plafonds une année au moins de 1992 à 2008, soit plus de 158 061 € en 2008 : les points de cette part m… |
| `ircantec_valeurs_point` | approchee | Toute pension Ircantec qui compte des cotisations postérieures au dernier barème : elles donnent, au rendement de 7,63 %, ce qu'achèterait… |
| `ircec_points_de_l_annee` | approchee | Les complémentaires des artistes-auteurs. |
| `limite_age_banque_de_france` | approchee | Tout agent titulaire de la Banque de France, affilié au régime spécial, dont le départ saisi passe sa limite depuis le 26 juillet 2012 — so… |
| `limite_age_chemins_fer_secondaires` | approchee | Tout agent du régime dont le départ saisi passe soixante-cinq ans (soixante pour l'agent du service actif) depuis 1954 : il est admis d'off… |
| `limite_age_contractuels` | approchee | Tout agent contractuel dont le départ saisi passe soixante-sept ans (soixante-cinq avant le 1er juillet 2011, relevés de quatre mois à deux… |
| `limite_age_fonction_publique` | approchee | Tout fonctionnaire civil dont le départ saisi passe sa limite d'âge est radié des cadres à la limite reculée et prolongée par les exception… |
| `limite_age_ieg` | approchee | Tout agent des industries électriques et gazières, affilié au régime spécial, dont le départ saisi passe sa limite est mis en inactivité à… |
| `limite_age_militaires` | approchee | Tout militaire dont le départ saisi passe la limite présumée — cinquante-huit ans pour le non-officier, cinquante-neuf pour l'officier depu… |
| `limite_age_mines` | approchee | Tout mineur affilié au régime spécial dont le départ saisi passe cinquante-cinq ans, depuis le 18 janvier 1954, a passé sa limite d'âge, et… |
| `limite_age_opera` | approchee | Tout agent de l'Opéra national de Paris, affilié au régime spécial, dont le départ saisi passe soixante-cinq ans depuis le 1er juillet 2008… |
| `limite_age_ouvriers_etat` | approchee | Tout ouvrier de l'État dont le départ saisi passe sa limite — soixante-sept ans pour les générations nées depuis 1955, soixante-deux après… |
| `limite_age_seita` | approchee | Tout agent de la SEITA, affilié au régime spécial, dont le départ saisi passe soixante-cinq ans est mis à la retraite à cette limite, et sa… |
| `limite_age_sncf_ratp` | approchee | Tout agent de la SNCF ou de la RATP, affilié au régime spécial, dont le départ saisi passe soixante-cinq ans depuis 2010 — soixante-sept po… |
| `liquidation_regime_par_regime` | approchee | Tout polypensionné dont les régimes n'ouvrent pas au même âge : le fonctionnaire de catégorie active ou le militaire qui a aussi travaillé… |
| `maintien_affiliation_crpcen_ieg` | approchee | Les clercs et les agents des IEG recrutés avant le 1er septembre 2023 qui quittent le statut et y reviennent : le retour que rien ne mainti… |
| `majoration_conjoint_a_charge` | approchee | Le retraité du régime général parti avant 2011, dont le conjoint sans pension a eu soixante-cinq ans avant 2011, reçoit 609,80 € par an au… |
| `majoration_duree_apres_65_ans` | approchee | Les assurés du régime général, des salariés agricoles et des artisans et commerçants qui liquident après l'âge du taux plein sans la durée… |
| `majoration_duree_assurance_enfants` | approchee | Toute mère affiliée au régime général ou à un régime aligné : la règle commande la décote, la proratisation, la surcote parentale et le sal… |
| `majoration_duree_hospitaliers_actifs` | approchee | L'aide-soignant ou l'agent hospitalier actif : quinze trimestres pour trente-sept ans et demi de services, qui effacent la décote de qui pa… |
| `majoration_enfants_a_charge_agirc_arrco` | approchee | Le salarié du privé qui part avec un enfant de moins de dix-huit ans voit sa complémentaire majorée de 5 % par enfant, au lieu de la majora… |
| `majoration_enfants_agirc_arrco` | approchee | Parents de trois enfants salariés du privé avant 2019. |
| `majoration_enfants_debut` | approchee | Les parents de trois enfants et plus qui partent avant les seize ans du troisième, ou d'un enfant de plus : militaires, emplois classés, dé… |
| `majoration_enfants_liberaux_avocats` | approchee | Les fiches de la CNAVPL, de la CNBF et de sa complémentaire ne la portaient pas : 10 % de pension en moins pour tout parent de trois enfant… |
| `majoration_enfants_plafond_crpcen` | approchee | Le clerc de trois enfants que ses années d'après soixante-cinq ans portent à 93,75 % de son salaire : né en janvier 1930, entré en 1950 et… |
| `majoration_enfants_plafond_fonction_publique` | approchee | Les pensions du code des pensions que la majoration pour enfants porterait au-delà du traitement : sans surcote, à partir de sept enfants a… |
| `majoration_enfants_plafond_regimes_speciaux` | approchee | Les pensions que la majoration pour enfants porterait au-delà du salaire : dès trois enfants avec une forte surcote |
| `majoration_exceptionnelle_2023` | approchee | Les retraités du régime général, des indépendants, des salariés agricoles et des cultes partis avant le 1er septembre 2023 au taux plein av… |
| `majoration_retraite_proportionnelle` | approchee | Les chefs partis avant 1997, de 1997 à 2008 : une carrière complète à faible revenu partie en 1995 reçoit 2 036 € de plus en 2008. |
| `marins_bonification_enfants` | approchee | La fiche ne déclarait aucune majoration pour enfants : un marin père de deux enfants perdait 5 % de pension, de trois enfants 10 %. |
| `marins_salaire_de_reference` | approchee | Le modèle prend la catégorie de la DERNIÈRE année, rangée par le revenu, et compte les services au trimestre |
| `mayotte_pension_de_base` | approchee | Les salariés de Mayotte : leur pension est simulée au droit depuis 2003, à leur salaire moyen près pour les nés avant 1965, et à leurs trim… |
| `mayotte_trimestres_1987_2002` | approchee | Les salariés de Mayotte nés avant 1987 et partis depuis 2022 : né en 1963, salarié depuis 1993, parti à soixante-deux ans en 2025, quatorze… |
| `micro_social_abattement` | approchee | Le micro-entrepreneur saisit son chiffre d'affaires mensuel et son activité (champ « micro »), que la saisie abat avant de le donner au mod… |
| `minimum_contributif` | approchee | Petites pensions au taux plein. |
| `minimum_contributif_international` | approchee | Les petites pensions françaises des carrières internationales, au taux plein par la totalisation : le minimum de la pension proratisée se r… |
| `minimum_garanti` | approchee | Fonctionnaires à carrière courte. |
| `minimum_garanti_banque_de_france` | approchee | Jusqu'au 4 décembre 2026, le dépôt appliquait à la Banque de France la date de la fonction publique, 2011, sans la minoration ni le d. |
| `minimum_garanti_comedie_francaise` | approchee | Jusqu'au 27 décembre 2026, le modèle ne servait aucun minimum à la Comédie-Française. |
| `minimum_garanti_opera_de_paris` | approchee | Jusqu'au 27 décembre 2026, le modèle ne servait aucun minimum à l'Opéra. |
| `minimum_garanti_ratp` | approchee | Jusqu'au 27 décembre 2026, le modèle ne servait aucun minimum à la RATP. |
| `minimum_pension_chemins_fer_secondaires` | approchee | Les agents à trente ans de services (vingt-cinq en catégorie B) et petits salaires, relevés au minimum depuis le 5 décembre 2026 : un séden… |
| `minimum_pension_ieg` | approchee | Les petites pensions de la branche, sous le plafond de ressources : une courte carrière, une réversion. |
| `minimum_pension_sncf` | approchee | Les petites pensions d'ancienneté de la SNCF — l'agent à 30 % du salaire moyen parti à cinquante-cinq ans en 2010 passe de 6 461 € à 13 653… |
| `minimum_vieillesse` | approchee | Les plus petites pensions. |
| `minoration_ircec` | approchee | Tout départ anticipé d'un artiste-auteur, d'un auteur dramatique ou d'un compositeur qui n'a pas sa durée : à soixante-deux ans, 20 % de mi… |
| `minoration_ircec_avant_2014` | approchee | Tout auteur parti avant soixante-cinq ans avant 2014, carrière complète ou non : à soixante ans, 25 % de moins au RAAP et 30 % au RACD et a… |
| `minoration_racl_2014_2024` | approchee | Les auteurs et compositeurs lyriques partis avant l'âge du taux plein, de 2014 à mai 2025. |
| `organic_conjoints_de_commercants` | approchee | Les industriels et commerçants qui ont cotisé de 1973 à 2003 : la cotisation est portée, au forfait en 1973 et 1974, sans les exonérations. |
| `organic_conjoints_prestations` | approchee | Les industriels et commerçants affiliés de 1973 à 2003, mariés, et leurs conjoints survivants : une majoration de 25 à 50 % de la pension d… |
| `ouverture_chemins_fer_secondaires` | approchee | Tout agent du régime : le sédentaire part à soixante ans et non cinquante-cinq, et l'agent embauché avant octobre 1954 reste au régime jusq… |
| `ouverture_pension_militaire` | approchee | Au scénario 1, le militaire radié à la limite d'âge de son grade sans la durée de L. |
| `pension_a_la_limite_d_age` | approchee | L'agent d'un emploi classé, entré trop tard pour avoir ses dix-sept ans de services actifs et resté jusqu'à sa limite d'âge : sa pension s'… |
| `pension_chemins_fer_secondaires` | approchee | Toute pension du régime : la catégorie A perd un sixième de son taux par rapport au modèle, le salaire de référence est plus large et reval… |
| `pension_d_invalidite_substituee` | approchee | Les titulaires d'une pension d'invalidité à l'âge légal : 0,90 million de retraités partis au taux plein à ce titre fin 2016 (DREES, EIR). |
| `pension_majoree_reference` | approchee | Les petites pensions de base des chefs d'exploitation liquidées au taux plein depuis 2009 : le moteur ne servait que le calcul contributif,… |
| `pension_maximale_regime_general` | approchee | L'assuré du régime général dont la pension calculée passe la moitié du plafond — un salaire annuel moyen au-dessus du plafond de l'année, q… |
| `pension_mines` | approchee | Mineurs. |
| `pension_non_salaries_agricoles_2026` | approchee | Les chefs d'exploitation dont la pension prend effet depuis le 1er janvier 2026, et le salaire annuel moyen de leurs régimes alignés quand… |
| `pension_proratisee` | approchee | Toute pension française d'une carrière passée aussi par un État lié à la France par un accord qui compare : la pension proratisée, au taux… |
| `periodes_assimilees_mines` | approchee | Le mineur arrêté un an avant d'avoir cent vingt trimestres : quatre trimestres de plus, environ 2 % de sa pension. |
| `plafond_partage_entre_employeurs` | approchee | Ceux qui ont deux emplois salariés à la fois et dépassent le plafond en les additionnant. |
| `points_agricoles_au_revenu_cadastral` | approchee | Jusqu'au 20 novembre 2026, le moteur ne donnait aucun point aux années d'avant 1990 : il les servait par le rendement de leurs cotisations,… |
| `points_au_prorata_des_cotisations` | approchee | Les libéraux dont une année est incomplète au régime de base de la CNAVPL : le début d'activité, l'année du départ. |
| `points_avant_1973_independants` | approchee | Les artisans et commerçants en activité avant 1973, nés avant 1958 environ. |
| `priorite_majorations_enfants` | approchee | Toute mère passée par un régime spécial et par un régime aligné. |
| `prolongation_activite_carriere_incomplete` | approchee | Le fonctionnaire civil dont le départ saisi passe sa limite d'âge sans la durée du taux maximum est maintenu, depuis 2004, jusqu'à cette du… |
| `prolongation_activite_categorie_active` | approchee | Le fonctionnaire actif dont le départ saisi passe sa limite d'âge est maintenu, depuis 2010, jusqu'à la limite des sédentaires de sa généra… |
| `raap_classe_speciale` | approchee | La fiche prélevait 8 % du revenu avant 2016 — un taux qu'aucun texte ne porte — et servait donc, à un revenu moyen, quatre à six fois les p… |
| `raap_seuil_d_affiliation` | approchee | Le modèle prélevait le RAAP sur tout revenu, si petit soit-il, et en servait les points : un artiste-auteur né en 1994, au cinquième du sal… |
| `rafp_beneficiaires` | approchee | Les deux statuts d'ouvrier de l'État, que le routage affiliait au RAFP de 2005 au 28 septembre 2026 : ils n'y cotisent plus, et la rente se… |
| `rafp_majoration_capital` | approchee | Tout fonctionnaire qui touche son RAFP hors d'un âge entier, ou avant mars 2015 : jusqu'à 5,4 % de plus qu'au barème par âge entier, à 74 a… |
| `ravgdt_age_et_reduction` | approchee | Les gérants de débits de tabac qui partent avant soixante-cinq ans : le modèle leur sert l'allocation sans la réduction définitive de 6 à 2… |
| `ravgdt_allocation_viagere` | approchee | Les gérants de débits de tabac et leurs conjoints : leur allocation viagère, aux points de leurs remises de chaque année |
| `ravgdt_cotisation` | approchee | Les gérants de débits de tabac : la cotisation que le modèle prélève, au taux du décret depuis 2006 (1,555 % en 2025), à 2 % avant, sans le… |
| `ravgdt_duree_d_assurance` | approchee | Une pension prise avant 2018 après des années de débit de tabac, quand le commerce ne valide pas quatre trimestres par an : le modèle en aj… |
| `ravgdt_rente_ou_capital` | approchee | Les gérants de débits de tabac de moins de quinze ans de gestion ou de peu de remises : depuis 2006, le modèle proratise, relève à 400 poin… |
| `ravgdt_reversion` | approchee | Les conjoints et orphelins des gérants de débits de tabac : la réversion, ses seuils et son capital. |
| `recul_limite_age_enfants` | approchee | Le fonctionnaire civil dont le départ saisi passe sa limite d'âge y gagne un an par enfant de moins de vingt ans quand il l'atteint, trois… |
| `relevement_des_exploitants_2023` | approchee | Les chefs d'exploitation partis avant le 1er septembre 2023 au taux plein par l'âge ou l'inaptitude, sans la durée requise tous régimes : l… |
| `residence_et_minimum_vieillesse` | approchee | Les retraités qui vivent hors de France : 1,28 million fin 2024 (DREES, enquête annuelle auprès des caisses). |
| `retraite_anticipee_handicap` | approchee | Les assurés qui ont cotisé en situation de handicap, depuis 2015 : le modèle leur ouvre ce départ à leur âge, au taux plein, leur pension m… |
| `retraite_anticipee_handicap_regimes_speciaux` | approchee | L'agent de la Comédie-Française né en janvier 1970, handicapé depuis ses vingt ans et entré à vingt-deux : il part à cinquante-cinq ans, et… |
| `retraite_forfaitaire_du_conjoint_agricole` | approchee | Depuis le 4 décembre 2026 (action 131), les pensions prises avant le 1er janvier 1986 : le conjoint qu'un autre régime de base pensionne n'… |
| `retraite_pour_invalidite_fonction_publique` | approchee | Les fonctionnaires radiés des cadres pour invalidité, à tout âge. |
| `retraite_progressive` | approchee | Les salariés, les indépendants et, depuis 2023, les fonctionnaires, les libéraux et les avocats qui passent à temps partiel en fin de carri… |
| `retraite_proportionnelle_msa` | approchee | Les chefs d'exploitation, pour leurs années depuis 1990. |
| `retrep_avantages_temporaires` | approchee | Tous les maîtres et documentalistes du privé sous contrat qui partent aux âges des enseignants publics : ceux de l'échelle des instituteurs… |
| `revalorisation_chemins_fer_secondaires` | approchee | Une pension du régime servie de 1980 à 1992 est, au texte, 8,75 % plus haute que la série du régime général ne la fait : 3,5 points tiennen… |
| `revalorisation_regimes_speciaux` | approchee | 0,6 % de moins, depuis avril 2009, aux pensions de ces cinq régimes prises avant cette date : 7 € par mois sur 1 200. |
| `revenu_annuel_moyen_independants` | approchee | Artisans et commerçants nés de 1935 à 1952, partis avant 2026 : leur revenu moyen porte sur une à cinq meilleures années de moins que celui… |
| `reversion` | approchee | Tout conjoint, ou ex-conjoint, d'un assuré du régime général ou d'un régime aligné qui décède : 4,41 millions de bénéficiaires d'un droit d… |
| `reversion_agirc_arrco` | approchee | Tout conjoint, ou ex-conjoint marié, d'un salarié ou ancien salarié du privé qui décède. |
| `reversion_asv_medecins` | approchee | Tout conjoint, ou conjoint divorcé non remarié, d'un médecin qui décède depuis le 28 mars 1981. |
| `reversion_carcdsf` | approchee | Tout conjoint, ou ex-conjoint non remarié, d'un chirurgien-dentiste ou d'une sage-femme qui décède depuis le 11 octobre 2007. |
| `reversion_carmf` | approchee | Tout conjoint, ou conjoint divorcé non remarié, d'un médecin qui décède depuis 1981. |
| `reversion_cavamac` | approchee | Tout conjoint, ou conjoint divorcé, d'un agent général d'assurance qui décède depuis le 1er juillet 2011. |
| `reversion_cci_paris` | approchee | Tout conjoint survivant d'un agent ou ancien agent de la chambre pensionné avant 2006. |
| `reversion_cese` | approchee | Tout conjoint, ou conjoint divorcé non remarié, d'un ancien membre du CESE. |
| `reversion_chemins_fer_secondaires` | approchee | Les veuves d'agents du régime : le modèle leur sert la moitié de la pension de l'agent, sous la condition de mariage de la version, et la m… |
| `reversion_cnavpl` | approchee | Tout conjoint survivant d'un libéral dont la réversion prend effet depuis 2004. |
| `reversion_crpcen` | approchee | Tout conjoint d'un clerc ou employé de notaire : la moitié de sa pension, sans âge ni ressources, dès que le mariage remplit la condition d… |
| `reversion_fonction_publique` | approchee | Tout conjoint, ou ex-conjoint, d'un fonctionnaire de l'État ou d'un agent des collectivités qui décède. |
| `reversion_fspoeie` | approchee | Tout conjoint, ou ex-conjoint, d'un ouvrier de l'État qui décède : la moitié de sa pension, sans âge ni ressources, dès que le mariage remp… |
| `reversion_ieg` | approchee | Tout conjoint d'un agent des IEG : la moitié de sa pension, majoration pour enfants comprise, sans âge ni ressources, partagée avec les ex-… |
| `reversion_ircantec` | approchee | Tout conjoint, ou ex-conjoint, d'un agent contractuel de l'État, des collectivités ou des hôpitaux, ou d'un élu local, qui décède. |
| `reversion_nrco` | approchee | Le conjoint d'un commerçant décédé du 30 mai 2009 au 31 décembre 2012. |
| `reversion_rafp` | approchee | Tout conjoint, ou ex-conjoint, d'un fonctionnaire de l'État ou d'un agent des collectivités et des hôpitaux qui décède. |
| `reversion_rci` | approchee | Tout conjoint, ou ex-conjoint, d'un artisan, d'un commerçant ou d'un industriel qui décède depuis 2013. |
| `reversion_sncf` | approchee | Tout conjoint d'un agent de la SNCF : la moitié de sa pension, majorée pour enfants, sans âge ni ressources, dès que le mariage remplit la… |
| `saint_pierre_et_miquelon_pension_de_base` | approchee | Les assurés de Saint-Pierre-et-Miquelon : leur pension est simulée au droit pour l'âge et la durée, mais sur un revenu moyen de trop peu d'… |
| `salaire_annuel_moyen` | approchee | Toute pension en annuités du régime général et des salariés agricoles. |
| `sam_annees_d_avant_1947` | approchee | Les assurés qui ont cotisé avant 1947 et dont les années retenues remontent avant 1947 : nés avant 1933 pour l'essentiel, et surtout les pe… |
| `sam_indemnites_de_maternite` | approchee | Les mères salariées. |
| `sam_parents_24_23` | approchee | Mères (par défaut dans le modèle) liquidant depuis septembre 2026 : +1 à +2 % de salaire de référence. |
| `seconde_pension` | approchee | Les retraités en cumul intégral depuis 2023 : leurs cotisations, jusque-là à fonds perdus, leur ouvrent une seconde pension, au plus 5 % du… |
| `sections_liberales_majoration_enfants` | approchee | Aucune des trois fiches ne la portait avant le 23 septembre 2026 : 10 % de complémentaire en moins pour tout parent de trois enfants. |
| `senateurs_pension_des_anciens_senateurs` | approchee | Les anciens sénateurs : un mandat de six ans donne environ 2 200 euros nets par mois, 1 800 à partir de 2027, au lieu d'environ 800 aux règ… |
| `service_national_regimes_speciaux` | approchee | L'agent d'un régime spécial appelé avant son entrée, et qui n'a pas la durée maximale : quatre trimestres de plus à sa pension, quatre de m… |
| `services_des_emplois_classes` | approchee | L'agent d'un emploi classé qui quitte son corps, ou en change, avant la durée de l'âge minoré de ce corps |
| `services_passes_cadres_1974` | approchee | Le cadre ne cotise plus à l'Arrco de 1961 à 1973 : sa pension du scénario 1 prise depuis 1974 ne change pas, son compte notionnel perd ces… |
| `services_passes_generalisation_1973` | approchee | Le non-cadre d'un secteur sans complémentaire avant 1973, statut neuf : sa pension du scénario 1 est celle du salarié couvert, son compte n… |
| `services_passes_outre_mer` | approchee | Les salariés de Nouvelle-Calédonie, et d'un an ceux de Saint-Pierre-et-Miquelon. |
| `services_passes_unirs` | approchee | Les salariés du privé au travail avant 21 ans et avant 1974 : non-cadre né en 1950, au salaire moyen de 16 à 62 ans, 571 € de pension Arrco… |
| `sportifs_haut_niveau` | approchee | Les sportifs inscrits sur la liste de haut niveau depuis 2012, à faibles ressources : jusqu'à quatre trimestres par an, trente-deux en tout… |
| `stages_formation_professionnelle` | approchee | Les stagiaires de la formation professionnelle depuis 2015, et les anciens des TUC et des stages d'insertion des années 1977 à 1992 partis… |
| `surcote_banque_de_france` | approchee | Le dépôt servait à tous les trimestres accomplis depuis l'âge d'ouverture le taux de l'année du départ : 0,75 % en 2008, 1,25 % depuis 2009… |
| `surcote_ircantec` | approchee | Les affiliés de l'Ircantec qui cotisent après l'âge légal au-delà de la durée requise, ou qui liquident après l'âge du taux plein automatiq… |
| `surcote_par_age_seul` | approchee | Les complémentaires de la CARMF, de la CARPIMKO, de la CAVEC, de la CAVP, de la Cipav et de la CPRN, et l'ASV des médecins, dont les périod… |
| `surcote_sans_bonifications` | approchee | L'ancien militaire ou policier qui surcote dans un second métier : depuis 2013, sa surcote ne lit plus jusqu'à vingt trimestres de bonifica… |
| `taux_complementaires_des_maitres_du_prive` | approchee | au 26 décembre 2026, à législation constante, brut par an l'année du départ, au salaire moyen : la maîtresse née en 1963, de 24 à 64 ans, 3… |
| `taux_des_entreprises_agirc_arrco` | approchee | Tout salarié du privé qui a travaillé avant 2019. |
| `taux_plein_a_soixante_cinq_ans` | approchee | Les parents de trois enfants nés de juillet 1951 à décembre 1955 qui ont cessé ou réduit leur activité après une naissance, et que la saisi… |
| `taux_plein_agents_non_titulaires_de_1982` | approchee | L'agent non titulaire de soixante-trois ou soixante-quatre ans, parti du 1er juillet 1982 au 1er mars 1983 avec cent cinquante trimestres :… |
| `taux_plein_anciens_combattants_prisonniers` | approchee | L'ancien prisonnier ou combattant qui n'a pas la durée requise reçoit le taux plein avant l'âge du taux plein, d'autant plus tôt que sa cap… |
| `taux_plein_anciens_deportes_internes` | approchee | L'ancien déporté ou interné qui n'a pas la durée requise reçoit le taux plein, sans décote, au régime général, chez les salariés agricoles,… |
| `taux_plein_chomeurs_de_1982` | approchee | Le chômeur de soixante à soixante-cinq ans, inscrit comme demandeur d'emploi au 1er février 1982, parti du 1er juillet 1982 au 1er mars 198… |
| `taux_plein_meres_de_famille_ouvrieres` | approchee | La mère de trois enfants qui a trente ans d'assurance, majoration comprise, et a été ouvrière cinq des quinze dernières années, a le taux p… |
| `taux_plein_travailleurs_manuels` | approchee | Le travailleur manuel parti de 1976 à 1983, entre soixante et soixante-cinq ans, avec quarante et un à quarante-trois ans d'assurance, assu… |
| `temps_partiel_fonction_publique` | approchee | Tout fonctionnaire qui a travaillé à temps partiel. |
| `totalisation_des_periodes_etrangeres` | approchee | Toute personne qui a travaillé hors de France : 1,28 million de retraités résidaient à l'étranger fin 2024 (DREES, enquête annuelle auprès… |
| `trimestres_au_revenu` | approchee | L'année d'entrée, ou de retour, d'un salarié, d'un artisan ou d'un commerçant. |
| `trimestres_avant_1972` | approchee | Les années travaillées de 1946 à 1971 dont le salaire n'atteint pas quatre fois le seuil : 9 à 14 % du salaire moyen pour quatre trimestres… |
| `un_statut_par_annee` | approchee | DEPUIS LE 22 SEPTEMBRE 2026, DEUX ACTIVITÉS À LA FOIS se décrivent, dans les deux moteurs : chacune verse à son régime, sur son revenu, et… |
| `versement_forfaitaire_unique` | approchee | L'assuré du régime général dont la pension annuelle, majoration pour enfants comprise, passe sous le seuil — 26,68 € en 1974, 156,24 € en 2… |
| `versement_unique_agirc_arrco` | approchee | Le salarié dont l'allocation de l'Agirc-Arrco n'excède pas cent points — 143,86 € par an en 2026 — reçoit sa valeur viagère en une fois : 3… |
| `versement_unique_ircantec` | approchee | Le contractuel de la fonction publique qui a moins de 300 points de l'Ircantec reçoit ses points au salaire de référence de l'année précéde… |
| `versement_unique_ircec` | approchee | Le modèle servait la pension du RAAP quel qu'en soit le nombre de points. |
| `versement_unique_rci` | approchee | L'artisane de 2020 qui a déclaré 4 000 € : 15,83 points, servis 19,33 € par an |
| `wallis_et_futuna_pension_des_salaries` | approchee | Les salariés de Wallis-et-Futuna : leur pension est simulée à 60 ans au barème jusqu'à trente ans, et leur cotisation au taux de la retraite |

**Un état peut-être périmé.** Pour 53 des 316 règles approchées, l'effet raconte à l'imparfait l'erreur qui a été corrigée, sans dire ce qui reste. Le tableau ne peut pas savoir si elles sont encore approchées : leur fiche le dira quand elle mûrira, l'écart actuel dans ses approximations, le récit dans son historique.

**Des approximations non déclarées.** 18 des 316 fiches approchées ne déclarent encore ses approximations, chacune avec son effet ou « non mesuré » : l'effet n'en est dit qu'en mots.

**Les exemples officiels que le modèle ne reproduit pas**, entrés en écart connu, avec la règle qui le déclare :

| Exemple | Grandeur | Publié | Modèle | Règle |
|---|---|---|---|---|
| `cnav_22_83_taux_acquis_117_trimestres` | taux_liquidation | 0,55 | 0,5 | `decote_avant_1983` |
| `cnav_22_83_taux_acquis_117_trimestres` | pension_base_sur_sam | 0,429 | 0,44 | `decote_avant_1983` |
| `crp_ratp_lettre_14_regis` | date_age_legal | 2031-04 | 2030-11 | `age_ouverture_sncf_ratp` |
| `cnav_2005_17_derniere_revision_sans_droit_propre` | dates_de_derniere_revision_de_la_reversion | regime_general 2013-09-01 | regime_general 2014-11-01 | `reversion` |
| `cnav_2006_37_revision_au_constat` | dates_de_revision_de_la_reversion | regime_general 2007-03-01 | regime_general 2007-02-01 | `reversion` |
| `ur_reversion_etat_mariage_3_ans_et_demi` | reversions_mensuelles | fonction_publique_etat 0, rafp 0 | fonction_publique_etat 0, rafp 50 | `reversion_rafp` |
| `ur_reversion_prive_ressources_plafond_2024` | reversions_mensuelles | regime_general 0, agirc_arrco 420 | regime_general 33,47, agirc_arrco 420 | `reversion` |
| `erafp_1958_effet_2026_11_8000_points` | prestation_rafp | forme rente, age_legal 64, coefficient 1,3, rente_mensuelle 49,15 | forme rente, age_legal 62, coefficient 1,29667, rente_mensuelle 49,02 | `rafp_majoration_capital` |
| `erafp_1963_effet_2026_11_5000_points` | prestation_rafp | forme capital_fractionne, age_legal 62,75, coefficient 1,05, premiere_fraction 99,24 | forme capital_fractionne, age_legal 62,75, coefficient 1,05333, premiere_fraction 99,56 | `rafp_majoration_capital` |
| `erafp_ra2012_jean_capital_62_ans` | prestation_rafp | forme capital, coefficient 1,08, conversion 24,62, capital 4030,38 | forme capital, coefficient 1,08, conversion 24,62, capital 4030,88 | `rafp_majoration_capital` |
| `gnc_2018_minoration_depart_a_50_ans` | taux_liquidation | 0,584 | 0,56 | `clr_nouvelle_caledonie_pension_des_fonctionnaires` |
| `dss_2012_cas_2e` | pensions_annuelles_des_regimes | regime_general 14112, arrco 5916, agirc 1620 | agirc 1794,91, arrco 5857,03, regime_general 14112,2 | `garantie_minimale_points_agirc` |
| `dss_2012_cas_2f` | pensions_annuelles_des_regimes | regime_general 13452, arrco 5880, agirc 444 | agirc 1041,17, arrco 5808,16, regime_general 13447 | `garantie_minimale_points_agirc` |
| `dss_2012_cas_3a` | pensions_annuelles_des_regimes | regime_general 7608, arrco 3672 | arrco 3475,02, regime_general 7603,41 | `services_passes_unirs` |
| `dss_2012_cas_3d` | pensions_annuelles_des_regimes | regime_general 1728, arrco 1224 | arrco 1190,34, regime_general 1724,18 | `services_passes_unirs` |
| `dss_2012_cas_4a` | pensions_annuelles_des_regimes | regime_general 14316, arrco 7344, agirc 17640 | agirc 17576,7, arrco 6950,04, regime_general 14311,8 | `services_passes_unirs` |
| `dss_2012_cas_4d` | pensions_annuelles_des_regimes | regime_general 3444, arrco 2436, agirc 5628 | agirc 5603,07, arrco 2380,68, regime_general 3448,36 | `services_passes_unirs` |

**Les parties que la carte de justesse calcule fausses** (section 1) : un écart y est établi. Chacune attend le numéro de l'action qui la corrige, qu'une preuve nomme (`data/reference/preuves/`) ; un écart né d'un exemple officiel n'en porte pas encore.

- `age_ouverture_sncf_ratp / reforme_de_2023` : en écart avec `crp_ratp_lettre_14_regis` ; aucune action nommée par une preuve.
- `bonifications_campagne_services_aeriens / avant_le_code_de_1948`, `bonifications_campagne_services_aeriens / loi_du_20_septembre_1948`, `bonifications_campagne_services_aeriens / code_de_1964`, `bonifications_campagne_services_aeriens / loi_du_21_aout_2003`, `bonifications_campagne_services_aeriens / loi_du_9_novembre_2010`, `bonifications_campagne_services_aeriens / loi_du_14_avril_2023` : règle connue, absente du modèle ; aucune action nommée par une preuve.
- `clr_nouvelle_caledonie_pension_des_fonctionnaires / bareme_de_2018` : en écart avec `gnc_2018_minoration_depart_a_50_ans` ; aucune action nommée par une preuve.
- `decote_avant_1983` : en écart avec `cnav_22_83_taux_acquis_117_trimestres` ; aucune action nommée par une preuve.
- `garantie_minimale_points_agirc / cent_vingt_points` : en écart avec `dss_2012_cas_2e`, `dss_2012_cas_2f` ; aucune action nommée par une preuve.
- `pension_maximale_regime_general / cinquante_pour_cent_du_plafond` : en écart avec `cnav_22_83_taux_acquis_117_trimestres` ; aucune action nommée par une preuve.
- `rafp_majoration_capital / deliberation_2005`, `rafp_majoration_capital / fractionnement_2024` : en écart avec `erafp_1958_effet_2026_11_8000_points`, `erafp_1963_effet_2026_11_5000_points`, `erafp_ra2012_jean_capital_62_ans` ; aucune action nommée par une preuve.
- `reversion / abattement_2005`, `reversion / age_52`, `reversion / minimum_2026` : en écart avec `cnav_2005_17_derniere_revision_sans_droit_propre`, `cnav_2006_37_revision_au_constat`, `ur_reversion_prive_ressources_plafond_2024` ; aucune action nommée par une preuve.
- `reversion_agirc_arrco / accord_2017` : en écart avec `ur_reversion_prive_ressources_plafond_2024` ; aucune action nommée par une preuve.
- `reversion_fonction_publique / complement_aspa_2025` : en écart avec `ur_reversion_etat_mariage_3_ans_et_demi` ; aucune action nommée par une preuve.
- `reversion_rafp / decret_2004` : en écart avec `ur_reversion_etat_mariage_3_ans_et_demi` ; aucune action nommée par une preuve.
- `sam_indemnites_de_maternite / forfait_des_conges_d_avant_2012` : en écart avec `grille_sam_maternite_forfait_2023` ; action 194.
- `services_passes_unirs / regime_unique_depuis_1999` : en écart avec `dss_2012_cas_3a`, `dss_2012_cas_3d`, `dss_2012_cas_4a`, `dss_2012_cas_4d` ; aucune action nommée par une preuve.

## 3. Ce qui reste à faire, et par quoi commencer

- **Les 34 actions en cours** de la feuille de route :
  - 47. La garantie vieillesse est une avance : la reprise sur succession, sa règle et son chiffrage
  - 89. Dépouiller les 260 sources officielles remises le 22 septembre 2026
  - 129. Le taux de l'État ramené à sa part « retraite seule » : un réglage, puis le défaut
  - 130. L'architecture du dépôt : décidée, les phases 0 à 8 faites, les domaines à ouvrir
  - 131. Les dix fiches nées à la phase 6, relues à la source : les écarts qu'elles montrent, à corriger
  - 133. La retraite de base et ses complémentaires, sous le montant du système 1
  - 135. Aller plus vite sans rien céder : l'outillage d'un changement de résultats
  - 137. Les autres modèles publics : le registre exhaustif, puis leur confrontation
  - 138. Meilleur en tous points : ce que les autres modèles font mieux, vérifié, puis repris
  - 151. Partir très tard : le départ jusqu'au bout des tables de mortalité, puis la limite d'âge des fonctionnaires et ses exceptions
  - 152. Les cas types statutaires et non salariés à leur place dans l'EIR : le niveau et la carrière de chacun
  - 153. L'oracle au-delà des carrières simples : ce qu'OpenFisca calcule et que le dépôt ne lui confronte pas
  - 158. Les grilles indiciaires de la fonction publique : la carrière d'un fonctionnaire pré-remplie depuis son corps, plutôt que de mémoire
  - 159. Le jaune pensions du PLF 2027, exploité en entier : rangé, puis chaque tableau à sa place dans le dépôt
  - 161. Un seul exemplaire du code : les doublons entre le Python et le JavaScript retirés une paire à la fois, chaque retrait relu
  - 162. Le test d'abord : le développement piloté par les tests, sur tout le dépôt
  - 163. Ce que la revue de code d'Anthropic apprend au dépôt : le site en ligne au vert, les rouges classés, puis un relecteur
  - 174. Les notes Lighthouse au maximum, sur toutes les pages du site
  - 175. La base de législation de la Cnav, exploitée en entier par son API : chaque barème, exposé et circulaire à sa place dans le dépôt, puis tenue à jour
  - 176. Le portail statistique de la Cnav, exploité en entier : chaque série, recueil et étude à sa place dans le dépôt
  - 177. Les écarts que les barèmes de la Cnav ont trouvés au modèle : chacun corrigé dans les deux moteurs, ou sa limite dite
  - 178. Le panorama « Les retraités et les retraites » de la DREES, édition 2026, exploité en entier : chaque fiche à sa place dans le dépôt
  - 184. L'histoire d'un article de loi, lue dans l'index de la DILA : ce que le dépôt lexifina/global-law fait mieux, repris, et ce qu'il fait mal, écarté
  - 186. Le programme du parti sur les retraites : chaque grande idée étudiée à fond, aux sources, puis le modèle et le site qui la montrent
  - 187. Le moteur à part du site : le calcul d'une carrière en bibliothèque, que d'autres peuvent appeler, séparé commit après commit
  - 189. Le site à la charte du parti, puis lisible par l'électeur
  - 191. Les fiches de la carte, exécutables : le moteur lit chaque règle dans les versions de sa fiche, domaine par domaine
  - 192. Ce que la passe de lecture du 12 novembre a trouvé dans le modèle : chaque point lu, vérifié, puis écrit ou dit
  - 193. Les caisses de retraite, une par une, sur le site : comment chacune marche
  - 194. La carte de justesse : l'état de chaque partie du simulateur calculé depuis ses preuves, puis prouvé régime par régime
  - 197. Le coût réglé sur chaque année, et non sur une seule
  - 198. Les règles du scénario 1 écrites en Catala, une à une
  - 199. Le compte notionnel vérifié de bout en bout : les règles fausses corrigées, les choix soumis au propriétaire
  - 200. L'outil neutre et la proposition du parti : deux maisons, en deux temps
- **Les sources à exploiter** : 6 à explorer sur 332 (127 explorées, 198 épuisées). 1 d'entre elles visent un régime partiel, et pourraient le compléter :
  - Régime général de la Sécurité sociale (Cnav) : 1 source(s) (legifrance_css_vieillesse)
  - et 4 sources sans régime désigné.
- **Les autres modèles** (§ 3.4) : 71 au registre (`data/reference/referents.yaml`) : 33 au code ouvert, 1 sur demande, 13 documenté(s) sans leur code, 24 non public(s). 29 ont déjà été confrontés au dépôt ou lui donnent des valeurs (Barèmes IPP, OpenFisca-France, OpenFisca-France-Pension, Destinie 2, Ines, TRAJECTOiRE, ANCETRE, legiretraite (paquet R), EDIFIS, Maquette globale de projection du COR, Maquette simplifiée du secrétariat général du COR, PRISME (Projection des Retraites, Simulations, Modélisation et Évaluations), Saphir, modele-ti, modele-social, modele-as, Catala (catala-examples), ir-catala, Calculette de l'impôt sur le revenu (code M), EUROMOD (France), Retraites 2027, Simulateur de dépense publique, volet retraites, « Quand pourrai-je partir à la retraite ? », Simulateur de SUD éducation, devcrafting/retraites, calcul-verification-pension-retraite, Simulateur de cas types de Nos Retraites, Les modèles de pension de l'OCDE, Ageing Report et ses fiches pays) ; le registre compte 244 écarts, dont 212 chez eux. Aucun n'est plus à confronter au scénario 1 en premier : tous ceux dont le code est ouvert et qui ne dépendent d'aucune autre source du registre l'ont été.
- **Ce que les autres modèles font mieux** (action 138) : 291 points, lus chez 66 modèles : 44 à reprendre, 45 à trancher par le propriétaire (des choix du programme), 154 repris, 10 écartés, 38 coupés (léger ou nul, déclaré sans être fait). Les points à reprendre, par chantier de la feuille de route : 138.2 (1), 138.3 (8), 138.5 (5), 138.7 (2), 138.8 (1), 138.11 (1), 138.12 (1), 138.14 (12), 138.18 (4), 138.19 (2), 155.1 (1), 155.2 (1), 155.3 (3), 156.1 (1), 157.1 (1).
- **Les fiches sans exemple officiel** : 335.
- **Les domaines sans décision** (§ 8) : 167 fiches du droit réel qu'aucun des 5 univers notionnels ne décide. 134 disent leur étape, et c'est une décision qui manque : `affiliation_a_dix_huit_ans_sncf_ratp`, `agirc_arrco_valeur_achat`, `allocation_complementaire_de_retraite_polynesie`, `allocation_speciale_personnes_agees_mayotte`, `aspa_saint_pierre_et_miquelon`, `assiette_minimale_independants`, `assiette_rco_independants`, `assiette_sociale_independants`, `assurance_volontaire_categories`, `assurance_volontaire_continuee`, `assurance_volontaire_non_salaries_hors_de_france`, `assurance_volontaire_parent_charge_de_famille`, `assurance_volontaire_parent_charge_de_famille_assiette`, `assurance_volontaire_salaries_hors_de_france`, `assurance_volontaire_tierce_personne`, `assurance_volontaire_volontaires_de_solidarite_internationale`, `asv_autres_professions_de_sante`, `asv_medecins_ajustement`, `asv_medecins_points`, `cafat_valeurs_du_point`, `carmf_points_d_invalidite`, `carpimko_assiette_2026`, `cavp_capitalisation`, `cci_paris_transfert_2006`, `cci_roubaix_transfert_1998`, `chomage_apres_un_regime_special`, `chomage_retraite_complementaire`, `cipav_seconde_tranche`, `clr_nouvelle_caledonie_minoration_des_pensions`, `clr_nouvelle_caledonie_revalorisation_des_pensions`, `cnavpl_points_d_accouchement`, `cnavpl_points_d_incapacite`, `cnbf_cotisation_forfaitaire`, `cnbf_cotisation_proportionnelle`, `cnbf_droits_de_plaidoirie`, `compagnie_generale_eaux_transfert_1991`, `complement_retraite_de_solidarite_nouvelle_caledonie`, `conjoint_collaborateur_independants`, `coordination_des_regimes_speciaux`, `cotisation_agricole_de_1952`, `cotisation_chemins_fer_secondaires`, `cotisation_maladie_des_non_residents`, `cotisation_maladie_pensions_complementaires`, `cotisation_rco_agricole_2026`, `cotisation_vieillesse_agricole_avant_2003`, `cotisation_vieillesse_independants`, `cotisation_vieillesse_independants_mayotte`, `cps_polynesie_cotisation_vieillesse`, `credit_foncier_transfert_1989`, `crfm_mayotte_pension_unique`, `crfom_regime_du_decret_1950`, `crpn_cotisation`, `csg_des_pensions_selon_le_revenu`, `cultes_retraite_complementaire_taux_specifiques`, `cumul_emploi_retraite_complementaire_des_independants`, `cumul_emploi_retraite_complementaires_des_liberaux`, `cumul_emploi_retraite_et_retraite_progressive`, `cumul_emploi_retraite_fonction_publique`, `cumul_emploi_retraite_ircantec`, `cumul_emploi_retraite_marins`, `cumul_emploi_retraite_rco_agricole`, `disponibilite_pour_elever_un_enfant`, `droit_a_pension_canssm_personnel`, `droits_apres_la_premiere_pension`, `elus_locaux_affiliation`, `elus_nouvelle_caledonie_cafat`, `exoneration_independants_outre_mer`, `financement_chomage_complementaire`, `igrante_points`, `interpenetration_fonction_publique`, `ipacte_points`, `ircantec_limite_de_l_assiette`, `ircantec_valeurs_point`, `ircec_points_de_l_annee`, `limite_age_banque_de_france`, `limite_age_chemins_fer_secondaires`, `limite_age_contractuels`, `limite_age_fonction_publique`, `limite_age_ieg`, `limite_age_militaires`, `limite_age_mines`, `limite_age_opera`, `limite_age_ouvriers_etat`, `limite_age_seita`, `limite_age_sncf_ratp`, `liquidation_regime_par_regime`, `liquidation_unique_regimes_alignes`, `maintien_affiliation_crpcen_ieg`, `maintien_en_fonctions_jusqu_a_70_ans`, `maintiens_en_fonctions_de_certains_corps`, `majoration_exceptionnelle_2023`, `majorations_forfaitaires_1972_1982`, `micro_social_abattement`, `organic_conjoints_de_commercants`, `parlement_europeen_affiliation`, `pension_d_invalidite_substituee`, `periodes_assimilees_mines`, `plafond_limite_age_fonction_publique`, `plafond_partage_entre_employeurs`, `points_agricoles_au_revenu_cadastral`, `points_au_prorata_des_cotisations`, `points_invalidite_independants`, `prolongation_activite_carriere_incomplete`, `prolongation_activite_categorie_active`, `raap_seuil_d_affiliation`, `rachat_des_periodes_de_tierce_personne`, `rafp_age_d_ouverture`, `rafp_beneficiaires`, `rafp_compte_epargne_temps`, `rafp_cotisation_volontaire_outre_mer`, `rafp_gipa_hors_plafond`, `ravgdt_allocation_viagere`, `ravgdt_cotisation`, `ravgdt_duree_d_assurance`, `rci_seuil_premiere_tranche`, `rco_points_gratuits_66`, `recul_limite_age_enfants`, `regies_ferroviaires_pensions_en_extinction`, `relevement_des_exploitants_2023`, `residence_et_minimum_vieillesse`, `retablissement_fonction_publique`, `retraite_progressive`, `retraite_proportionnelle_msa`, `revalorisation_chemins_fer_secondaires`, `revalorisation_regimes_speciaux`, `service_national_regimes_speciaux`, `services_passes_cadres_1974`, `services_passes_generalisation_1973`, `services_passes_outre_mer`, `services_passes_unirs`, `taux_complementaires_des_maitres_du_prive`, `taux_des_entreprises_agirc_arrco`, `totalisation_des_periodes_etrangeres`, `un_statut_par_annee`. Les 33 autres ne disent pas encore leur étape, et une couche ne les atteint que par leur nom : la plupart sont des règles de la liquidation, que le compte notionnel remplace, et leur étape les rangera.
- **Faire mûrir la carte** : 414 champs obligatoires manquent, à 96 fiches. Par champ :

  | Champ | Fiches à qui il manque |
  |---|---|
  | `versions` | 83 |
  | `domaine` | 66 |
  | `ecrit` | 65 |
  | `lit` | 65 |
  | `dates_qui_decident` | 62 |
  | `etape` | 40 |
  | `approximations` | 22 |
  | `code` | 10 |
  | `regimes` | 1 |

- **Les textes** : 622 rédactions à rattacher à une version de la fiche qui les cite, 6 708 à examiner, et 8 743 sans statut, que le cliquet tient à 8 743 au plus. Les textes qui en ont le plus : `css` 4 575, `decret_46_2769` 933, `rural` 817, `cpcmr` 523, `decret_90_1215` 305 (`python scripts/textes.py`).
- **La loi modifiée** (note de décision 0009, sixième cliquet) : 17 rédactions inscrites depuis la pose attendent la réponse d'une fiche, la suite avertit après le 2027-01-11 ; et, d'avant la pose, 0 dont la fiche ne dit rien et 412 qu'elle cite sans y répondre, que le cliquet tient à 0 et 415 au plus (`python scripts/textes.py --sans-reponse`).
- **Les relectures prévues les plus proches** : 2026-11-30 (`majoration_dix_pour_cent`) ; 2026-12-31 (`age_legal_par_generation`) ; 2026-12-31 (`agirc_arrco_valeur_achat`) ; 2026-12-31 (`carriere_longue`) ; 2026-12-31 (`certification_legi_perimee`).
- **Les régimes hors champ** : 37, chacun avec sa raison dans l'inventaire.

## 4. Ce que ce tableau ne sait pas encore dire

- **L'effet chiffré de chaque limite.** Les fiches le disent en mots. Le pilote le mesurera, en neutralisant la règle sur les cas types pondérés.
- **La part des pensions qui ne passent que par des règles conformes.** Il faut pour cela que chaque ligne du relevé cite sa fiche, ce que l'architecture prévoit aux phases 4 et 5.
- **Ce que personne n'a encore noté, hors des articles.** Pour les articles, le dénominateur est la loi (section 1). Les situations des fiches service-public et des circulaires, les accords Agirc-Arrco et les statuts des caisses n'ont pas encore de liste.
- **Les règles du code qui ont leur fiche.** Une fiche dira son code. Celles que les interrupteurs des régimes désignent disent la valeur qu'elles y posent ; aucune ne nomme encore sa fonction, et le tableau compte en attendant les identifiants que le code cite.
- **Les limites propres à une simulation.** Le site les montrera avec chaque résultat, et les présomptions qu'elle emploie : la chronologie les liste, le site ne les affiche pas encore.
- **La justesse au-delà des règles.** La carte de justesse (section 1) ne calcule l'état que des règles. Les barèmes (chaque valeur lue à deux sources), les régimes de bout en bout (une carrière complète retrouvée, par époque), les cas types et les totaux (contre les statistiques) n'y ont pas encore leurs preuves ; une erreur connue que sa fiche déclare en approximation y reste « approchée », non « fausse ».
- **Le coût du travail** se relève sur l'historique git, et change à chaque commit : il s'affiche à la demande, par `python scripts/tableau_de_bord.py --cout`, avec les rouges de la suite sur `main` et la taille du dépôt — ses lignes, ses tests —, que la prose ne porte plus.
