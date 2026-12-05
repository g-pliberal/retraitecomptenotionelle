# Le RETREP : les 160 trimestres de 2005-2006, un plafond (écart A20)

**La demande.** L'écart A20 du recensement du 4 décembre : l'avantage de
2005-2006 mal proratisé sur 160 trimestres. Sur Opus 5.5, relu sur Fable 5.2.
Seul chantier sur le régime.

**Le constat.** `retrep.chiffrer` rapportait les trimestres tous régimes à la
durée du taux plein, 160 dans toute la fenêtre, puis à 160 : le rapport
valait un, et l'instruction n'agissait sur personne. Son numérateur aurait
compté les trimestres des autres régimes.

**La lecture.** « Sur la base de 160 trimestres » (réponse n° 55983) corrige
une pratique jugée trop dure, les durées « exigées [...] à compter de 2008 et
au-delà » (n° 65521, 67259) ; la diffusion Cnav 2005/8 ne la lie qu'aux
maîtres nés depuis 1949. La relecture a écarté la lecture « 160 pour tous »,
qui baissait les générations 1944 à 1948 (née en 1945, 120 trimestres :
base de 10 259,10 € à 9 874,39 €, × 154/160). Le lot du 4 décembre (Q96) a
retenu le plafond : la durée de la génération, 160 au plus.

**Fait.** La base se proratise sur la durée au seul régime général et la
durée de la génération plafonnée à 160 (`retrep.js`, `chiffrer`). Aucun
montant ne bouge : aucune génération liquidée de 2005 à juillet 2006 ne
passe 160 au modèle. Deux tests gardent la génération 1945, seule ou passée
par l'artisanat (`test_retrep_moteur.py`). La fiche dit la lecture.

**Reste.** La lecture « 160 pour tous » attend sur la branche
`attente/ecarts-2026-12-05-retrep-a20-160-pour-toutes-les-generations` ; la
question va à la Caisse des dépôts.
