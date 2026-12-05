# L'IRCEC : le versement unique des petites pensions du RAAP

**La demande.** Les cas 2 et 3 du dossier de l'IRCEC (passage de relais du
5 décembre) : règle 1, sans décision du propriétaire. Sur Opus 5.5, relu sur
Fable 5.2. Aucun autre chantier ne touchait l'IRCEC.

**Le texte.** Arrêté du 21 novembre 2013 (JORFARTI000028254004), annexe,
depuis 2014 : au RAAP, la liquidation demande « au moins 30 points »
(article 27) et le versement forfaitaire unique « se substitue à la pension »
(article 32), de quinze annuités au guide 2026 ; au RACL, sous 850 points,
« quinze fois le montant annuel de la prestation », sauf demande expresse de
la pension (article 23).

**Fait.** Fiche neuve `versement_unique_ircec` : rien avant 2014 (seuils
non lus, version supposée) ; depuis, deux groupes, le RAAP aux deux taux
ensemble (30 points) et le RACL (850 points). Branche IRCEC de
`verserEnCapital` (`moteur/js/droit/completer.js`) : au RAAP, la formule du
guide, points × valeur de service × 15, sans minoration ; au RACL, quinze
fois la pension annuelle. Un groupe dont un régime n'a pas tous ses points
comptés n'est pas comparé au seuil : le RACL, servi au rendement de ses
cotisations, et un RAAP dont des années le sont (la relecture sur Fable 5.2
l'a relevé : 24 points comptés plus 13 625 € au rendement seraient partis en
capital). Tests : fin de `tests/test_ircec_auteurs.py`.

**Ce qui bouge.** Né en 1960, artiste-auteur de 1982 à 1985 puis salarié,
parti en 2024 : 24 points, 227,83 € par an de RAAP ; désormais 3 417,41 €
une fois, plus de pension. Le RACL ne bouge pas.

**Reste.** Le seuil du RACL attend les valeurs de service de son point
avant 2026 (cas 3), et le plancher annuel de 85 points (20 depuis 2014) le
prix d'achat d'avant 2021. Le remboursement des cotisations du RACD sous
900 points n'est servi que sur demande : non présumé. La réversion après
un versement unique n'est pas lue : le modèle ne la retire pas.
