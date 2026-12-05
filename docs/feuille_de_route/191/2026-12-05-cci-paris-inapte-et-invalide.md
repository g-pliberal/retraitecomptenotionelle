# La CCI de Paris : l'inapte et l'invalide

**Fait.** Suite de l'écart A16 de la liste du 4 décembre : le règlement de
1997 (BO n° 98/01, p. 28), titre A, article 3, ouvre à l'agent « physiquement
inapte à l'emploi qu'il occupe et qui satisfait aux conditions du titre A » le
départ « à taux plein » dès cinquante-cinq ans ; l'article 4, à l'invalide de
deuxième ou troisième catégorie, une pension « à jouissance immédiate » sans
« minimum d'années de service ». Au moteur, `ouvrir.departsDuReglementCciParis`
ajoute ces deux voies, sans abattement, dès le 1er janvier 1998 ;
`invaliditeDeLaChambre` lit la pension d'invalidité de la saisie, de catégorie
dite, commencée à la chambre. L'inaptitude de la saisie tient lieu de celle
que constate le médecin-chef.

**Ce qui bouge.** Aucun témoin. Né en janvier 1944, à la chambre de 1977 à
1998, inapte, parti à cinquante-cinq ans : le modèle refusait la liquidation
(9 655,95 € à soixante ans) ; il sert 9 068,63 € dès février 1999. Né en
janvier 1950, quinze ans à la chambre, invalide de deuxième catégorie en
janvier 2000 : 6 205,68 € dès février 2000, au lieu d'attendre soixante ans.

**Vérifié.** `tests/test_cci_paris.py`, douze cas neufs, vus rouges puis
verts ; la suite rapide. Relu sur Fable 5.2 : « publiable après
corrections », toutes faites (catégorie dite seule, la présomption jugeant le
travail à l'âge de la substitution ; invalidité commencée hors de la chambre
l'année d'après ; l'inapte à cinquante-sept ans sans les 10 % ; âges exacts ;
approximations de la fiche).

**Approché, et reste.** La borne de la pension de retraite et de la pension
d'invalidité à la rémunération nette d'avant l'invalidité, et la pension
refaite à soixante ans avec les années d'invalidité, demandent la pension
d'invalidité du régime maladie de la chambre, que le modèle ne sert pas : la
borne mordrait, en ordre de grandeur, dès quinze ans de service. Non portés
non plus : la pension qui complète la rente d'accident du travail, la
cessation progressive d'activité, l'interdiction de cumul.
