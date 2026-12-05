# Les chemins de fer secondaires, cinquième lot : la revalorisation de la caisse

**La demande.** Après les lots 1 à 4 (dernier : f58d39d), la revalorisation propre de
la caisse jusqu'en 1992, selon le texte (règle 1) ; aucun autre chantier sur ce
régime. Sur Opus 5.5, relu sur Fable 5.2. La course GitHub du lot 4 a été annulée,
dépassée par l'envoi suivant ; le rouge du contrôle Z3 vient de
`fonctionnaires_pacifique.yaml` et `organic_conjoints_batiment.yaml` (renvois cités
sans `id`), pas de ce régime.

**Le texte.** Arrêtés de révision du 11 avril 1957 au 23 mars 1992 : « les pensions
liquidées avec entrée en jouissance antérieure au 1er janvier » de l'année sont
multipliées par le rapport du salaire moyen des réseaux (1,10 en 1956 … 1,112 en
1983), puis par deux fractions par an (arrêté du 30 décembre 1983 et suivants) ;
aucune en 1954 ni 1955, le rapport de 1954 sur 1953 étant dans la nouvelle
liquidation (décret n° 55-1513) ; depuis le 1er octobre 1992, la Cnav sert les
pensions « dans les mêmes conditions » que le régime général (L. 715-1).

**Fait.** `PensionServie._cheminsDeFerSecondaires` (moteur/js/revalorisation.js) lit
les `coefficients` des versions de la fiche `revalorisation_chemins_fer_secondaires`,
que `FichesDatees` charge désormais (les bornes de 1954 et d'octobre 1992 sont celles
des versions, aucune date dans le code) ; la date d'effet est exclue partout. Avant
1954, la série du régime général jusqu'au 31 décembre 1953, approximation déclarée.
Sept tests, valeurs tirées des arrêtés.

**Ce qui bouge.** Pension de 5 546 € entrée en jouissance le 1er février 1980 :
au second semestre 1992, 11 395 € (× 2,0547) au lieu de 11 149 € (× 2,0103, série
du régime général, qui comptait son 1,064 de juillet 1980) : +2,2 %. Entrée en juin
1954 : rien jusqu'en 1956, au lieu du 1,09 d'avril 1955. Les témoins du régime (nés en
1925 et 1935) peuvent bouger par leur pension d'aujourd'hui.

**La relecture** (Fable 5.2) : la date d'effet était encore incluse après octobre
1992 ; l'écart chiffré de la fiche et une docstring étaient faux ; deux cas sans
test. Corrigé sous trois tests.

**Reste** : la réversion ; la part des employeurs ; les coefficients de 1984 à 1992 ;
le champ de saisie de la catégorie ; les indemnités de cherté de vie et la nouvelle
liquidation de 1954 des pensions prises avant 1954.
