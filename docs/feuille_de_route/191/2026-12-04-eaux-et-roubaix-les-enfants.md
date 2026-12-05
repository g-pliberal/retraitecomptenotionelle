# La Compagnie des eaux et la CCI de Roubaix : les enfants à la rente et à la pension qu'elle remplace

**La demande.** Le 4 décembre au soir, le propriétaire fait continuer d'alimenter
`main` avec les écarts connus ; le relevé du jour
(`ecarts/2026-12-04-ecarts-ouverts-par-regime.md`, dossier du projet) range
en (a) les écarts A14 et A15 de ces deux régimes. Sur Opus 5.5, relu sur
Fable 5.2 ; aucun autre chantier sur ces régimes.

**Fait.** La CCI de Roubaix ne portait ni la majoration de 10 % ni la
majoration de durée pour enfants, que le décret n° 98-183 donne à la rente
(art. 5, 4° et septième alinéa ; art. 7 pour la rente différée) : ses quatre
lignes portent `majoration_enfants` et `mda`. La ligne d'avant 1991 de la
Compagnie des eaux, qui suppose à la pension la valeur de la rente qui la
remplace, les porte aussi (A14) : la Cnav impute la majoration de durée sur
la rente de l'agent « déjà retraitée au titre du régime spécial »
(49/91, § 21, 1 ; 34/98, § 2121), et la rente des pensionnés a ses
majorations (91-408, art. 10, septième alinéa).

**Ce qui bouge.** Aucun témoin. Roubaix : mère née en mars 1940, trente ans
à la chambre (120 trimestres), rien ensuite, partie à 60 ans en 2000, deux
enfants : 8 736,96 € au lieu de 7 709,08 € (136/150) ; père de trois
enfants : 770,91 € de majoration en plus. Compagnie des eaux : mère née en
1925, à la compagnie de 1955 à 1984, partie en 1985, deux enfants :
7 430,72 € au lieu de 6 556,52 € ; père de trois enfants : 655,65 € de plus.

**Vérifié.** Six cas neufs dans `tests/test_cci_roubaix.py` et
`tests/test_compagnie_generale_eaux.py`, rouges puis verts (la mère passée
au régime général, verte d'avance, garde la priorité) ; la suite rapide.

**Reste** (relevé par la relecture). La retraitée d'avant 1991 ou 1998 déjà
pensionnée du régime général : la Cnav impute la majoration à la rente
(R. 173-15), le moteur au régime général. La règle du 1er janvier 1991 et
du 1er janvier 1998 (A15), quand le moteur lit la version de la date
d'effet : rien avant 1972, rien de plus après 2004 pour un enfant de neuf
ans ; les deux demandent au moteur une date de règle propre à la ligne, un
champ de période neuf. Le congé parental (L. 351-5), validé « au même titre
que les services effectifs », compte déjà si la carrière saisie le porte à
la compagnie ou à la chambre.
