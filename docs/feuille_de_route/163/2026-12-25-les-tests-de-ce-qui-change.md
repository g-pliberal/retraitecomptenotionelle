# Avant un envoi, les tests de ce qui vient de changer

**La demande.** Le 25 décembre 2026, le propriétaire : « j'ai l'impression
qu'on fait les tests deux fois : ici et sur github ». Mesuré, c'était vrai :
une session jouait dix à quinze minutes de tests avant d'envoyer, et GitHub
les rejouait parmi les 13 800 de la suite, en dix minutes. La session propose
de ne lancer avant l'envoi que les tests de ce qui vient de changer, dans tous
les fils, GitHub continuant de tout vérifier et le site ne changeant que si
tout passe ; le risque dit : découvrir un peu plus souvent une erreur sur
GitHub, donc plus tard. Sa réponse : « oui ».

**La règle.** `CLAUDE.md` la dit en cinq lignes ; `.claude/rules/tests.md` en
porte la table, par sorte de changement ; les consignes de `src/`,
`docs/veille_droit.md`, l'architecture et la carte du dépôt la suivent. Ni
`tests.yml` ni `pousser.sh` ne changent : le filet court de
`tests/filet_avant_envoi.txt` se joue toujours avant chaque envoi.

**Ce que les rouges ont appris.** Du 1er novembre au 25 décembre, 190 verdicts
rouges sur 622, et 255 tests tombés, dont 171 hors de la suite rapide : 80 sont
ceux des pages, 45 ceux des confrontations aux autres modèles. Les filets
s'ajustent à ce compte.

- Le filet du site (`-m site`) prend les tests des pages tombés deux fois ou
  plus, et rend à GitHub celui qui refait les témoins, cinq minutes à lui
  seul : de 5 min 25 à 1 min 57.
- La suite rapide rend dix-huit tests de dix secondes à une minute qui ne
  disent aucune règle (`HORS_DE_LA_SUITE_RAPIDE`, `tests/test_niveaux.py`) : de
  4 min 41 à 3 min 44. Elle en reprend trois, tombés quatre fois chacun : les
  étapes de l'acquisition et de la liquidation, au témoin, et chaque statut du
  menu, qui doit avoir le sien. Les dix-huit quittent aussi la garde des
  présomptions, qui joue la suite rapide à dates décalées : ils y étaient
  verts.
- Les confrontations légères (`src/CLAUDE.md`) comptent désormais tous les
  fichiers d'OpenFisca et TRAJECTOiRE : une demi-minute sans mémoire.
- Le test des noms de la page des régimes comptait ses 104 fiches à la main,
  et tombait à chaque fiche de plus, les 23 et 25 décembre : il les lit.

**À surveiller.** Le taux de rouges de `main`, 190 sur 622 avant la règle. S'il
monte, regarder d'abord ce qui rougit deux fois, et le mettre au filet de sa
zone, sans rallonger la liste de ce qu'une session joue par précaution.
