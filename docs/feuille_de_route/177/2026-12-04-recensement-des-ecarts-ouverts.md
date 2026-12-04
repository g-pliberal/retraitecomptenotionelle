# Le recensement des écarts encore ouverts, régime par régime, et deux documents remis à jour

Le 4 décembre 2026, sur Opus 5.5, en lecture seule du modèle. À la demande du
propriétaire de continuer d'alimenter `main` avec ce qui est déjà connu, une
session a refait la liste des écarts au droit encore ouverts : les « Reste »
et « Trouvé, laissé » des notes du 20 novembre au 4 décembre, les limites,
les fiches et le lot de décisions du 4 décembre, chaque candidat confronté à
l'historique de `main` depuis le 18 novembre, et les plus lourds au code.
Une vingtaine étaient déjà corrigés. La liste, classée en écarts au texte
clair, en attente d'une décision ou d'un texte, et en chantiers lourds ou du
site, est dans les fichiers du projet :
`ecarts/2026-12-04-ecarts-ouverts-par-regime.md`.

**Ce qui a changé dans le dépôt.** Rien du modèle. Deux documents
annonçaient des écarts déjà corrigés :

- `docs/limites/4-regimes-incomplets.md` tenait la complémentaire de la CAVOM
  d'avant 2016 hors du modèle, quand ses classes de 1979 à 2015 se comptent
  en points depuis le 2 décembre ; il reste celle d'avant 1979. Il tenait la
  réversion de la base des libéraux, de la CARMF, de l'ASV des médecins et du
  CESE pour non calculée, quand une fiche de réversion nomme chacun ; la CCI
  de Paris et les cultes d'Alsace-Moselle rejoignent aussi la liste servie.
- Le bloc « Reprise » de l'action 177 tenait l'assurance volontaire des
  non-salariés (L. 742-6) pour candidate, quand elle est servie depuis le
  24 novembre (fiche `assurance_volontaire_non_salaries_hors_de_france`). Les
  deux autres candidats, l'invalide exonéré (D. 635-2) et le minimum au
  revenu nul, restent ouverts : la fiche `assiette_rco_independants` les
  déclare toujours.

**Un écart vérifié au code, et non encore écrit dans une note.** La
cotisation forfaitaire de l'année du départ est comptée entière par le
compteur de points (`moteur/js/droit/acquerir.js`, sans le prorata `part`),
quand `moteur/js/compte.js` la proratise : la CARMF, la CARCDSF et la
CARPIMKO. La note de la CAVP du 2 décembre le soupçonnait ; il est confirmé,
à corriger sous la règle 1, test d'abord.
