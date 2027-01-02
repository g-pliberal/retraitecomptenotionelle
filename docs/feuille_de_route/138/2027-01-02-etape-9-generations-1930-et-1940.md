# Étape 9, suite : les générations 1930 et 1940, et la maladie d'avant 1980

**La demande.** Le propriétaire attendait plus d'écart entre les générations du
bilan d'une vie, et demandait si le salaire net y était bien le net. Le 2 janvier
2027, il a voulu les générations 1930 et 1940, puis envoyé deux graphiques
attribués au COR : un « taux de récupération » de 400 % pour la génération 1930 à
125 % pour celle de 2000, et des cotisations de 15 % du brut en 1975 à 28 % en
2025.

**Ce qui était faux.** La cotisation maladie du salarié du privé, avant 1980. De
1967 à 1979, les deux colonnes de l'IPP sont deux étages qui s'ajoutent, et le
modèle n'en prélevait qu'un sous le plafond : 2,5 % au lieu de 3,5 % en 1968, 1 %
au lieu de 5,5 % à la fin de 1979. Avant octobre 1967, il prolongeait les taux de
1967 ; la cotisation d'assurances sociales ne portait que sur le salaire sous le
plafond, et sa maladie en est désormais ce que la vieillesse laisse. Cette
cotisation, née le 1er juillet 1930, était prise dès janvier.

**Ce qui est prouvé.** La maladie du salarié est, sous le plafond et au-delà,
celle que l'Insee publie de 1968 à 2017 ; avec la vieillesse, elle fait avant
octobre 1967 le taux que publie la Cnav. Le cas type n° 2 du COR, rebâti pour les
générations 1940, 1945 et 1950, a le rendement brut que le COR publiait en juin
2025, à 0,16 point près. Nos taux de cotisation retraite sont ceux du second
graphique, à un point près environ.

**Ce qui est estimé.** Le partage de la cotisation d'assurances sociales, avant
octobre 1967 : 8,5 points sur 21 à la vieillesse. Aux 9 % que la circulaire
ministérielle n° 72 SS du 14 décembre 1967 lui donne de 1947 à 1966 (écart n° 14
de l'action 175), un euro cotisé par la génération 1930 rendrait 2,11 € au lieu
de 2,20 €, par celle de 1940, 1,66 € au lieu de 1,67 €. Le COR ne publie rien
avant la génération 1940. La courbe du premier graphique n'a été retrouvée dans
aucun des rapports du COR lus ; notre calcul pour le cas type n° 2 en est proche
en euros constants, sauf vers 1940 et 1950, où elle est plus haute.

**Ce qui bouge.** Aucune pension. Au salaire moyen, le net de 1950 fait 94,0 % du
brut au lieu de 95,1 %, celui de 1979, 87,3 % au lieu de 91,1 %. Sur sa vie, le
non-cadre né en 1948 touche 1 490 893 € de salaires nets, 5 734 € de moins ; né
depuis 1965, rien ne change. Le tableau de la page Simuler a les deux générations
et une colonne en euros constants, comme `scripts/cycle_de_vie.py --bilan-vie`.
Un euro cotisé par ce non-cadre rend 2,20 € s'il est né en 1930, 1,67 € en 1940,
1,10 € en 2005 ; en euros constants, 3,09 €, 2,18 € et 1,38 €.

**Ce qu'on ne montre pas.** Une génération entrée avant que son statut existe,
ou dont plus d'un dixième des cotisations vient d'un forfait mal connu : les
règles et les métiers sont dans `docs/limites/5-ante-ter-net-et-brut.md`,
réserve 5.

**Ce qui reste.**

- Lire au Journal officiel les arrêtés qui partageaient la cotisation entre ses
  risques, dont l'index n'a que le titre : 1944 (JORFTEXT000000251180), 14 mai
  1945 (…467798), 1er avril et 10 septembre 1946 (…250846, …286071), 13 février
  1947 (…468282), 5 janvier 1948 (…793706), 23 mars 1959 (…471401), 29 avril 1960
  (…801077), 17 avril 1961 (…839337), 10 janvier 1963 (…626598), 25 mars 1964
  (…623849), 23 février 1965 (…441207), 6 février et 17 octobre 1967 (…667098,
  …663176). Ils remplaceraient l'estimation par le taux du texte.
- Les forfaits de la CAVP, de la CNBF et de la CARCDSF, lus depuis 2008, 1978 et
  1980 et ramenés par les prix en deçà : celui du pharmacien prendrait 61 % d'un
  salaire moyen de 1952. Un chantier à part, qui changerait la cotisation de ces
  métiers dans tout le simulateur.
- Ce que la série de la maladie ne distingue pas, les plus de 65 ans et les
  statuts hors du régime général, est dit en tête de
  `data/reference/legislation/prelevements_historiques.yaml`.
