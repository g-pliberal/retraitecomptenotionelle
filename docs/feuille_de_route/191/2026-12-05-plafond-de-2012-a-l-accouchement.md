# Le plafond de 2012 des points d'accouchement suit la date de l'accouchement

**La demande.** La lecture que laissait ouverte la note
`2026-12-05-cnavpl-points-d-accouchement.md` (le plafond de 2012 suit-il la
date d'effet de la pension ou celle de l'accouchement ?) est arrêtée : le
texte ne tranche pas, la date de l'accouchement est retenue et déclarée, la
question va à la CNAVPL. Sur Opus 5.5, relu sur Fable 5.2 ; seul chantier sur
la CNAVPL.

**Fait.** Les quatre versions de `cnavpl_points_d_accouchement` sont bornées
sur `enfant.naissance` ; `pointsDAccouchement` choisit, pour chaque trimestre
civil, la version de la date de son premier accouchement, et plafonne en
comptant les points d'un trimestre antérieur de la même année. L'ancienne
question passe des `a_relire` aux approximations. Tests : une naissance de
2010 garde ses cent points pour une pension de 2027 (477,7 + 100 = 577,7, au
lieu de 550) ; en 2012, février entier, mars et avril plafonnés ; février et
novembre cumulés. Un seul témoin bouge (un cumul tiré au hasard).

**Relecture Fable.** Code conforme ; reprises : le mois, non le trimestre,
situe l'accouchement ; le test du cumul de l'année ; deux docstrings.
