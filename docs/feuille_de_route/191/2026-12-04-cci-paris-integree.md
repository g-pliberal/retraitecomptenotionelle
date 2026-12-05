# La CCI de Paris entre au modèle : la pension du régime spécial de son personnel, jusqu'en 2005

**Reprise, au 4 décembre 2026.** L'agent de la chambre de commerce et
d'industrie de Paris a son statut. Le modèle lui sert la pension de son
régime spécial quand elle prend effet avant 2006 : 2 % par année d'avant
1998, 1,8 % depuis, sur la moyenne de ses meilleures années. Depuis 2006, ses
années vont au régime général et aux complémentaires du salarié. Restaient
trois étapes, une session chacune, sur le dossier du projet
`architecture/cci-paris/`. Les départs avant soixante ans et le titre B à
soixante ans sont faits (note `2026-12-04-cci-paris-departs-anticipes.md`).
Ensuite les enfants (majoration déjà
portée, bonifications non) et la réversion. Enfin, depuis 2006, la rente des
pensionnés de 2005 et la part que sert la chambre. Détail : cette note.

**La demande.** Le 4 décembre, le propriétaire demande d'intégrer en priorité les
régimes préparés dans les fichiers du projet et absents de `main`. Le
recensement du matin
(`architecture/integration-des-fiches/hors-de-main-2026-12-04.md`) range la
CCI de Paris parmi les trois chantiers prêts sans décision : son dossier dit
qu'aucune des lectures à confirmer ne justifie d'attendre. Sur Opus 5.5 ;
aucun autre chantier ne touchait ce régime.

**Fait.** Le statut `agent_cci_paris` : le régime spécial de 1949 à 2005, le
droit commun du salarié avant et après. Le fichier du régime en dix lignes au
jour (règlement de 1997 au Bulletin officiel n° 98/01, modifié en 1999 et
2001) : taux plein de 80 % en quarante annuités, 2 % l'annuité d'avant 1998
et 1,8 % depuis (`annuites_au_taux_de_leur_annee`, 160 et 177,78 trimestres)
; l'indice moyen des 1,5 meilleures années en 1998, puis des 2, 3, 4 et 5 ;
le titre A à soixante ans après seize à vingt ans de service selon la
génération, le titre B à soixante-cinq ; la majoration pour enfants et son
coefficient de 0,95 à 0,75 ; les cotisations de 1991 à 2005, lues, et la
supposée d'avant. Au moteur : les salaires de référence en meilleures années
d'un règlement (`meilleuresAnneesDuReglement`, `liquider.js`), la fraction
d'année pesant la meilleure des suivantes ; les régimes fermés au droit
commun (`REGIMES_FERMES_AU_DROIT_COMMUN`, `coordonner.js`), qui rétablissent
les années de la chambre au régime général et aux complémentaires d'une
pension prise depuis l'extinction du régime, au 1er janvier 2006 (décret n°
2006-1748). La durée requise des annuités garde ses décimales (`regimes.py`).
Deux fiches neuves, `cci_paris_droit_a_pension` et
`cci_paris_calcul_de_la_pension`, approchées ; la version `regime_special` de
`cci_paris_transfert_2006` passe lue.

**Ce qui bouge.** Aucun témoin existant : le statut est neuf. Né en janvier
1940, à la chambre de 1965 à 1999 à 75 % du plafond, parti à soixante ans en
février 2000 : le modèle le simulait en salarié du privé, 6 991,73 € par an
(régime général décoté à 28,75 %, Arrco abattu) ; il sert 13 679,76 € de
pension du régime spécial (139,2 trimestres équivalents sur 160, 69,6 %).

**Vérifié.** `tests/test_cci_paris.py`, dix cas, vus rouges puis verts ; la
suite rapide, hors des pages et du tableau de bord que la fabrique de GitHub
refait. Relu sur Fable 5.2 : « publiable après corrections ». Corrigés : la
fin du régime au 1er janvier 2006 dans les deux fiches neuves (version
`regime_ferme`) ; l'appui des complémentaires sur l'article 70, IV, et non le
III, qui n'affilie que depuis 2006 ; les renvois à des fiches qui n'existent
pas encore ; la date d'effet du décret n° 98-758, lue. Déclarés, à corriger
aux étapes suivantes : la majoration pour enfants servie à tort au titre B (+
8,1 % pour trois enfants) ; les quarante annuités bornées en taux et non en
nombre (80 % au lieu de 79 % au plus pour 35 annuités d'avant 1998 et 7
depuis) ; les années de la chambre sans salaire, non rétablies depuis 2006 (6
350,08 € de régime général au lieu de 6 723,61 €) ; la complémentaire
reconstituée du seul non-cadre ; l'agent né en fin d'année, dont la pension
prend effet l'année suivante, que la ligne juge à la durée de la génération
d'après.

**Reste, et approché.** Le plancher de l'indice 373 et le plafond de l'indice
1 098, faute de la série du point parisien ; le plafond de 80 % de la
dernière rémunération ; la durée du titre A des mères ; la revalorisation par
le point des actifs ; le règlement d'avant 1998 et les taux d'avant le 1er
février 1991, supposés ; les quatre fiches du dossier qui restent à poser
(départs anticipés, enfants, réversion, revalorisation).
