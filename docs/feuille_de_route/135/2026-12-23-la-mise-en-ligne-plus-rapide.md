# La mise en ligne plus rapide

**Le 23 décembre 2026, la demande.** Le propriétaire : « Il faut rendre la mise en
ligne d'une modification plus rapide. C'est trop lent là. »

**Où part le temps.** Cinq courses de `tests.yml`, du 23 décembre. La fabrique
tient de 4 à 13 minutes ; la suite, de 9 à 13, à la mesure de sa tranche la plus
longue ; la publication et le déploiement, une minute et demie. Et un envoi
qu'un autre suit ne part pas en ligne : celui de 6 h 32 UTC, vérifié à 6 h 58, a
attendu la course suivante, et le site n'a changé qu'à 7 h 22.

**Les écrans, une seule fois.** La tranche la plus longue (10 min 30) portait
`test_ecrans.py`. La visite du site par Chromium y était gardée par processus :
les quatre processus de pytest jouaient chacun la même, côte à côte. Elle se
découpe maintenant par écran, et chacun prend un morceau que personne ne joue,
puis relit les autres (`partager`) ; un morceau qui échoue échoue pour tous. De
même pour les styles, les gestes et `test_adresses_navigateur.py`. Sur quatre
cœurs, `test_ecrans.py` passe de 166 à 71 secondes, sans un contrôle de moins.

**Mesuré sur GitHub.** La course de `7559890` : la tranche la plus longue passe
de 630 à 362 secondes, mais l'envoi met encore seize minutes à paraître. Une
tranche a perdu deux minutes et quart à attendre le miroir du panorama de la
DREES (`retraites.unsa.org`), muet pour certaines machines ; ses tests s'y
sautent alors. `source_locale.py --recuperer` ne l'attend plus que trente
secondes. La garde des présomptions, sept minutes, devient le travail le plus
long.

**Ce qui reste au propriétaire.** Toucher au circuit de publication demande son
accord : huit machines au lieu de quatre pour la suite, et une version vérifiée
mise en ligne même quand un autre envoi l'a suivie.
