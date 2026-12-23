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

**Le circuit, avec l'accord du propriétaire, le même jour.** Il choisit « Oui,
plus de machines et sans blocage ». La suite se joue sur huit machines au lieu
de quatre ; les textes officiels s'y récupèrent tous à la fois. Une course verte
qu'un envoi a dépassée met en ligne l'arbre qu'elle a joué, fichiers refaits
compris, sans rien de l'envoi suivant, que nul n'a vérifié (`arbre=`, écrit par
`publier_fabrique.sh`). Le site ne part toujours que d'une suite verte.

La première course, `dd1482c`, tient 13 minutes, et met le
site en ligne bien qu'un envoi l'ait dépassée.

**Les courses de front, le même jour.** Cette course en avait d'abord attendu
treize autres minutes : chaque envoi attendait la fin du précédent. Le
propriétaire : « Appliquons ta recommandation en réduisant la file d'attente ».
Chaque envoi se vérifie maintenant aussitôt. Trois gardes tiennent l'ordre. Les
déploiements passent un à un (`queue: max`, que GitHub offre depuis mai 2026) ;
`scripts/site_depasse.sh` retient une version quand une plus récente a déjà passé
la suite ; un verdict ancien ne remplace pas le plus neuf, et ne s'inscrit qu'au
journal. Quand les machines manquent, une course qui part après l'envoi suivant
lui laisse la place, sans verdict.

**La suite de front avec la fabrique, le même jour.** Une mise en ligne tient
douze minutes : 4 min 35 de fabrique, puis 5 min 50 de suite. Le propriétaire
accepte (« Oui ») de les mener ensemble et de mieux répartir les tests. Dès
l'envoi, la suite et la garde jouent sur l'arbre tel quel, pendant que la fabrique
travaille. Elle ne refait rien, 17 envois sur 21 depuis la veille : leur verdict
vaut, l'arbre étant celui qui se publie. Elle refait un fichier : il ne compte pas,
et tout rejoue sur ses fichiers, comme avant. Elle échoue ou ne dit rien : la
course est rouge. Les quatre tests qui refabriquent un fichier pour le comparer se
sautent de front (`FABRIQUE_DE_FRONT`) : la fabrique fait cette comparaison.

**Les tranches pesées deux fois.** Elles se pesaient sur la suite sans mémoire des
calculs, et tenaient avec elle de 93 à 309 secondes. `.github/durees_suite.tsv`
porte maintenant les deux mesures, et le partage équilibre les deux. Sa colonne
« avec » vient d'abord des tranches de la course de `629d32e`, lues par
`durees_suite.py` ; chaque course la refait ensuite.

**Ce qui reste.** La fabrique, dont presque tout le temps va aux témoins : les
calculer sur plusieurs machines. Et `test_grille_large.py`, que sa tranche joue
seule ou presque, à couper en deux.
