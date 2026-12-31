# Un envoi qui déplace des résultats, mesuré

**Dix minutes.** L'envoi du 31 décembre 2026 qui corrige la pension moyenne de la
page Coût change le modèle : tout ce qui est lourd s'y recalcule. Il est en ligne
en 10 min 21, quand ceux du 28 décembre en mettaient de 23 à 41. La session avait
refait les fichiers avant d'envoyer : GitHub n'a rien trouvé à y changer, et les
tests n'ont passé qu'une fois. La fabrique y prend 449 secondes, la plus longue
des huit tranches 490, la garde des présomptions 171.

**Vingt et une minutes, et rouge**, pour l'envoi d'avant, qui reprenait le travail
de Codex avec 47 fichiers de tests neufs. Dix-huit calculaient la dépense de la
page Coût, et aucun n'était rangé dans un niveau. Un fichier que rien ne range est
de la suite rapide, et la garde des présomptions la rejoue sans mémoire : trois de
ces tests y tenaient près de sept minutes chacun, et une machine a été coupée à
vingt minutes. La suite, elle, avait fini en neuf. L'envoi suivant les a rangés
dans la suite complète, et la règle de la suite dit maintenant ce qu'il en coûte
de l'oublier.

**Ce qui reste à voir.** Quand la session laisse à GitHub le soin de refaire les
fichiers, la suite et la garde rejouent après la fabrique : un quart d'heure
environ, d'après les deux moitiés mesurées, aucun envoi de ce genre n'étant passé.

**La nuit** du 31, sans mémoire, est verte, en 22 minutes, et laisse les durées
des tests telles quelles.
