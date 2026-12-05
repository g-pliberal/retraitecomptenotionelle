# Le personnel statutaire de la CANSSM entre au modèle : la pension du code à quinze ans, la coordination en deçà

**La demande.** Le 2 décembre, sixième des fiches préparées hors du dépôt que
le propriétaire fait intégrer une à une, après la CAVP et les militaires : le régime du
personnel statutaire de la Caisse autonome nationale de la sécurité sociale
dans les mines (dossier du projet `architecture/canssm-personnel/`, préparé le
24 novembre). Sur Opus 5.5 ; aucun autre chantier ne touchait les fichiers
communs une fois verte la course des militaires.

**Fait.** Le fichier du régime, au format de la note 0009 : six lignes de
liquidation, celles de l'État par renvoi au code des pensions, la catégorie
active en moins ; huit lignes de cotisation, 7,85 % depuis juillet 1991
(décret n° 91-613, article 14, II), la série de l'État supposée avant. Le
statut `agent_statutaire_canssm`, fermé aux recrutés depuis le 1er mai 2005
(ordonnance n° 2005-389, article 4), au traitement de l'État (statut,
article 34 : profil `public_etat`). Quinze ans de services, sans la bascule à
deux ans de 2011 (`services_ouvrant_pension.csv`). La contribution de
l'employeur de 2007 à 2026 (33 %, 50 %, 60,14 %, puis 50 %). Le régime dans
les dix réformes du code. La fiche de règle `droit_a_pension_canssm_personnel`,
`approchee`. Dans `coordonner.js`, `REGIMES_COORDONNES_AU_SALAIRE_DE_L_ANNEE` :
en deçà de quinze ans, les années vont au régime général et à l'Ircantec,
comme le rétablissement, mais chacune à son propre traitement (D. 173-2), non
au dernier (D. 173-16).

**Ce qui bouge.** Aucune pension des témoins existants : le statut est neuf.
Ce que le modèle servait à l'agent, faute de statut, et ce qu'il sert
maintenant, hommes partis à 62 ans : né en 1955, agent de 1975 à 2017,
33 094,81 € par an (75 % de 44 126,42 €), contre 23 059,01 € saisi en salarié
du privé ; né en 1954, salarié jusqu'en 2004 puis agent douze ans, 23 600,57 €
en coordination (régime général 16 936,59 €, Ircantec 2 740,85 €, Arrco
3 923,13 €), contre 23 629,94 € saisi en fonctionnaire de l'État, qui lui
servait une pension du code au prorata. Cotisations de 2016 : 7,85 % et 50 %,
au lieu des 9,94 % et 74,28 % de l'État.

**Vérifié.** `tests/test_canssm_personnel.py`, quatorze cas rouges sur quinze,
puis seize verts avec celui du traitement de l'État. Trois cliquets relevés, les deux premiers à décider par le
propriétaire : les valeurs de repli, de 373 à 385, les trois que le chargeur
exige de chacune des quatre lignes à renvoi ; les renvois sans texte, de 230 à
232, l'âge et la durée par génération, que l'État ne cite pas non plus ; le
compte des régimes calculés, de 80 à 81. Sept témoins de simulation neufs. Le
premier envoi a rougi main : les tests des données (le régime dans les
pivots, les listes de statuts du régime général et de l'Ircantec, la
contribution de l'employeur en `moyenne`, faute de série certifiée) et ceux
de la fiche sous présomptions décalées, qui datent désormais le jour de
naissance ; réparés dans l'heure.

**Reste.** Le statut d'avant le 21 septembre 1993 et la retenue d'avant
juillet 1991 ; le règlement de la complémentaire « du type IRCANTEC » ; la
lecture du renvoi au code, au jour de la pension (retenue) ou figé au
1er mai 2005 ; l'option pour la convention collective de la Caisse des dépôts.
Une demande à la Caisse des dépôts est prête dans le dossier du projet, non
envoyée.
