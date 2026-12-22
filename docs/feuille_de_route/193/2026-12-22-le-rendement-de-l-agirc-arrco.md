# Ce que rapportent 100 € cotisés à l'Agirc-Arrco

Un oubli du plan de l'évaluation du dossier de GPT, corrigé après le lot 4
(22 décembre 2026). La fiche annonçait 5,69 € de pension par an pour 100 €
cotisés, et une mise récupérée en 17,6 ans. C'est 4,47 €, et 22,4 ans. Aucune
simulation de contrôle ne bouge : la phrase se trompait, pas le calcul.

**Ce qui manquait.** La fiche ne retirait que le surplus du taux d'appel. Depuis
2019, la contribution d'équilibre général, 2,15 % sous le plafond, s'ajoute aux
7,87 % appelés et n'achète aucun point. Sur 10,02 % versés, 6,20 % en
achètent : 100 × 6,20 / 10,02 / 20,1877 × 1,4587 = 4,47. La page « Droits non
cotisés » le disait déjà ; la fiche lit maintenant les mêmes taux
(`frontiere_contributive.yaml`, champ `sous_plafond` du paquet).

**Ce que publie la caisse.** Un rendement de 5,61 % pour 2025 (« Chiffr'Agirc-
Arrco », édition 2026, p. 14) : la valeur du point de l'année d'avant, divisée
par son prix et par le taux d'appel, sans la contribution. La fiche donne les
deux nombres et dit d'où vient l'écart.

**À savoir.** La phrase vaut sous le plafond, 4 005 € par mois en 2026.
Au-dessus, 100 € rapportent 4,99 €, les deux contributions d'équilibre
comprises. Aucune contribution de ce genre n'a été trouvée aux sept autres
fiches qui donnent un rendement : Ircantec, RAFP, Cipav, dentistes, médecins,
vétérinaires, avocats.

**Au passage.** `caisses/index.html` était encore sur `main` après le lot 4 : le
rebasage de l'envoi garde les fichiers fabriqués de `main`, y compris celui qu'un
commit supprime. La page est retirée, et un test refuse toute page servie hors
du site.

Tests : `tests/test_page_caisses.py`, `tests/test_pages_en_dossier.py`.
