# Les recherches de Gemini, confrontées aux fiches (25 décembre 2026)

Après Mistral, le propriétaire a posé la question à Gemini : quels sont les régimes de
retraite ? Il annonce deux analyses ; une seule est arrivée, le PDF et le lien donnant
la même. Une recherche est une piste, pas une source : chaque nom a été cherché dans les
fiches, et chaque écart dans un texte ou un document officiel.

**Ce que Gemini avait, et nous non.**

- *Le port de Strasbourg.* Son régime ne prend plus de nouveaux depuis 2016, écrit le
  port lui-même ; notre fiche le disait ouvert. Il date de 1873, et non de 1926.
- *La SEITA.* En suivant la date de Gemini, juillet 1980, on trouve le texte qui la
  donne ; notre fiche fermait le régime six mois trop tard, en janvier 1981.
- *Les pompiers volontaires.* Ils ont cotisé de 2005 à 2015, puis ont été remboursés ;
  notre fiche disait qu'ils n'avaient jamais rien versé.

**Ce qui bouge dans le simulateur.** Deux statuts refusent maintenant l'entrée après la
fermeture, et disent lequel choisir. À 2 800 € nets par mois, dans les deux cas :

- l'agent de la SEITA né en 1958, recruté en septembre 1980 et parti à 62 ans, touche
  1 932 € nets par mois comme salarié du privé, et non 2 596 € ;
- l'agent du port né en 1994, recruté en 2018 et parti à 64 ans, touchera 2 309 € nets
  par mois comme contractuel public, et non 3 378 €.

Les agents recrutés avant la fermeture ne perdent rien. La SEITA fermant maintenant en
cours d'année, un relevé de carrière qui commence en 1980 sous ce statut fait demander
le mois d'entrée, comme à la RATP pour 2023.

**Le compte ne change pas** : 67 régimes en cours, dont le port, où l'on cotise encore,
et 21 fermés.

**Ce que Gemini n'avait pas, ou dit de faux.** Elle met au régime général le personnel du
Sénat recruté depuis 2023 : le Sénat ne parle que de nouveaux âges et de nouvelles durées
(communiqué du 12 juillet 2023), et aucune autre source officielle lue ne le dit. Ses
chiffres des buralistes sont ceux de 2024. Elle donne la cotisation des pompiers
volontaires comme en cours.

**Reste.**

- Lire l'acte qui a fermé le régime du port, et son règlement : le mois de 2016 n'est pas
  connu, et le taux plein s'y prend peut-être en 40 ans, au lieu des 37,5 de la fiche.
- Confirmer que les recrutés du port depuis 2016 cotisent à l'Ircantec : c'est déduit du
  statut du port, et aucun document lu ne le dit.
- Les indépendants de Saint-Pierre-et-Miquelon cotisent à la caisse locale et au RCI :
  aucun statut du simulateur ne les porte.
- L'Ircantec à Mayotte : la loi n° 2025-797, article 26, l'y étend, par un décret qui
  n'était pas paru au 20 décembre 2026.
- La seconde analyse de Gemini : faite le même jour, `2026-12-25-la-seconde-analyse-de-gemini.md`.

Le détail et les sources : `docs/regimes.md`, « Ce qu'une huitième passe a trouvé ».
Tests : `tests/test_donnees.py`, `tests/test_fiche_date_d_entree.py`,
`tests/test_web_saisie.py`.
