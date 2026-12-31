# Le site dit les réversions que la proposition garde (étape 2 du plan)

**Fait, au 31 décembre 2026.** Le scénario 6 garde depuis le 7 novembre les
réversions d'un décès d'avant la bascule (décision 16 du programme) ; cinq
endroits du site disaient encore « aucune réversion ». Ils disent tous la même
chose désormais : les réversions déjà versées continuent jusqu'à la mort de qui
les touche, et il ne s'en ouvre plus à compter de 2026.

- **La cascade de la page Coût** ôtait toute la réversion et y perdait 42
  milliards en 2026, que les schémas de flux de la même page montraient : en
  2025, elle descendait de 422 à 305 milliards, et descend maintenant à 348. La
  première marche, « Fin des nouvelles réversions », n'ôte que celles qui ne
  s'ouvrent plus (`marchesCascade`, `partGardee`). Rien de neuf au paquet : la
  part gardée se lit aux postes du bilan (`postesDepenses(…).droits_derives`,
  la proposition rapportée au système actuel), 97 % en 2026, 74 % en 2030, 33 %
  en 2040, 2 % en 2060.
- **La note de la page Coût** donne les trois montants : 42 milliards en 2026
  sur 43 au système actuel, 13 en 2040 sur 40, presque plus rien en 2070.
- **L'accueil** (deux réponses), **la Méthode** et **la carte de la réversion
  du simulateur** : cette dernière distingue un décès d'avant la bascule, dont
  la proposition garde la réversion, la même qu'au système actuel, d'un décès
  d'après. C'est ce que l'étape 4 du plan demandait au texte ; le montant
  n'est pas encore rattaché au scénario 6 dans `simulateur.js`.
- **Le catalogue** : trois phrases archivées, cinq entrées neuves ou rendues à
  `verifiee`. Il ne reste aucune phrase « contredite » au titre de l'action 186.

**Le test qui manquait.** Aucun ne comparait deux figures d'une même page. Un
test neuf vérifie, en 2026, 2030 et 2050, que la cascade arrive à la dépense que
le schéma de flux dessine, réversions gardées comprises
(`test_la_cascade_et_les_schemas_de_la_page_cout_disent_la_meme_depense`).
