# 191 : buralistes, les points d'avant 2005 aux vraies tranches de chaque arrêté

Cette note corrige celles du 6 décembre (`2026-12-06-ravgdt-points-d-avant-2005.md`)
et du 22 décembre (`194/2026-12-22-controle-z3-des-buralistes.md`), qui disaient
les tranches d'avant 2005 introuvables : elles étaient au dépôt depuis le 29
novembre, transcrites du Journal officiel. Quinze rédactions de l'article 15,
de 1963 à 1996, couvrent les exercices de 1963 à 2004.

- **Les points** (`pointsTabac`, `moteur/js/droit/acquerir.js`) se comptent en
  francs, aux tranches de l'exercice. La règle des petites remises (sous 500 F
  en 1963, la moitié plus 250 F) vaut jusqu'en 1974 ; un exercice sans remise
  ne donne rien.
- **Le coefficient de référence** (article 14), qui tient lieu de prix d'achat
  du point, n'est publié nulle part : il est estimé. L'ancien compte ramenait les
  3,59 € de 2005 par les prix de toute la consommation ; le texte dit « en
  fonction du prix moyen de vente au détail des tabacs ». Jusqu'en 1975 : 1 F en
  1962 (article 19), puis le prix du tabac de l'Insee
  (`macro/prix_du_tabac.csv`). Depuis 1976, où le taux moyen des remises entre
  dans la formule : 23,55 F en 2005, ramenés par le même prix. Le raccord laisse
  environ 15 % que rien n'explique.
- **La valeur du point servie avant 2006** avait le même défaut : 1,63 F en 1963
  quand l'article 17 dit 1 F. Elle suit les limites des tranches, que l'article
  18 permet de relever quand elle varie : depuis 1 F jusqu'en 1980, en remontant
  de 1,99 € (2006) depuis 1981, où la formule change de fenêtre. La formule de
  l'article 17 la recoupe à 13 % près de 1972 à 1987.
- **La fiche du régime** disait les points achetés par la cotisation : ils se
  comptent sur les remises. Le renvoi cite l'article 14 de 1963, et l'écart
  attendu du contrôle Z3 disparaît.

**Exemple.** Un gérant né en 1950, quarante ans (1975 à 2014) aux remises d'un
débit moyen (2 450 € en 1975, 24 200 € en 1995, 41 700 € en 2004 ; calcul : la
dépense de tabac de l'Insee, le taux des remises, le nombre de débits), parti à
65 ans : 7 652,62 € par an au lieu de 4 390,55 €. Dix exercices de 1995 à 2004 à
20 000 €, née en 1961 : 1 137,10 € au lieu de 735,74 €. Très grosses remises :
200 000 € par an sur les mêmes dix ans, 3 489,17 € au lieu de 3 824,66 €.

**Recoupement, en ordre de grandeur.** L'allocation moyenne de 2016 est de
2 163 € (amendement n° 1189 au PLFSS 2018) ; pour les 37 696 pensionnés de 2022,
environ 82 M€. Un compte grossier (gestion uniforme de 30 à 64 ans, débit moyen,
sans réversion, ni prorata sous quinze ans, ni capital) donne 114 M€ avec le
nouveau compte et 54 M€ avec l'ancien. Le prorata et les capitaux
baisseraient les deux, la réversion les relèverait : le recoupement dit seulement
que le nouveau compte est plausible, et l'ancien plutôt bas.

La relecture par un second Opus 5.6 a trouvé les points justes, et la valeur du
point trop basse depuis 1981 : corrigée, comme les phrases qu'elle a relevées.

Seuls bougent les témoins `statut_gerant_debit_tabac`. **Reste** : la série du
coefficient (1963-2004) et celle de la valeur du point (1964-2005), que la Caisse
des dépôts a seule ; le plafond de remises de la cotisation avant 2006 ; les
services d'avant 1963.
