# Le salaire net ne retient plus ce qu'un régime ne prélève pas à cet âge

**La demande.** Le 5 décembre, l'écart que la note
`2026-12-03-unirs-affiliation-a-21-ans.md` avait relevé sans le corriger :
le salaire net retenait la part salariale de l'UNIRS avant 21 ans, quand
le compte et les points n'en portent rien. Écart au texte, corrigé sans
accord préalable (règle 1). Aucun chantier ouvert ce jour sur l'UNIRS ou
l'Arrco ; la borne de 65 ans de l'Arrco (`2026-12-04-arrco-borne-de-65-ans.md`)
est close.

**Le texte.** « L'adhésion prenait effet au premier jour du contrat de
travail et au plus tôt à partir du 21e anniversaire » (UNIRS, CEE 1967,
p. 50) ; l'Arrco, « âgé de vingt et un ans et d'au plus de soixante-cinq
ans » (accord de 1961, annexe I, art. 4) jusqu'à fin 1973. Qui n'est pas
affilié ne cotise pas : sa paie n'en retient rien.

**Fait.** `blocDroitEnVigueur` reçoit, en option, la part de l'année que
chaque période d'un régime fait cotiser à la ligne (`partDuSalarie`,
`remuneration.js`) : rien aux services passés (`servicesPasses`, comme le
compte), sinon `partAffiliee`. La passent la fiche du net année par année
(`netAnnualise`, `cycle-de-vie.js`) et celle de la bascule
(`remunerationDeLaCarriere`). Sans carrière, rien ne change, ni le jumeau
Python `fiche_depuis_brut`. Les classes, les taux hors primes et l'étage
hors répartition ne sont pas proratisés : aucune borne d'âge ne les touche.

**La relecture.** Sur Fable 5.2, deux défauts, corrigés avec leur test : le
cadre de 1962 à 1973, dont l'Arrco n'est que services passés, voyait sa
paie retenir 1,6 % (défaut antérieur, que la borne d'âge rendait dépendant
de l'âge) ; la fiche de la bascule ne suivait pas l'âge.

**Ce qui bouge.** Né en juillet 1939, salarié dès 16 ans à un demi-plafond :
net de 1959 relevé de 1 % du salaire (5,03 €), de 0,5 % en 1960. Cadre de
1967 au demi-plafond : net relevé de 1,6 % (16,69 €). Aucune pension ne
bouge ; aucun témoin non plus (deux régénérations comparées).

**Vérifié.** `tests/test_net_avant_l_affiliation.py`, quatre cas vus rouges
puis verts ; `pytest -m "rapide or site"` vert, hors un rouge déjà sur `main`
(`test_justesse`, tableau de bord à refaire par GitHub).
