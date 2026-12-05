# La complémentaire de la CAVP entre au modèle : la pension en trimestres, la valeur selon la génération

**La demande.** Le 2 décembre, cinquième des fiches préparées hors du dépôt
que le propriétaire fait intégrer une à une, après la CNBF : la complémentaire en
répartition des pharmaciens (dossier du projet `architecture/cavp-complementaire/`,
préparé le 24 novembre ; note `191/2026-11-24-cavp-complementaire-en-trimestres.md`).
Sur Opus 5.5 ; aucun autre chantier ne touchait les fichiers communs.

**Fait.** Le fichier du régime du dossier : un point par trimestre validé, la
cotisation de chaque année, cinq fois la référence de son décret (2009 à
2025), et chaque renvoi cite son texte. La valeur du trimestre de 2008 à 2026,
celle des nés depuis 1956, saisie par `scripts/fetch/cavp_points.py` et versée
par `verifier_donnees.py` dans `valeurs_point.csv` (2009 à 2011, 2014 et 2015
interpolées, `estimee`). Trois fiches neuves : `cavp_valeur_par_generation`,
que le moteur lit par un renvoi neuf, `valeur_par_generation`
(`coefficientDeGeneration`, `liquider.js`), dont les versions portent les
tranches de générations et leurs multiplicateurs ; `cavp_capitalisation` et
`cavp_capitalisation_rente`, descriptives, le volet capitalisé, que le dossier
tenait en une fiche à deux axes de dates qui se chevauchaient. Quatre exemples de la caisse et du COR entrent dans
`exemples_officiels.yaml`.

**Ce qui bouge.** Pharmacien né en janvier, entré à 25 ans, pension au
1er avril qui suit son départ : né en 1952, parti à 65 ans en 2017,
11 104,35 € avant, 10 583,20 € après (40 × 264,58 €, mémento 2017) ; né en
1953, parti à 66 ans, 11 713,42 € puis 11 286,80 € ; né en 1957, parti à
67 ans, 13 786,14 € puis 13 471,50 € (mémento 2024) ; né en 1959, parti à
67 ans en 2026, 13 060,75 € puis 13 809,60 € : le taux d'appel de 105,4 %,
qui « n'affecte pas le calcul des droits », n'abaisse plus la valeur. Quatorze
témoins de simulation bougent, tous des pharmaciens et biologistes, de −10,7 %
à +2,5 % de pension totale au scénario 1, −1,7 % en médiane.

**Vérifié.** `tests/test_cavp_au_texte.py`, 35 cas rouges sur `main` sur 38,
puis tous verts, avec trois cas de plus (2008, 2026 et la date des statuts de 2009). Vérification indépendante aux seuls chiffres de la caisse, hors
du code du modèle, sur huit cas, et quatre fautes glissées, toutes détectées
(`architecture/integration-des-fiches/cavp/` du dossier du projet). Z3 :
la fiche couvre chaque date d'effet une fois et une seule ; le contrôle des
renvois a trouvé la ligne des statuts de 2009 ouverte au 1er janvier, quand
l'arrêté du 11 mai 2009 vaut le 7 juin : corrigé, avec son test. Relecture à
l'aveugle sur Opus 5.5 : douze remarques, toutes traitées — la valeur de 2019
lue au mémento (269,89 €) et non déduite de 2020, des phrases périmées, des
exemples hors de leur période. La rédaction du 1er juillet 2026 de
l'article 2 du décret n° 49-580 (classe 3 les deux premières années et en
cumul emploi-retraite) entre dans `cavp_capitalisation`. Trois tests anciens
suivent le changement voulu, leurs valeurs récrites depuis les chiffres de la
caisse (`test_sections_sante.py`, `test_sections_liberales.py`).

**Reste.** La valeur du trimestre de 2009 à 2011 et de 2014-2015 ; la
cotisation de référence avant 2008 ; les statuts d'avant 2009 ; la règle du
trimestre de l'année d'affiliation ou de cessation ; une valeur publiée pour
les nés de 1953 à 1955 ; la conversion du capital en rente. Une erreur de
classe, inscrite ici et à vérifier : `acquerir.js` compterait entier le
forfait de l'année du départ, que `compte.js` proratise, pour la CARCDSF, la
CARMF et la CARPIMKO. La fiche suivante : le personnel de la CANSSM.
