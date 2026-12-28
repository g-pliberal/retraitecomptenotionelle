# Les comptes de ceux qui paient : aucun régime de plus, une allocation de la Sacem (action 193, 28 décembre 2026)

Le matin, une ligne d'une liste de la Cnav, suivie dans les comptes de l'Assemblée nationale, avait fait trouver
deux régimes fermés que nous n'avions pas. Le propriétaire a demandé de fouiller encore de cette manière : partir de
qui verse des pensions, et non des listes de régimes.

**Aucun régime de plus n'en est sorti, ouvert ou fermé.** Le compte du site ne change pas : 67 régimes en cours, 25
fermés. Le détail des lectures est à la dix-septième passe de `docs/regimes.md`.

## Ce qui entre

**Une liste officielle de plus**, la trentième (`cnav_regimes_verseurs`) : la table où la Cnav range les régimes que
peut déclarer quiconque verse une pension. Quarante-huit codes, tous avec leur fiche ou leur ligne d'inventaire.

**Une fiche neuve, `sacem_entraide`, qui ne compte pas parmi les régimes.** La Sacem inscrit d'office ses membres à
une allocation par points, payée jusqu'au décès, avec une réversion de 60 %. Ses règles sont celles d'une retraite.
Mais ni la loi ni un accord ne l'imposent à tout le métier, ce que demande `docs/definitions.md`, et ses dirigeants
la disent « non pas un régime de retraite, mais un régime d'entraide ». Elle porte donc le rôle `prestation`, comme
la prestation des sapeurs-pompiers volontaires. Le propriétaire peut préférer la compter : il suffit d'ôter ce rôle et de
dire, à `nommes_ailleurs`, d'où elle vient ; le site compterait alors 68 régimes en cours.

**Un nombre qui manquait** : 1 277 personnes touchaient, en décembre 2021, une pension de l'électricité ou du gaz
d'Afrique du Nord, dont 754 veuves, veufs ou orphelins (comptes de leur caisse, note 6). La fiche cherchait ce nombre
au budget de l'État et au Sénat, qui ne le donnent pas.

## Ce qui ne donne rien, pour ne pas le refaire

L'État (comptes et rapports de 2025, annexe « Pensions » de 2027), trente-sept établissements publics, les communes en
2025, leurs syndicats et leurs régies de 2019 à 2025, la Ville de Paris, les trente et un organismes de l'aide de
100 euros de 2022, le répertoire des entreprises et celui des associations.

Le répertoire des entreprises ne prouve rien par lui-même : il garde « actives » des caisses que l'Arrco a absorbées
depuis longtemps. Treize caisses d'entreprise que la liste de 2010 n'a pas y sont nommées ; la fiche
`caisses_entreprise_fermees` répond pour elles.

## Ce qui reste

- De la Sacem : combien de personnes elle paie, la valeur de son point et la date de création du régime. Son site
  refuse nos lectures ; le rapport de gestion du régime est présenté chaque année à l'assemblée de ses membres.
- La caisse de retraite des ministres protestants, à Paris : active au répertoire, sans texte au Journal officiel, et
  sans preuve qu'elle paie encore.
- Cinq prestations de la table à déclarer dont le payeur n'est pas nommé (« retraite RGE », « ex ECFM », « régie
  d'électricité de la Vienne », deux complémentaires du « CEA ») : sans doute à la caisse des électriciens et gaziers.
- Les comptes qui n'ont pas pu être ouverts : l'Enim, les caisses de la RATP et de la SNCF, la Banque de France, la
  caisse des électriciens et gaziers après 2021. Ceux du CNRS, de Voies navigables de France et de l'université
  Clermont Auvergne sont des images.
- Les comptes des hôpitaux, des chambres de commerce et des caisses d'outre-mer n'ont pas été lus un à un.

Tests : `tests/test_listes_officielles.py`, `tests/test_page_caisses.py`, `tests/test_bloc_caisse.py`.
