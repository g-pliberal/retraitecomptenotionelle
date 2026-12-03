# Trois fiches de front : les quatre points où deux intégrations se heurtaient

**La demande.** Le 3 décembre, le propriétaire trouvait que la moindre
modification prenait des heures. L'étude du jour (document « Faire avancer
trois fiches de front ») a rejoué les envois depuis le 1er décembre comme
s'ils avaient été menés ensemble : deux intégrations de régimes différents se
heurtaient à chaque fois, toujours aux mêmes quatre endroits. Il a retenu
l'option A : les retirer.

**Fait.**

- *Les deux comptes écrits en dur.* Le nombre de régimes calculés
  (`test_axes_des_regimes.py`) devient un plancher, que la fiche qui naît n'a
  pas à relever ; le nombre d'options du menu des statuts
  (`test_web_revues.py`) se lit au registre des affiliations, une option par
  statut qu'il met au menu.
- *Les deux tirages au hasard.* Le statut s'y tirait par `random.choice` :
  qu'un statut naisse, et tous les tirages suivants changeaient. Il se tire
  désormais par hachage de rendez-vous (`tests/outils_tirage.py`), chaque
  carrière a son propre tirage, et chacune son entrée au témoin des valeurs,
  que le pilote `cles` fusionne entrée par entrée. Un statut de plus ne change
  que les places où il l'emporte (`tests/test_tirages_stables.py`). Les cent
  entrées sont figées à neuf : elles disent ce que le portage rend, sans
  autre moteur à qui le comparer, comme les deux d'avant.
- *Les cliquets des valeurs de repli et des renvois sans texte.* Ils se
  bornent régime par régime, une ligne chacun, dans
  `tests/cliquets_du_droit_date/par_regime.yaml`, posé à leurs comptes du
  jour (404 et 240 au total). Une hausse s'écrit à la ligne du régime, sa
  raison dans la note de la fiche ; la fabrique abaisse chaque ligne
  (`abaisser_cliquets.py`), et `.gitattributes` y déclare `compteurs`.
- *Les articles pivots.* Rangés par ordre alphabétique dans chaque famille,
  et `tests/test_registres_ranges.py` le tient : deux régimes ne s'ajoutent
  plus à la même fin de famille.
- *Le filet d'avant envoi* joue aussi `test_donnees.py`, la cohérence des
  registres que chaque fiche écrit, dont le manque a rougi main le jour même :
  avec plusieurs chantiers de front, un rouge en arrêterait plusieurs. Sept
  secondes de plus.

**Reste.** Les vrais croisements restent des conflits, et c'est voulu : deux
chantiers sur un même régime, ou dont l'un déplace les cas de l'autre (l'UNIRS
et la Compagnie des eaux), passent l'un après l'autre. La règle 2 du projet
est à récrire en « un seul chantier à la fois par régime et par cas témoins
qu'il déplace » ; c'est l'orchestration qui la récrit. À mesurer sur une
semaine : combien d'envois `pousser.sh` refuse encore. Mais ses refus ne
laissent aujourd'hui aucune trace : il les écrit à l'écran de la session, dans
un conteneur qui disparaît, et GitHub ne voit que ce qui part. L'historique de
main ne dit que les envois rejoués derrière ceux d'un autre. Sur une remarque
relayée par le propriétaire, et avec son accord (carte du 3 décembre,
« Oui, un relevé par conteneur »), `pousser.sh` écrit désormais chaque
tentative — un tour qui a des commits à publier, ou un refus — en une ligne :
date, hôte, branche, tête, commits à envoyer, issue (envoyé, retenu, refusé),
et la raison d'un refus. Un fichier par jour et par conteneur, sous
`/mnt/project-files/journal-des-envois/` (`POUSSER_RELEVE`), que les
chantiers ne partagent jamais ; hors d'un projet, il se tait. La suite écrit
le sien dans un dossier jetable. Le bilan se lit en réunissant ces fichiers.
