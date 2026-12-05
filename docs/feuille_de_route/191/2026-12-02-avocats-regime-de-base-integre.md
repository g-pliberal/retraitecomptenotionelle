# Le régime de base des avocats (CNBF) entre au modèle : huit fiches, ses cotisations et sa pension au texte

**La demande.** Le 2 décembre, quatrième des fiches préparées hors du dépôt
que le propriétaire fait intégrer une à une, après les marins, la CAVOM et la Caisse
des Français de l'étranger : le dossier du projet
`architecture/avocats-regime-de-base/` (préparé le 24 novembre), huit fiches
et vingt-deux cas chiffrés. Sur Opus 5.5 ; aucun autre chantier ne touchait
les fichiers communs.

**Fait.** Sept fiches posées sous `data/reference/regles/` (`cnbf_pension_de_base`,
`cnbf_decote`, `cnbf_majoration_duree_assurance`, `cnbf_date_d_effet`,
`cnbf_cotisation_forfaitaire`, `cnbf_cotisation_proportionnelle`,
`cnbf_droits_de_plaidoirie`), et `cnbf_surcote` découpée en versions, la
surcote parentale comprise. Le fichier du régime récrit : la loi fondatrice
est la loi n° 48-50 du 12 janvier 1948, non la « loi n° 48-1490 » de
l'inventaire. Cinq champs nouveaux au schéma, lus par le chargeur, le paquet
et le moteur : `cotisation_forfaitaire_par_annee_d_exercice`,
`reduction_du_forfait_a_l_accouchement`, `forfait_entier_l_annee_partielle`,
`seuil_du_forfait`, `exercice_valide_avant`. Les tests :
`tests/test_avocats_regime_de_base.py`, vingt-cinq cas, chacun vu rouge.

**Ce que le modèle corrige.** La pension prend effet au premier jour du
trimestre civil qui suit (R. 723-43, R. 723-44, R. 653-8) ; elle se
proratise sur 160 trimestres jusqu'au 1er juillet 2010 ; la majoration de
durée pour enfants compte depuis le 1er avril 2010, la surcote parentale
depuis le 1er septembre 2023 ; sous vingt ans d'exercice (quinze depuis
février 1989), rien avant 1992, puis l'AVTS au prorata sous soixante
trimestres jusqu'aux pensions de 2016 ; l'exercice d'avant 1948 compte
jusqu'en 2003. Côté cotisations : plus de 9 % du revenu avant 1992, qu'aucun
texte ne porte ; 1,4 % en 1992, 2 % de 2001 à 2011, 2,03 % à 2,80 % de 2012
à 2015 ; le revenu de l'avant-dernière année et le forfait de début jusqu'en
2012 ; le plafond de sept fois la première tranche depuis 2016 ; le forfait
gradué selon l'ancienneté, entier l'année partielle avant 2023, remis d'un
quart l'année d'un accouchement depuis 2002 ; la contribution équivalente aux
droits de plaidoirie depuis 2016. Le compte notionnel porte désormais
l'assiette que le régime prélève (avant-dernière année, forfait de début),
hors du taux uniforme : la CNBF, le RCO des artisans, le NRIC.

**Ce qui bouge.** Une avocate née en décembre 1959, deux enfants, partie au
1er janvier 2022 : 12 888,37 € de pension de base au lieu de 10 644,65 €.
Un avocat inscrit en 2026 : 1 228,77 € de cotisation la première année au
lieu de 2 853,77 €. Né en 1950, quarante trimestres, parti en 2015 :
2 253,30 € au lieu de 4 086,72 €. Aucune pension de témoin ne bouge au
scénario 1 ; au scénario 2, les avocats nés de 1925 à 1955 perdent de 11 à
19 % (le 9 % d'avant 1992 parti), les artisans et commerçants de 0,2 à 3 %,
l'artisan au minimum gagne 16 % (forfait de début au compte).

**Vérifié.** Les vingt-cinq cas et la suite rapide. Relecture à l'aveugle sur
Opus 5.5, Fable 5.2 étant à sa limite d'usage : neuf cas recalculés à la
main, justes ; six constats, dont trois corrigés — le forfait proratisé
l'année partielle avant 2023, la bascule de 1959 décalée d'un trimestre,
l'assiette de l'exercice appliquée sous le taux uniforme — et trois déclarés
en approximations : la fraction de l'AVTS sans décote, le tarif de
soixante-cinq ans dès l'année des soixante-cinq ans, l'adoption comptée comme
un accouchement. Le cliquet des valeurs de repli relevé de 370 à 373 (la
ligne de 2004 coupée au 1er avril et au 2 juillet 2010), soumis au propriétaire ;
ceux des textes abaissés (9 074, 428).

**Reste.** La décote de la fraction de l'AVTS, que le texte ne tranche pas ;
le maintien des règles d'avant 2004 (décret n° 2004-1449, article 4, III) et
la majoration au-delà de 220 trimestres ; la contribution équivalente avant
2016 et les plafonds de 1992 à 2015, introuvables ; `textes.py --inscrire`,
l'index LEGI n'étant pas dans le conteneur. La fiche suivante, au
recensement du 2 décembre : la complémentaire de la CAVP.

## Correctif du soir : la suite rouge de l'envoi

Quatre rouges sur `main`. (1) `test_proprietes_z3` : les lignes de 1948 et de
1959 citaient, pour `exercice_valide_avant`, `effet_au_trimestre_civil` et
`seuil_du_forfait`, les articles R. 723 de la codification de 1985, qui ne
valent que depuis le 21 décembre 1985. La ligne de 1948, ouverte au
1er janvier par la borne d'année de la cotisation quand la loi n° 48-50 vaut
depuis le 13, ne cite plus rien ; celle de 1959 cite le décret n° 60-883 pour
le seuil de vingt ans. (2) `test_avantages` : la fiche
`cnbf_majoration_duree_assurance` a sa ligne d'inventaire, avec la MDA.
(3) La présomption du jour de naissance : le test de la majoration pour
enfants déclare la naissance le 15. (4) Le contrôle de la DREES : la garantie
remesurée, 37 262 M€ au lieu de 37 201. Le `manque` périmé de l'inventaire ne
garde que les barèmes ramenés par les prix avant 2016. Aucun témoin de
simulation ne bouge.
