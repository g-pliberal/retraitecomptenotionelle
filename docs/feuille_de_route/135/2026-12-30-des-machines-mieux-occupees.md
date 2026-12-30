# Des machines mieux occupées, et l'architecture gardée après étude

**Ne refaire que ce qui dépend de la règle modifiée ?** C'est la suite de la
question du propriétaire sur l'architecture. Étudié sur les envois de décembre
2026, et écarté. Deux cent quatre-vingts touchaient le moteur, commun à tous les
régimes : tout y est à refaire. Cent quatre-vingt-dix ne touchaient que des
données : une mémoire plus fine y gagnerait trois à six minutes au mieux, et
demanderait de savoir, sans une erreur, tout ce que lit chaque calcul. Ne rejouer
que les tests qui lisent un fichier refait, un sur sept, gagnerait trois à quatre
minutes sur un envoi par jour. Les carrières que chaque variante du coût
reconstruit à l'identique coûtent quatorze secondes l'une, mais presque toutes les
variantes changent le modèle, et la mémoire se tait alors, à raison.

**Ce qui restait à gagner était du temps perdu à attendre.** Mémoire pleine, les
témoins prenaient 197 des 269 secondes de la fabrique, un cœur et demi occupé sur
quatre à la fin. Ceux qui ont leurs processus à eux — des tests et des scripts
relancés, le site — partent maintenant ensemble, pendant que le pont fait les deux
autres ; et les tests qui refont le témoin des valeurs et celui du droit se
relancent d'un seul coup, au lieu de deux. Sur le poste de la session, 168 secondes
ramenées à 102, fichiers identiques à l'octet ; sur GitHub, le gain est bien
moindre, un dixième à machine égale avant ce dernier geste. Le premier essai se
trompait de réponse : deux fils se partageaient le node du site, et chacun lisait
celle de l'autre. Une demande attend désormais que la précédente soit lue.

**La prose** attendait la fin de ses calculs pour compter les valeurs que le
portage retrouve, 21 secondes de node. Le compte part avec eux, et les documents
qui le citent passent les derniers : 38 secondes ramenées à 20. À mémoire vide,
elle se jouait à blanc dès le début, et comptait sur des témoins que la fabrique
n'avait pas encore refaits ; elle n'y fait plus que ses calculs
(`verifier_prose.py --calculs`).

**La garde des présomptions** jouait sur deux machines, 352 secondes sur l'une et
224 sur l'autre. Elle se partageait sur ce que chaque fichier tient dans la suite
entière, alors qu'elle n'en joue que les tests rapides, sans mémoire. La course
relève maintenant sa mesure à elle, troisième colonne de
`.github/durees_suite.tsv`, et la garde a trois machines : 208, 152 et 122
secondes.

**Chaque machine lisait tous les tests.** Les onze de la course lisaient tous les
fichiers de tests avant d'en jouer un huitième, ou un tiers : de 36 à 59 secondes
chacune, à chaque envoi. Elles ne lisent plus que les leurs, en 5 à 22 secondes.
Recompté sur les deux partages : chaque test se joue une fois, et une seule.

**Deux défauts de la veille.** La course de la nuit, sans mémoire, écrivait ses
durées pour celles d'une course qui en a une : en deux nuits, `test_web.py` y
passait de 288 secondes à 1 048, et les tests longs, qu'un envoi ne joue pas, de
568 à 746. Elle n'écrit plus rien. Et les treize documents que des tests relisent
se téléchargeaient sur chaque machine, à chaque envoi : le 29, un site lent a
retenu quatre tranches jusqu'à deux minutes. Ils se gardent d'une course à
l'autre, et ce qui manque se redemande. Le 30, le site de l'Assemblée, en
maintenance, en refusait trois : les dix autres se gardent quand même, et les
tests qui lisent ces trois-là se sautent sur GitHub jusqu'à son retour.

**Mesuré sur GitHub**, mémoire pleine, sans résultat déplacé : 8 min 12 avant ces
gestes, 7 min 33 après, sur des machines d'un quart plus lentes ce soir-là.

**Ce qui reste.** La fabrique est redevenue le travail le plus long : 349 secondes,
dont 229 pour les témoins, et c'est du calcul, non de l'attente. La partager entre
deux machines gagnerait une minute environ. Un envoi qui déplace des résultats
reste à mesurer, avec ses deux vagues.
