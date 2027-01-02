---
paths:
  - "docs/feuille_de_route.md"
  - "docs/feuille_de_route/**"
  - "docs/architecture.md"
  - "docs/architecture/**"
  - "docs/limites.md"
  - "docs/limites/**"
  - "data/reference/legislation/journal_de_veille/**"
---

# Règle de la documentation : ce qu'une étape écrit, et où

Claude Code charge cette règle à la première lecture ou écriture d'un fichier
de la feuille de route, de ses notes, de l'architecture, des limites ou du
journal de veille, en plus de `CLAUDE.md`, qui dit où vont la note et l'entrée
du journal, et ce que tient un message de commit. Les régimes de la prose et
la conservation : `prose.md`.

- **La documentation, sans bureaucratie** : la trace première d'une règle est sa
  fiche YAML (texte officiel, citation exacte, exemple externe) et un message de
  commit factuel. Inutile d'écrire de longues dissertations à chaque retouche :
  une note courte sous `docs/feuille_de_route/<action>/<AAAA-MM-JJ>-<sujet>.md`
  ne s'écrit qu'à la clôture d'une vraie étape (quelques lignes factuelles : ce
  qui a été prouvé, ce qui bouge, ce qui reste non retrouvé). Une version de
  l'architecture (`docs/architecture/versions/<AAAA-MM-JJ>-<sujet>.md`, ouverte
  sur « # Version du <date> : <sujet> », sans numéro) ne s'écrit que lorsqu'une
  décision modifie réellement l'architecture. Les fiches et les limites
  (`docs/limites/`, une partie par fichier) s'écrivent une fois, à la fin de
  l'étape, sauf ce qu'un test exige plus tôt : une convention que le lecteur ne
  peut pas deviner s'y déclare.
- **Le bloc « Reprise »**, que récrit la session qui avance l'action
  (`CLAUDE.md`, « Économiser le contexte »), s'écrit pour un lecteur
  intelligent mais sans contexte — la session neuve, qui n'a vu ni les
  fichiers ni le raisonnement de celle qui l'écrit — et se comprend seul :
  l'essentiel dans les premières phrases ; des phrases entières et courtes,
  une idée chacune, en mots ordinaires ; aucun terme ni sigle forgé pendant le
  travail, nom d'étape ou empreinte de commit : dire ce que la chose est. Ce
  qui ne tient pas va dans la note, non dans une phrase plus dense. C'est le
  seul paragraphe d'une action qui se récrit. Quand les étapes d'une action se
  mènent en parallèle, son bloc le dit, et aucune session ne le récrit plus :
  chaque étape inachevée tient le sien, sous le titre de sa note, et l'ôte en
  finissant.
- **Une action qui se clôt** passe, telle quelle, à la fin de
  `docs/archives/feuille_de_route.md`, et le dossier de ses notes sous
  `docs/archives/feuille_de_route/`.
