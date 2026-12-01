# Essai Catala du 1er décembre 2026 : trois règles des JO, écrites une seconde fois et prouvées

**Cette branche ne se fusionne pas.** Elle n'a aucun ancêtre commun avec `main`
et ne porte que cet essai : ni le modèle, ni ses scripts, ni ses hooks. Elle
garde ce que le conteneur de l'essai aurait perdu, le dossier des fichiers du
projet étant plein ce jour-là. Pour lire un fichier depuis une autre session :

    git fetch origin claude/project-thread-qnd9l9
    git show FETCH_HEAD:COMPTE-RENDU.md

Le compte rendu est dans `COMPTE-RENDU.md`.

## Ce qu'il y a ici

- `regles/` : les trois règles en Catala (syntaxe française, programmation
  lettrée : le texte de loi cité, puis le code qui le traduit, puis des cas
  calculés à la main), et `preuve_sortie.txt`, ce que rendent la preuve et les
  cas.
  - `travailleurs_manuels.catala_fr` : le taux plein à 60 ans des travailleurs
    manuels, 1976-1983 (correction n° 2 du chantier).
  - `activite_accessoire.catala_fr` : l'activité salariée accessoire d'un agent
    de régime spécial, 1950-2015 (correction n° 12).
  - `prolongation_d_activite.catala_fr` : la prolongation de deux ans au-delà
    de la limite d'âge, fonctionnaires de l'État, 1948-2009 (correction n° 13).
- `aveugle/` : les trois règles telles qu'elles étaient avant toute lecture de
  la note du chantier, des fiches et du moteur, et leurs empreintes SHA-256.
- `fautes/` : six copies fautives exprès (un trou et un chevauchement par
  règle), et `preuve_des_fautes.txt`, où le module de preuve les attrape
  toutes.
- `comparaison/` : les bancs qui confrontent chaque règle au moteur du modèle.
  - `regles_py.py` : les trois règles compilées en Python par `clerk`, sous des
    fonctions simples.
  - `compile/` : ce que `clerk` a compilé le 1er décembre 2026, les trois
    règles et la bibliothèque d'exécution de Catala (licence Apache 2.0, jointe),
    pour relancer les bancs avec Python seul, sans installer Catala.
  - `moteur_tm.mjs`, `moteur_aa.mjs`, `moteur_pa.mjs` : ce que rend le moteur
    JavaScript du modèle, sur une grille de cas, pour une racine de dépôt
    donnée.
  - `comparer_tm.py`, `comparer_aa.py`, `comparer_pa.py` : la comparaison.
  - `pension.mjs` : la pension d'une carrière, régime par régime, pour les
    exemples chiffrés.
  - `exemples.sh` : les trois exemples de pension du compte rendu.
  - `simuler_corrections.sh` : comment les corrections n° 2 et n° 12 ont été
    simulées dans une copie du modèle, hors du dépôt.
  - `sorties/` : les résultats du 1er décembre 2026, sur `main` au commit
    78a0db67, puis sur les vraies corrections : la n° 2 publiée (`main` au
    commit 1009659c), la n° 12 (commit 2e67cef) et la n° 13 (commit 32df880).
    Le compte rendu les résume
    dans sa dernière section.
- `outils/installer.sh` : l'installation de Catala 1.3.2, de Z3 et du module
  de preuve (dix-neuf minutes, dont treize pour Z3). `outils/legi.py` : la
  lecture d'un texte dans l'index de la DILA du dépôt.

Les fac-similés du Journal officiel et leurs extraits ne sont pas ici : ils
restent dans les fichiers du projet. Les règles citent les articles lus.

## Refaire tourner

    bash outils/installer.sh        # adapter les chemins en tête du script
    export OPAMROOT=<dossier>/outils/opam
    eval "$(opam env --switch=catala --set-switch)"
    cd regles && clerk start        # une fois par dossier
    clerk run travailleurs_manuels.catala_fr -s Cas            # les cas à la main
    catala proof --plugin-dir=<dossier>/outils/catala-src/_build/default/compiler/plugins \
        travailleurs_manuels.catala_fr                        # la preuve
    clerk run travailleurs_manuels.catala_fr -s Cas -b python  # la règle en Python

Puis, dans `comparaison/`, pour une racine de dépôt `R` (le dépôt lui-même, ou
une copie tirée par `git archive <commit> | tar -x -C <dossier>` dont le paquet
`moteur/donnees.json` est refait par `python scripts/construire_donnees.py`) :

    node moteur_tm.mjs R > tm.tsv && python3 comparer_tm.py tm.tsv
    node moteur_aa.mjs R > aa.tsv && python3 comparer_aa.py aa.tsv
    node moteur_pa.mjs R 0 > pa.tsv && python3 comparer_pa.py pa.tsv

Ces bancs n'ont pas besoin de Catala : sans dossier `regles/_build`, ou avec
`REGLES_COMPILEES=copie`, `regles_py.py` charge la copie de `compile/`. Elle
vaut tant que les règles ne changent pas : une règle retouchée se recompile
(`clerk run … -b python`), et `regles/_build/python` et
`regles/_build/libcatala/python` se recopient dans `compile/`.

## Trois choses apprises sur le module de preuve

- Une condition ne doit pas lire une autre variable de la règle : le module
  répond « ErrorOnEmpty unsupported ». Écrire la condition en entier.
- Les énumérations, les exceptions étiquetées et les « si… alors… sinon »
  dans une conséquence passent.
- Un trou se lit « This variable might return an empty error », un
  chevauchement « At least two exceptions overlap », chacun avec un
  contre-exemple.
