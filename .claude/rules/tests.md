---
paths:
  - "tests/**"
---

# Règle de la suite : quels tests lancer, comment, ce qui tient le test d'abord

Claude Code charge cette règle à la première lecture ou écriture d'un fichier
de `tests/`, en plus de `CLAUDE.md`, qui dit le test d'abord.

- **Avant un envoi, les tests de ce qui vient de changer, et eux seuls**
  (règle du propriétaire, 25 décembre 2026, action 163) : la session jouait
  dix à quinze minutes de tests que GitHub rejouait aussitôt. Un envoi qui
  change deux choses prend les deux lignes.
  - Une règle du calcul, une étape, un barème, une date : les tests de la
    règle, et les confrontations légères de `src/CLAUDE.md`, une demi-minute.
    `pousser.sh` joue le reste : dès que `src/`, `data/` ou `moteur/` change,
    tous les tests courts, pages comprises (`-m court`,
    `scripts/tests_courts.py`), de front avec son filet, en trois à quatre
    minutes. Il refuse l'envoi sur un échec, hors de ceux qui comparent un
    fichier que GitHub refait et de ceux que `main` porte déjà. Le script,
    lancé pendant que la note s'écrit, le calcul commité, ne se rejoue pas à
    l'envoi.
  - Une fiche ou une donnée : `test_donnees.py` ; la ligne du dessus si le
    calcul la lit, celle du dessous si une page la montre.
  - Une page, la saisie, ce qu'une page montre : `-m site`, deux minutes.
  - Le style seul : `test_ecrans.py` et `test_style_de_page.py`.
  - Un document : `test_prose.py`, `test_consignes.py`,
    `test_conservation.py`.
  - Un script, un hook, un test : son fichier de tests.
  - Ce qui n'entre dans aucune ligne : les fichiers de tests qui le nomment
    (`grep -l <nom> tests/*.py`).

  Rien de plus « par précaution » : GitHub joue la suite entière à chaque
  envoi, et le site ne change que si tout y passe. Ce qui y rougit se répare
  aussitôt, en ne relançant ici que cela ; un test des pages qui y rougit deux
  fois entre au filet du site (`SITE`, dans `tests/conftest.py`).
- **La suite** se répartit sur les cœurs, et un fichier visé aussi quand il
  est lourd (`POIDS_REPARTI`, dans `pytest_parallele.py`) ; un cas précis ou
  un fichier léger reste en série, `PYTEST_SANS_XDIST=1` force la série.
  `tests/conftest.py` range chaque fichier dans son niveau : un fichier lent
  qui naît s'y range, sans quoi il est de la suite rapide, que la garde des
  présomptions rejoue sans mémoire, en vingt minutes au plus. Les tests du
  site tiennent en trois fichiers, `test_web.py`, `test_web_saisie.py` et
  `test_web_revues.py`, qui se partagent `tests/outils_web.py` ; ce qu'un
  écran en montre se vérifie dans un vrai navigateur, par `test_ecrans.py`.
- **Deux gardes tiennent le test d'abord** : le hook `.claude/hooks/tdd.py`
  refuse une fois par commit la première retouche du code quand pytest n'a vu
  échouer aucun test en train de s'écrire (refaite telle quelle, elle passe) ;
  `pousser.sh` refuse d'envoyer un commit qui change le code sans toucher aux
  tests, sauf s'il le déclare par une ligne `Sans-test: <raison>` de son
  message — un remaniement, un commentaire.
- **Un test dit ce qu'il prouve, par son étiquette** (choix du propriétaire,
  1er janvier 2027, action 194 ; `scripts/etiquettes.py`, qui les compte pour
  le tableau de bord). Un test vert dit que le calcul rend ce que nous
  attendions, non que nous attendions juste.
  - `@pytest.mark.exterieure("<qui, où, quand>")` : la valeur attendue est
    celle qu'une caisse ou une administration publie pour le même cas ;
    `pension="<régime>"` en plus quand c'est la pension entière d'un régime, en
    euros. Un exemple transposé, un article de loi n'en sont pas.
  - `autre_modele("<lequel>")` : un accord rassure, un désaccord dit où
    relire. Un désaccord reste une question ouverte tant que quelqu'un d'autre
    que son auteur n'a pas relu le texte.
  - `photo` : la valeur attendue est sortie du modèle, même recopiée à la main.
  - Sans marque, c'est notre lecture du texte, ou la mécanique : rien à écrire,
    et rien n'est prouvé.

  Avant un test de plus sur une règle déjà écrite, une pension entière que la
  caisse publie ; aucun test neuf sur un cas rare d'un régime fermé.
