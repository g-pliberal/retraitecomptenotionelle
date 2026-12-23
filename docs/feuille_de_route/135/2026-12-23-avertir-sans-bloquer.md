# Ce qui avertit sans bloquer : la forme des textes et le délai des lois modifiées

*23 décembre 2026.*

Le propriétaire demandait si tant de tests étaient utiles. Le relevé des
courses du 1er au 23 décembre : 89 rouges lisibles, dont 22 de pure forme (un
texte trop long, une tournure), et l'alarme des quatorze jours, rouge six
nuits de suite sans qu'aucun envoi en soit la cause. Il a décidé qu'ils
avertissent, sans plus arrêter les envois.

`tests/conftest.py` nomme ces tests dans `AVERTISSENT` : leur assertion
manquée se rend en échec attendu, reprise en fin de suite et en annotation sur
GitHub. Une erreur d'exécution des mêmes tests bloque toujours, et tout le
reste aussi. `tests/test_avertissements.py` le tient.

L'alarme de `noyau/textes.py` est coupée en deux : `retards()`, le délai de
quatorze jours, avertit ; `dette()`, le cliquet des lois sans réponse, bloque
toujours, sans quoi une réponse retirée passerait inaperçue.

Restent bloquants, parce qu'ils ne sont pas de forme : l'information cachée
dans une infobulle (accessibilité), et l'extrait cité qui a quitté la page (il
garde les vérifications des affirmations).
