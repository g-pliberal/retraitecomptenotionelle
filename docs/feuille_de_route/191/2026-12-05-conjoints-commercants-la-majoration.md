# Les conjoints des commerçants : la majoration servie à la date d'effet

**La demande.** Écart B16 du relevé du 5 décembre (`ecarts/2026-12-05-releve-des-ecarts.md`) :
les données du régime des conjoints de l'Organic entrées, le code absent. Règle 1 ; aucun
autre chantier ouvert sur les commerçants (règle 2 vérifiée : les buralistes sont un autre
régime, et aucun témoin ne déclare de conjoint commerçant avant 2004).

**Le texte.** Règlement approuvé le 12 janvier 1976 (JO du 28 janvier 1976), article 2 :
50 % des droits acquis par l'assuré pour ses périodes d'après 1972, moins la majoration pour
conjoint à charge ; article 4 : les conditions des articles 21 et 22 du décret n° 66-248
(conjoint de 65 ans, 60 s'il est inapte ; mariage de deux ans ; ses avantages déduits sauf
quinze ans de cotisations). Règlement approuvé le 29 décembre 1998, article 2 : 25 % jusqu'à
60 trimestres, + 0,25 % par trimestre, 50 % à 160. Textes cités relus dans LEGI ce jour.

**Fait.** `majorationDesConjointsCommercants` (`completer.js`), lue dans les paramètres de la
fiche `organic_conjoints_prestations` (désormais `approchee`, au moteur) : la majoration
s'ajoute à la pension alignée (`organic`), se revalorise avec elle, et la réversion de base
se compte sans elle (`echeancier.js`, champ `majoration_des_conjoints`). Contributive, elle
est hors de l'inventaire des avantages gratuits. Test d'abord :
`tests/test_majoration_conjoints_commercants.py` (dix cas). Relu sur Fable 5.2 : la
majoration pour conjoint à charge du régime général se déduit désormais aussi ; le libellé
« soixante ans » ne vaut plus que sous 65 ans.

**Ce qui bouge.** Commerçant né en 1930, installé en 1955, parti en avril 1995, conjoint de
65 ans : pension alignée de 6 480,23 € à 9 720,35 € (+3 240,12 €), pension totale de
9 881,25 € à 13 121,37 € par an (+33 %). Aucun témoin ne déclare un tel conjoint.

**Reste.** La majoration qui s'ouvre après la date d'effet (conjoint plus jeune) ; le
complément de réversion à 75 % ; les points du NRCO puis du RCI depuis 2004 ; le critère des
90 points ; la réduction de l'exonéré plus de quatre ans ; le coefficient de 0,95 de 1999 ;
la majoration pour conjoint à charge des régimes alignés, que le moteur ne sert qu'au régime
général. Relevés à la relecture : l'assiette compte le relèvement au minimum
contributif ; les trimestres sont d'assurance, non de cotisation (taux de 1999 et seuil des
quinze ans peut-être surestimés) ; une naissance en AAAA se lit au 1er janvier ; un
mariage non dit ne bloque pas. Questions ouvertes du dossier (barème de 1999 pour les majorations en cours,
premier versement de 1973 à 1975) : sans effet sur ce qui est servi ici.
