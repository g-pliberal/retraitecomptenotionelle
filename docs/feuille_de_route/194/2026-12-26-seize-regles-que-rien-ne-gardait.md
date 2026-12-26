# Action 194 : seize autres règles que rien ne gardait, un test chacune

Le 26 décembre 2026. Suite de `2026-12-23-neuf-regles-que-rien-ne-gardait.md` :
les seize versions suivantes de la liste, plus anciennes ou plus rares, avaient
le même défaut. On pouvait fausser leurs nombres sans qu'aucun test tiré d'un
texte s'en aperçoive.

- Enfants, dans la pension d'une mère de deux enfants : clercs de notaires en
  1991 et en 2007, fonctionnaires en 2010, électriciens et gaziers en 2009,
  RATP et SNCF en 2007.
- Seuils : la bonification des sapeurs-pompiers de 1986 à 2003 (trente ans de
  services, dont quinze de pompier), le complément agricole de 2017 à 2021
  (soixante-dix trimestres de chef), la moitié du traitement garantie à
  l'invalide à 60 %, l'arrondi des services à la Banque de France.
- Montants : le talon des navigants de 2012 à 2018, le point des directeurs de
  laboratoire au premier semestre 2007, le versement unique de l'Agirc-Arrco en
  2019, la réversion du régime général de juillet à décembre 2004, celle des
  électriciens et gaziers avant 2008.
- L'affiliation à une organisation internationale, comptée par
  quatre-vingt-dix jours en 2010.

**La preuve.** Les nombres de chaque version ont été faussés : les trente cas,
verts au repos, rougissent pour les seize versions.

**Ce qui bouge.** Rien : les tests n'ont révélé aucune erreur du modèle.

**Reste.**

- Trois de ces règles ne sont que présumées, faute de texte : les enfants à la
  RATP et à la SNCF avant juillet 2008, et la table de l'Agirc-Arrco de 2019. Le
  test garde alors l'hypothèse de la fiche ; il ne la prouve pas.
- Avant juillet 2008, le modèle sert la réversion au veuf d'une électricienne
  ou d'une gazière, quand la rédaction de 1946, la seule trouvée, ne nomme que
  la veuve. La fiche `reversion_ieg` le dit déjà ; les modifications du statut
  entre 1946 et 2008 restent à trouver.
- Les règles suivantes de la liste portent surtout sur des caisses fermées ou
  minuscules.
