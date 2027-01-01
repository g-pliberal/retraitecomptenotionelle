# Étape 3 : la théorie a son texte, et des sources publiques

Les scénarios 2 à 5 sont des comptes notionnels théoriques. Leurs règles citaient pourtant
le README, qui est le texte de la proposition : qui voulait les reprendre reprenait un
programme.

## Ce qui change

- `docs/comptes_notionnels.md` dit la théorie, sans un mot d'un parti : ce qu'est un
  compte, les quatre scénarios et ce que mesure leur écart avec le droit en vigueur,
  chaque règle avec la source publique dont elle vient et ce que le modèle en fait, et ce
  que ces scénarios ne disent pas.
- `data/reference/comptes_notionnels_etrangers.yaml` cite les lois de la Suède, de
  l'Italie, de la Pologne, de la Lettonie et de la Norvège : vingt-neuf règles, chacune
  avec son article et sa phrase, dans sa langue. Aucun calcul ne le lit. Un test rapproche
  le rendement que chacune sert d'avance de ses diviseurs officiels.
- Cinq fiches passent de `regles/proposition/` à `regles/theorie/` : `compte_notionnel`,
  `indexation_du_compte`, `coefficient_de_conversion`, `age_de_reference` et
  `valorisation_des_droits_acquis`. Elles citent ce texte et une source publique. Leurs
  versions gardent leur identifiant en `…_proposition`, que le contrat veut immuable.
- Le contrôle des univers refuse une fiche de la théorie qui ne cite pas son texte mot pour
  mot, qui n'a pas de source publique avec son empreinte, ou qui cite le README. Elle ne
  peut s'appuyer que sur le droit réel ; la proposition peut s'appuyer sur les deux.
- Le registre des sources disait que seul le dossier de presse du septième rapport du COR
  se télécharge. L'édition officielle entière est sur vie-publique.fr : c'est elle que les
  fiches citent, à la page.

Ce que les cinq fiches disent du calcul est le même, hors ce qui parlait de la
proposition :

- `age_de_reference` ne rappelle plus les 65 ans du parti, que `docs/methodologie.md` et
  la fiche `age_legal_de_la_proposition` disent ;
- `indexation_du_compte` ne dit plus la transition du scénario 6, mais qu'une couche posée
  au-dessus du compte peut en donner une autre aux pensions en cours ;
- « toute pension des scénarios 2 à 6 » devient « toute pension calculée au compte », et
  « les six scénarios », « tous les scénarios ».

`coefficient_de_conversion` dit en plus ce que le modèle fait par défaut, et qu'aucun des
cinq pays ne fait : il lit la mortalité des personnes de même niveau de vie.

## Ce qui a été vérifié

- Chaque passage cité du COR est à la page dite de l'édition officielle, et chaque phrase
  d'une loi dans le fichier dont le registre porte l'empreinte.
- Le paquet de données du site est le même, à l'octet, avant et après : aucun résultat ne
  bouge.

## Ce qui reste

1. La page Méthode neutre, qui vient avec l'étape 4.
2. `fusion_des_regimes`, la seule fiche de la proposition que les comptes théoriques
   emploient encore. L'action 199 la sort de la couche `comptes_notionnels`. Ce jour-là,
   vider `EMPRUNTS` dans `tests/test_theorie.py`, et récrire le dernier paragraphe de « Ce
   qui entre au compte », dans `docs/comptes_notionnels.md`.
3. Les couches de la théorie citent encore le README. Les passages sont les mêmes dans les
   deux textes, sauf celui du RAFP, qui compte « six totaux ». À changer à l'étape 2, avec
   `univers.de_la_proposition()`, qui rend les univers 2 à 6.
