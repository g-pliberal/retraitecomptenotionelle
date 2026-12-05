# La Compagnie générale des eaux : la majoration de durée pour enfants à la rente, la retenue de 1987 relue

**La demande.** Dans la nuit du 3 au 4 décembre, le propriétaire fait reprendre deux
restes de la note de l'intégration
(`2026-12-03-compagnie-generale-eaux-integree.md`) : la retenue de 1987 et la
majoration de durée pour enfants de l'article 10, 4°, du décret n° 91-408.
Sur Opus 5.5, relu sur Fable 5.2 ; aucun autre chantier sur ce régime.

**La retenue de 1987 : le texte est clair, le modèle ne sait pas l'écrire.**
L'arrêté du 29 juin 1987 (fac-similé du JO du 30 juin 1987, p. 7028) donne
« une retenue de 7,7 p. 100 », « relevé exceptionnellement de 0,2 p. 100
pendant la période comprise entre le 1er juillet 1987 et le 30 juin 1988 »,
ses dispositions s'appliquant aux traitements de cette seule période
(article 2) : 7,9 % dès le 1er juillet 1987, que l'arrêté du 21 juin 1988
reconduit. Rien d'ambigu, mais une ligne de cotisation se borne au
1er janvier (`axes.py`, « jusqu'au passage au jour ») : le taux de 1987 est
celui du 1er janvier, 7 %, comme partout ailleurs. La correction attend
l'action 182 (les taux au mois près) ; la ligne du fichier le disait déjà.
Le taux du premier semestre 1987, 7 % ou 7,7 % d'un arrêté non publié, reste
inconnu.

**La majoration de durée : faite.** La durée de la rente compte les
majorations de L. 351-4 « telles qu'elles seraient accordées par
l'assurance vieillesse du régime général » (art. 10, 4°), sous réserve
qu'aucun autre régime ne les compte ; la Cnav les impute à la rente de la
mère qui n'a « jamais cotisé au régime général », à la pension de celui-ci
sinon (49/91, § 21). Le moteur ne les retirait pas aux régimes spéciaux,
contrairement à ce que disait la note de l'intégration : le fichier du
régime ne les déclarait pas. Les trois lignes de liquidation depuis 1991
portent `mda` ; `majorationPourEnfants` (`compter.js`) donne la majoration
au régime général d'abord, à un autre régime aligné ensuite, à un régime
spécial en dernier (défaut trouvé par la relecture : la rente la prenait à
la MSA quand la compagnie était la dernière affiliation).

**Ce qui bouge.** Aucun témoin. Née en mars 1935, à la compagnie de 1955 à
1980, rien ensuite, partie à 60 ans en 1995, deux enfants : 8 544,82 € de
rente (120/150) au lieu de 7 405,51 € (104/150) ; trois enfants :
9 114,48 € plus 911,45 € de majoration de 10 %. La durée tous régimes
compte aussi ces trimestres, ce qui relève le taux d'une autre pension de
la mère sans régime général. Passée au régime général, la rente ne bouge
pas.

**Vérifié.** Trois tests neufs dans `tests/test_compagnie_generale_eaux.py`,
vus rouges puis verts (le second, la mère passée au régime général, était
vert d'avance : il garde la priorité) ; la suite rapide, les tests des
données et des enfants.

**Reste.** Le congé parental (L. 351-5), que le 4° vise aussi ; la
majoration des titulaires d'une pension au 31 décembre 1990 (49/91, § 21,
1), dont la ligne supposée d'avant 1991 ne la porte pas ; la règle du
1er janvier 1991 que 49/91 applique, le moteur lisant celle de la date
d'effet (six trimestres au lieu de rien pour un enfant de moins de neuf ans
après 2004, cas marginal) ; la même règle pour la CCI de Roubaix (34/98,
§ 212), hors de ce chantier ; la retenue de 1987, à l'action 182.
