# La Compagnie générale des eaux entre au modèle : la rente du régime général

**La demande.** Le 3 décembre, neuvième des fiches préparées hors du dépôt que
le propriétaire fait intégrer une à une, après la CARCOM : le régime spécial de la
Compagnie générale des eaux (dossier du projet
`architecture/compagnie-generale-des-eaux/`, préparé le 24 novembre, complété
le 29 par les fac-similés du JO). Sur Opus 5.5, relu sur Fable 5.2 ; aucun
autre chantier ne touchait les fichiers communs, `main` vert sur `d1e8272`.
Le règlement des retraites d'avant 1991, cherché encore le 3 décembre, reste
introuvable : seule la rente, qui ne lui doit rien, est intégrée.

**Fait.** Le statut `agent_compagnie_generale_eaux` : de 1930 à 1990 au
régime `compagnie_generale_eaux`, depuis 1991 au régime général et à l'Arrco
comme le salarié non cadre (loi n° 91-73, art. 17, I). Le fichier du régime,
au format de la note 0009 : forfaitaire, 9 855,83 € (64 650 F) au millésime
1991 pour cent cinquante trimestres, en cent-cinquantièmes au-dessous, sans
décote (décret n° 91-408, art. 10 et 12), à soixante ans puis à l'âge légal
du régime général, par génération depuis 2011 ; retenue de l'agent seule,
7 % de 1984 à 1987, 7,9 % en 1988, 8,9 % depuis 1989 (arrêtés de 1984 à
1988, lus au fac-similé), l'allocation de la compagnie n'étant pas publiée.
Au moteur, la rente rejoint `FORFAITS_REVALORISES_COMME_LES_PENSIONS`
(`liquider.js`) et `REGIMES_REGLE_GENERALE` (`revalorisation.js`), comme
celle de la CCI de Roubaix : revalorisée par les coefficients des pensions
du régime général « parus postérieurement au 1er janvier 1991 » (83/91,
§ 125), non par les prix. Elle est servie à côté de la pension de droit commun, ses
trimestres comptent pour le taux plein (49/91, § 12) ; différée « quelle que
soit la durée de leurs services » (83/91, § 121). La fiche
`compagnie_generale_eaux_transfert_1991`, celle du dossier, passe
`approchee` ; ses sept exemples de la Cnav restent au dossier, l'oracle ne
sachant rejouer ni des périodes au jour ni leurs quatre grandeurs.

**Ce qui bouge.** Aucun témoin existant : le statut est neuf. Ce que le
modèle servait faute de statut, saisi en salarié du privé à 80 % du plafond,
et ce qu'il sert : né en mars 1935, à la compagnie de 1955 à 1990, au régime
général de 1991 à 1994, parti à 60 ans en avril 1995 : 10 253,79 € de rente
(144/150) et 983,38 € de régime général au taux plein, 11 237,17 € de base
contre 8 620,62 € ; l'Arrco tombe de 2 600,10 € (avec l'Unirs) à 330,13 €,
faute du complément de la compagnie. Payé 40 % du plafond : 10 857,67 € de
base contre 5 661,35 €. Né en 1940, dix ans à la compagnie puis au privé,
pension en 2000 : 3 038,27 € de rente et 7 595,10 € de régime général,
10 633,37 € contre 9 493,88 €.

**La relecture.** Sur Fable 5.2, elle a trouvé, et la session a corrigé,
chacun par son test : la rente servie recomptait le coefficient daté du jour
d'effet, déjà mis au forfait à la liquidation, parce qu'un régime de famille
`special` passait par la règle des régimes spéciaux avant celle du régime
général (`PensionServie.coefficient`, `revalorisation.js`) ; né en décembre
1930, effet au 1er janvier 1991, 10 103,57 € servis fin 1991 au lieu de
9 934,68 €. Le défaut touchait aussi la rente de la CCI de Roubaix, déjà
publiée, corrigée du même geste (effet au 1er janvier 1998 : 1,011 de trop).
La majoration de 10 % pour trois enfants, que la rente porte (art. 10,
septième alinéa ; 83/91, § 1121 D) : 1 025,38 € par an au cas ci-dessous,
père de trois enfants. La citation de la borne de revalorisation (83/91,
§ 125, et non 49/91, § 28) ; le statut fermé aux entrants de 1991 ; l'Arrco
d'après 1990 marquée comme hypothèse.

**Vérifié.** `tests/test_compagnie_generale_eaux.py`, treize cas rouges, puis
verts ; la suite rapide, les tests des données, des cliquets et du site.
Deux cliquets relevés, comme pour la CCI : les valeurs de repli, de 400 à
402, et les renvois sans texte, de 237 à 238 (l'âge légal par génération) ;
les régimes calculés, de 83 à 84 ; les rédactions sans statut abaissées de
9053 à 9051 (D. 173-1 à D. 173-4 rattachés).

**Reste.** Le règlement des retraites de la compagnie jusqu'en 1990 : la
pension d'avant 1991, supposée égale à la rente ramenée par les prix, sans
la condition de quinze ans ni la coordination du partant ; l'allocation de
la compagnie, qu'il faudrait aux comptes notionnels. L'accord d'entreprise
et la « caisse chapeau » qui servent le complément depuis 1991, non servi ;
l'avenant cadres du 24 septembre 1991. La durée de date à date, le temps
partiel (49/91, § 12, contre l'exposé de 2025) ; la réversion de la rente,
qu'aucune fiche de réversion ne nomme (servie à zéro, motif `non_portee`) ;
la majoration de durée pour enfants, que le moteur retire aux régimes
spéciaux quand l'article 10, 4°, la donne à la rente ; la retenue de 1987,
dont l'arrêté du 29 juin 1987 se lit 7,9 % dès le 1er juillet ; la
revalorisation de 2020 par tranche, qui lit la rente seule ; la région lyonnaise, sortie en 1971, à
saisir en salarié du privé.
