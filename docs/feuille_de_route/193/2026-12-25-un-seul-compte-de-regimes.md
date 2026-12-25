# Un seul compte de régimes sur tout le site, et une liste arrêtée (25 décembre 2026)

Le propriétaire : « à chaque fois qu'on cherche, on a une liste différente, j'ai
l'impression qu'on n'avance pas ». Il avait deux raisons de le penser.

**Les pages ne comptaient pas la même chose.** L'accueil annonçait 127 régimes,
dont 89 calculés, et la page des régimes 63. Les 127 étaient les lignes de
l'inventaire, disparus compris ; les 89, les régimes que le simulateur calcule :
57 des 63 en cours, 23 fermés ou disparus et 9 parts de régime. Un seul compte
désormais, celui des 63 régimes en cours, tiré des fiches par une seule fonction,
`comptesDesRegimes` :

| Page | Avant | Après |
|---|---|---|
| Accueil | « recense 127, actuels et disparus, et en calcule 89 » | « recense 63 et en calcule 57 ; 19 autres, fermés, versent leurs dernières pensions » |
| Accueil, le tableau | « des trimestres, et 89 barèmes différents » | « des trimestres, et les règles de 63 régimes » |
| Méthode | « 127 régimes recensés, dont 89 calculés » | « 63 régimes recensés, dont 57 calculés » |
| Droits non cotisés | « 86 régimes sur 89 » annoncent la réversion | « 56 des 57 régimes en cours que le simulateur calcule » |
| Régimes, l'inventaire | « 127 régimes » | « 127 lignes » |

Méthode disait aussi que les 89 régimes du catalogue seraient fondus en un seul :
faux, les disparus n'y entrent pas. Elle ne donne plus de nombre.

**La liste bougeait vraiment.** Du 8 au 25 décembre, deux passes y ont ajouté neuf
régimes et n'en ont retiré aucun. Ceux dont le nombre de pensionnés est connu en
paient 13 022, sur 17,3 millions de retraités. Aucune liste officielle n'est
complète et chacune compte à sa façon : chaque recherche en ouvrait une autre.
Mise à l'épreuve de trois listes jamais ouvertes, la nôtre n'y manquait que deux
noms : la chambre de commerce de Toulon, dont aucun texte ne dit le régime, et les
géomètres, passés à la Cipav en 2000 (`docs/regimes.md`). Elle est donc arrêtée ;
`docs/definitions.md` dit quand elle se rouvre.

**Choix fait, à défaire si le propriétaire en juge autrement** : l'arrêt de la
liste, qui lui a été annoncé le même jour.

**Reste.** La fiche `cantonniers_etat`, à vérifier sur le site de la Caisse des
dépôts, fermé jusqu'au 27 décembre.

**Aucune simulation ne bouge.** Test :
`test_chaque_page_du_site_compte_les_memes_regimes`, qui lit les dix pages.
