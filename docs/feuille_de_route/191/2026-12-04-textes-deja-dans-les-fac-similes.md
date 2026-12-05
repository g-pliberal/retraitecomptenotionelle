# Des textes dits manquants sont déjà dans les fac-similés du projet

**La demande.** Le 4 décembre au soir, passer au crible les fac-similés du
Journal officiel que le projet garde, et relever ce que des fiches et des
notes disent manquant ou non lu alors que le texte est là. Rien du modèle
n'est corrigé ici : chaque correction revient au chantier de son régime.

**La méthode.** Le nom de chaque PDF donne la date et le numéro du JO ; l'index
JORF de la DILA (`dila_cherche.py`, à jour au 30 novembre 2026) donne les
textes de ce jour qui touchent au champ social ; on cherche ensuite si le
texte est transcrit dans `data/reference/textes/apportes/` et quelles fiches
le citent. La vue est la page du PDF, trouvée dans sa couche de texte.

## Présents, que des notes disaient manquants

| Régime | Texte | Fac-similé, vue | Ce qui le disait manquant |
|---|---|---|---|
| Navigants | décret n° 2011-1500 du 10 novembre 2011 | `joe_20111113_0263_0007.pdf`, texte entier | les écarts ouverts du 4 décembre (« JO du 13 novembre 2011 ») ; `2026-11-05-relecture-de-n-crpnpac.md` (« non lue ») |
| RETREP | décret n° 2005-1233 du 30 septembre 2005 ; décret n° 2011-1316 | `joe_20051001_0229_0019.pdf` ; `joe_20111019_0243_0029.pdf` | les écarts ouverts du 4 décembre (« à lire ») |
| Artisans et commerçants | décret n° 84-127 du 21 février 1984 | `JORF_19840224_47.pdf`, vues 1 et 2 | les écarts ouverts du 4 décembre (« JO du 24 février 1984 ») |
| Fonction publique, militaires | loi n° 48-1450 du 20 septembre 1948 | `JORF_19480921_224.pdf`, vues 1 et 2 ; transcrite (`loi_1948_09_20_pensions_civiles_et_militaires`) | `2026-11-22-textes-anciens-du-journal-officiel.md` (« que Gallica ne porte pas ») |

## Présents, jamais transcrits, que des fiches disent non lus

| Régime | Texte | Fac-similé, vue | Fiche |
|---|---|---|---|
| IGRANTE | arrêté du 17 février 1960, article 24 (valeur de service de 1960) | `JORF_19600301_51.pdf`, vues 9 à 11 | `coefficient_anticipation_ircantec` dit encore que l'arrêté « dirait ses âges et son anticipation » : la table est transcrite (articles 9 à 14 et 25) ; l'article 24 ne l'est pas |
| Marins | loi n° 50-1028 du 22 août 1950 | `JORF_19500824_200.pdf`, vue 3 | `marins_ouverture_cinquante_ans` (« non lue ») |
| Marins | ordonnance n° 45-2050 du 8 septembre 1945 | `JORF_19450909_212.pdf`, vue 7 | `marins_ouverture_cinquante_ans`, `marins_salaire_de_reference` |
| Marins | loi n° 48-1469 du 22 septembre 1948, déjà transcrite | `JORF_19480923_226.pdf`, vues 1 et 6 | `marins_salaire_de_reference` (« aucune n'est lue ») : note périmée |
| Notaires, médecins, pharmaciens | décrets n° 49-578, 49-579 et 49-580 du 22 avril 1949 | `JORF_19490424_98.pdf`, vues 37 et 38 | la CPRN : « rien avant 1983 » ; les décrets fixent l'assiette de 1949 et renvoient les prestations aux statuts |
| Tierce personne | loi n° 78-2 du 2 janvier 1978, article 15 | `JORF_19780103_2.pdf`, vues 1, 5 et 6 | `assurance_volontaire_tierce_personne` (« notice seule au JORF ») |
| Militaires | code de 1964 annexé à la loi n° 64-1339 | `JORF_19641230_304.pdf`, vues 1 et 3 | `ouverture_pension_militaire` (« ne sont pas lus ») |
| Mines | décret n° 54-51 du 16 janvier 1954 | `JORF_19540117_13.pdf`, vues 1 et 6 | transcrit avec le n° 54-50 (`decrets_1954_01_16_ieg_mines`) ; la fiche `limite_age_mines` citait le consolidé, corrigée le 5 décembre (`2026-12-05-mines-decret-54-51-au-journal-officiel.md`) |

**Reste.** Le crible continue sur les autres notes ; la liste des textes
réellement absents se dresse une fois les fac-similés du projet complétés.
