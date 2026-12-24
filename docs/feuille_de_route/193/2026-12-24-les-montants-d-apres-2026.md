# Les montants d'après 2026 suivent les prix (action 193, 24 décembre 2026)

Trouvé en vérifiant `2026-12-24-les-ages-de-chaque-regime.md`, et signalé dès le 14 octobre
(`151/2026-10-14-etape-3-radiation-a-la-limite.md`). Les textes revalorisent chaque 1er
janvier, des prix de l'année écoulée (L. 161-23-1 et L. 161-25 du code de la sécurité
sociale, L. 16 et L. 25 du code des pensions). Le modèle s'arrêtait à la dernière
revalorisation parue, celle de janvier 2026. Après elle, les prix projetés la donnent
(`RevalorisationsPensions.generalesJusqua`, `moteur/js/revalorisation.js`) ; une pension en
points suit la valeur projetée de son point.

En euros de 2026 par mois, pour un assuré né en 1980 :

| Ce qui était figé | Exemple | Avant | Après |
|---|---|---|---|
| la pension militaire déjà servie | militaire de 20 à 40 ans, puis privé jusqu'à 64 ans | 973 € | 1 330 € |
| le dernier traitement du fonctionnaire parti au privé | État de 22 à 35 ans, privé jusqu'à 64 ans | 393 € | 537 € |
| le minimum de pension de la SNCF | 40 % du salaire moyen, parti à 60 ans | 1 194 € | 1 436 € |
| le minimum de la réversion | privé jusqu'à 40 ans, puis État : la réversion du privé | 245 € | 335 € |

Bougent aussi la pension d'invalidité et celle de qui atteint sa limite d'âge avant le
départ déclaré. Une carrière d'un seul régime ne bouge pas : son salaire suivait déjà les
prix. La pension d'un départ à venir se lit, pour la réversion et le cumul emploi-retraite,
au jour du départ, et non au 31 décembre (`faireVivre`).

**Reste.** Une pension différée qui prend effet un 1er janvier, avant un départ déclaré plus
tard, reçoit deux fois la revalorisation de ce jour. Le cumul emploi-retraite des années
parues sert toute l'année la retraite Agirc-Arrco de novembre.
