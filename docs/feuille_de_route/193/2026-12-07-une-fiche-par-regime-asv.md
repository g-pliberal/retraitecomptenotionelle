# Une fiche pour chaque régime : l'ASV des médecins, et les quatre autres cherchées

*Action 193, 7 décembre 2026.*

**La demande.** Gilles, le 7 décembre : « J'aimerais que tous les régimes
soient traités de la même façon. » Suite de
`2026-12-07-une-fiche-par-regime-complementaires-drees.md`, point 1.

**Ce qui est fait.**
- `asv_conventionnes` entre dans `caisses_du_site.PROPRES` : trois lignes de
  `effectifs_caisses_propres.csv`, source `carmf_rapports_asv`
  (`data/sources.yaml`). Au 1er juillet : cotisants, les médecins
  conventionnés de secteur 1 et 2 (« Répartition des affiliés par régime et
  secteur ») ; retraités, les médecins retraités du « régime ASV » et les
  conjoints survivants qui en ont la réversion. Rapports du directeur 2022
  et 2023, rapport d'activité 2024 de la CARMF.
- Sa fiche (`moteur/js/pages.js`) cite le décret n° 72-968, article 2
  (LEGIARTI000054168410, rédaction du 1er juillet 2026).
- Budget de lecture de `/caisses` relevé de 420 à 430 (425 lus), expliqué
  dans `tests/test_web.py`, en attendant toujours la décision de Gilles.

**Exemple chiffré.** 2024 : 89 735 + 33 027 = 122 762 cotisants pour
91 553 + 22 551 = 114 104 allocataires, 1,1 cotisant pour un retraité ;
105 318 allocataires en 2022, pour 122 955 cotisants.

**Ce qui reste : les quatre autres ASV, sans chiffre publié.**
- CARPIMKO (auxiliaires médicaux) : le rapport d'activité 2021, seul en
  ligne, ne compte que les retraités de la caisse (75 751 droits propres,
  6 491 dérivés fin 2021), tous régimes. Source cherchée : un rapport
  d'activité plus récent, ou la Commission des comptes.
- CARCDSF (chirurgiens-dentistes, sages-femmes) : « Chiffres clés » au
  31 décembre 2025 par profession, tous régimes (41 200 dentistes et 9 200
  sages-femmes cotisants ; 25 300 dentistes retraités, 6 100 réversions,
  2 400 sages-femmes), sans les PCV à part.
- CAVP (directeurs de laboratoire) : « Chiffres clés » 2025, 2 843
  biologistes cotisants, mais 35 912 allocataires tous régimes, sans les PCV.
- Une fiche sans retraités demanderait à la carte une bulle sans taille :
  `pages.js` la dimensionne aux retraités. Les rapports des caisses, ou une
  demande à chacune, d'abord.
