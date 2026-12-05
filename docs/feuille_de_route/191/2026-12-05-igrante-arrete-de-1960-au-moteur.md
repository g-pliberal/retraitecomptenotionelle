# L'IGRANTE : l'arrêté du 17 février 1960 servi par le moteur

**La demande.** Le 5 décembre, servir ce que l'arrêté du 17 février 1960 dit
clairement et que le modèle ne faisait pas (note du 4 décembre,
`2026-12-04-igrante-arrete-du-17-fevrier-1960.md`). Aucun autre chantier en
cours ne touchait l'IGRANTE, l'IPACTE ni l'Ircantec d'avant 1973.

**Lu d'abord**, aux fac-similés du projet : l'arrêté lui-même (JO du 1er mars
1960, articles 9 à 25) et ceux qui le modifient. L'arrêté du 30 septembre 1960
(JO du 4 octobre 1960, p. 8999-9000) récrit l'article 21 (« le total des points
de retraite est majoré de », même barème) et le dernier alinéa de l'article 22,
qui ne touche que la veuve et les orphelins. L'arrêté du 7 janvier 1963 (JO du
13 janvier 1963) et celui du 12 janvier 1967 (JO du 20 janvier 1967, p.
796-797) complètent l'article 9 ; le second liquide « au premier jour du mois
suivant » la demande faite après sa publication (article 2). Le rectificatif du
3 août 1960 et l'arrêté du 11 décembre 1964 ne sont pas dans les fac-similés.

**Fait**, chaque règle par son test vu rouge
(`tests/test_non_titulaires_avant_l_ircantec.py`) :
- l'entrée en jouissance au trimestre civil (article 11) :
  `effet_au_trimestre_civil: [1960-01-01, 1967-02-01]` aux deux fiches de
  l'IGRANTE ; l'agent né le 15 janvier 1905, parti à soixante ans, touche
  l'IGRANTE le 1er avril 1965 au lieu du 1er février, au même coefficient,
  0,78 ;
- le versement unique sous 500 points (article 22), sur le total du
  participant : `verserEnCapital` compte ensemble les pensions des régimes de
  la version, et paie au salaire de référence du régime `point`. La version
  `arrete_du_17_fevrier_1960` réunit les deux tranches de l'IGRANTE ; dès 1971,
  les versions de l'Ircantec comptent avec ses points ceux qu'elle a repris de
  l'IGRANTE et de l'IPACTE. Exemple : une année 1965 à 9 792 F, pension prise à
  soixante-trois ans le 1er avril 1966 : 134,51 × 0,92 = 123,75 points, versés
  à 1,82 F, 225,22 F, soit 34,33 € une fois, au lieu de 5,77 € par an. Une
  année 1966 à l'IGRANTE et une année 1971 à l'Ircantec, parti en 1972 :
  399,47 points en tout, les deux versées en capital, 83,67 € et 84,50 €, au
  lieu d'une rente de 13,88 € par an à côté d'un capital ;
- la majoration pour enfants (article 21) : 10 % pour trois enfants à 30 % pour
  sept, aux deux fiches de l'IGRANTE, qui n'en avaient aucune, avant comme
  après 1971.

La valeur du point de 0,175 NF au premier semestre 1960 (article 24) ne sert
aucune pension du modèle : sans validation des services d'avant 1960, une
pension prise avant le 1er juillet 1960 a moins de 500 points, que l'article 22
verse au salaire de référence. Aucun des 988 cas témoins ne bouge ; ceux de la
Compagnie générale des eaux bougent dans la reconstruction locale, d'un
changement antérieur que GitHub refera.

**Reste, au propriétaire.** Les dix années de services (article 9) et le
remboursement des cotisations sans elles (article 23) : le texte compte-t-il
les services de non-titulaire d'avant 1960 non validés, et, dès 1963, les
périodes prises en compte par les institutions de l'article L. 4 du code de la
sécurité sociale (Arrco, Agirc, IPACTE) ? Le versement unique de l'IPACTE avant
1971 (arrêté du 12 décembre 1951, article 16) reste à lire.
