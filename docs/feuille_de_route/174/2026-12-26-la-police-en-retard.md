# Une police en retard ne déplace plus la page

**Le 26 décembre 2026**, la course de GitHub sur `e1d9c51` rougit sur le seul
`test_aucune_page_ne_se_decale_en_se_chargeant` : à l'accueil, à 1 440 points,
un CLS de 0,252. Le test passe ici, et la mise en ligne des pensions moyennes
(action 193) attendait.

## La cause

Cette fois, les polices. Elles sont préchargées, mais une page se peint sans
les attendre (`font-display: swap`) : sur une machine chargée ou une ligne
lente, le texte paraît d'abord dans la police du système, plus large. Le
bandeau y prend une rangée de plus, les titres une ligne, puis tout remonte.
Retardées ici de 800 millisecondes, elles déplacent dix-huit des vingt-deux
chargements, de 0,3 à 0,57 au bureau, de 0,02 à 0,26 sur un téléphone. Un
lecteur dont la ligne est lente le voyait donc à sa première visite.

## Ce qui a changé

- **Le test d'abord** : `test_une_police_en_retard_ne_deplace_rien` ouvre
  chaque page aux deux écrans, ses polices retenues par le serveur du test
  (`?polices=<millisecondes>`).
- **Une police de repli à leurs mesures** (`moteur/style.css`) : l'Arial du
  système, étirée à la chasse de Jost et de Public Sans et posée sur leur
  ligne. Le décalage tombe à 0,003 au plus.
- Écartée : `font-display: optional`, qui ne déplace rien non plus, mais laisse
  à la première visite toute la page dans la police du système, titres
  compris, dès que la ligne est un peu lente.
- Le test qui tenait six `@font-face` (`test_web.py`) compte celles que le
  dépôt sert, et vérifie que leurs replis ne chargent rien.

## Ce que ça ne règle pas

Sur un téléphone Android, qui n'a pas Arial, le repli est Roboto, dont la
chasse est voisine et non la même : une ligne peut encore y bouger.
