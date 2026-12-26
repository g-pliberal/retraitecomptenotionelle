# L'Opéra paie aussi les anciens de l'Opéra-Comique (action 193, 26 décembre 2026)

**D'où cela vient.** La fiche de la Banque de France oubliait les anciens de la Banque de l'Algérie
(`193/2026-12-26-les-listes-de-la-cnav.md`). Le même oubli a été cherché dans les autres, par mots
clés, parmi les articles en vigueur et les titres du Journal officiel de 1945 à 1999 où une caisse
de retraite en reprend une autre. Un seul de plus touche des gens qui travaillent encore.

**Ce que disent les textes.** Le décret n° 68-382 du 5 avril 1968, dans sa rédaction en vigueur :

- article 1er (`LEGIARTI000006765520`) : « La caisse de retraites du personnel de l'Opéra-Comique
  est supprimée. Ses droits et obligations sont assumés par la caisse de retraites des personnels
  de l'Opéra national de Paris. » La fusion est du décret n° 80-822 du 16 octobre 1980
  (`JORFTEXT000000681335`), dont l'index n'a que l'analyse ;
- article 59 (`LEGIARTI000006765664`), ajouté en 1995 : ceux qui étaient « en fonctions à la salle
  Favart le 26 mars 1990 continuent de relever du régime ». Qui y entrait à vingt ans cette
  année-là en a cinquante-six.

**Ce qui change.** La ligne « Pour qui » de la fiche `opera_de_paris` les nomme, et les deux
articles s'y affichent. Dans le simulateur, rien : le statut de l'Opéra servait déjà cette pension.

**Ce qui n'a pas été retenu.** Les Forts des Halles, passés à la caisse des collectivités locales en
1958 (décret n° 58-1239) : qui avait vingt ans alors en a quatre-vingt-huit. `docs/regimes.md` les
nomme, la fiche de cette caisse non.

**Les organismes de sécurité sociale d'Alsace-Moselle**, seul nom des listes de la Cnav resté sans
texte. Les décrets qui taxaient chaque caisse par pension servie, en 1984 et de 1990 à 1993, ne les
nomment jamais (la méthode est celle de `193/2026-12-26-les-noms-en-doute.md`) : ils ne payaient
sans doute plus rien en leur nom dès 1984. Une piste reste au Journal officiel du 8 décembre 1945,
le décret n° 45-043 sur les agents de l'Institut d'assurance invalidité-vieillesse d'Alsace et de
Lorraine (`JORFTEXT000000682458`), absent de nos fac-similés.

Test : `tests/test_listes_officielles.py`,
`test_l_opera_paie_les_anciens_de_l_opera_comique`.
