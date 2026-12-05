# Cultes d'Alsace-Moselle : la réversion à la veuve du ministre, servie par le moteur

**Reprise, au 5 décembre 2026.** Le moteur sert la réversion du régime
`cultes_alsace_moselle` à la veuve d'un ministre mort depuis le 1er décembre
1964 (version `decret_1966`) : la moitié de sa pension, sans âge ni
ressources, sous la condition du mariage contracté à la retraite. Restent, une
session chacune : les orphelins, que le modèle ne sert dans aucun régime ; les
versions d'avant 1964, non portées ; le temps de service de 1910 (fiche
`cultes_alsace_moselle_services`) ; la saisie du statut, que la zone du site
décide. La pratique du bureau des cultes (trimestre de grâce, arrondi,
minimum et maximum de l'article 8, revalorisation) attend la question au
bureau. Détail : cette note.

**La demande.** Le 5 décembre, servir la réversion aux veuves et orphelins,
selon les textes de la fiche, sur Opus 5.5, relue sur Fable 5.2.

**Fait.**

- La fiche `cultes_alsace_moselle_reversion` passe `approchee` : les cinq
  versions d'avant 1964 disent `portee: false` ; `decret_1966` donne `taux`
  (0,50), `beneficiaire: veuve`, `mariage_minimum_annees` (4), `ex_conjoints:
  aucun`, `perte_au_remariage` et `fiabilite: moyenne`.
- `moteur/js/droit/reversion.js` : `reversionDesCultes`. Le veuf n'a rien
  (motif neuf `veuve_seule`, que `pages.js` libelle) ; la veuve d'un mariage
  contracté à la retraite n'a rien sans enfant ni quatre années de mariage
  (loi sur les veuves et orphelins, article 2 ; L. 39, dernier alinéa) ; le
  remariage ou le concubinage l'éteint (L. 46). La fiche entre à
  `Reversions.FICHES`, des deux côtés, et à la réversion des avantages non
  contributifs.
- Tests : `tests/test_cultes_alsace_moselle.py`, vus rouges (ligne non
  portée), puis verts. Le pasteur de vingt-cinq années, pension de
  18 780,42 € : sa veuve reçoit 9 390,21 € par an, 0 € jusque-là.
- Témoins : aucun ne bouge, aucun ne portant ce régime.

**La relecture sur Fable 5.2.** Taux, bornes, condition de mariage et cas
chiffré conformes. Faits sur sa demande : les tests de la borne du
1er décembre 1964, des quatre années jour pour jour et du concubinage ; six
approximations de plus (trimestre de grâce de l'article 6, date de fin au
remariage, pension recouvrée, partage par lits de L. 43, article 75,
disponibilité et séparation de corps). Sa réserve : L. 39 est cité d'après
LEGI ; relire au Journal officiel du 30 décembre 1964 qu'il ne différait pas
la jouissance à cinquante-cinq ans.

**Limites.** Les orphelins demandent une sortie que le modèle n'a pas : une
pension d'orphelin, par enfant, jusqu'à vingt et un ans.
