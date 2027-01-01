# 5 ante bis. La fiche de paie : neuf réserves, dont trois décisives, et deux que la restitution ajoute

Le site affiche, sous les quatre pensions, ce qu'un actif touche PENDANT qu'il
cotise : coût du travail, revenu brut, revenu net, sous le droit en vigueur et
sous la proposition. C'est la seule grandeur du dépôt qui ne soit pas une
pension, et elle porte ses incertitudes propres. Trois d'entre elles — la 1, la
2 et la 5 — commandent le SIGNE du résultat, et pas seulement sa taille.

*Depuis le 1er janvier 2027*, la proposition a deux fiches : celle d'avant l'entrée
des caisses de l'assuré au compte, où il verse ses cotisations d'aujourd'hui moins la
CEG et la CET, et celle d'après, au taux unique. Pour un salarié du privé, la seconde
vient en 2030. Les montants qui suivent sont les siens.

**1. L'incidence est supposée intégrale, et c'est une hypothèse.** Le coût du
travail est tenu fixe, et le salaire brut est celui qui l'épuise sous les
nouveaux taux : ce que l'employeur ne verse plus en cotisations, il le verse en
salaire. C'est la lecture que fait l'économie du travail à long terme — une
cotisation patronale est du salaire différé —, et c'est la plus favorable à une
baisse de cotisation. Rien n'oblige un employeur à rendre son économie du jour
au lendemain, et la lecture prudente, où seule la part salariale bouge, donne
environ la moitié du gain : c'est `Incidence.ASSIETTE` dans `remuneration.py`,
et la réserve 5 dit pour quels statuts c'est la seule lecture disponible.

**2. Le partage salarial/patronal du taux unique n'est pas neutre, et la
proposition ne le fixait pas.** Elle dit « 18 %, salariale et patronale
additionnées ». Le dépôt a partagé moitié-moitié jusqu'au 20 septembre 2026,
faute d'avoir mesuré ; **le programme a tranché ce jour-là, sur la mesure : la
part patronale ne bouge pas — 16,67 points, ce qu'elle vaut aujourd'hui — et la
part salariale tombe de 11,31 à 6,33.** On croirait ce choix sans effet sous
l'incidence intégrale ; il ne l'est pas, pour deux raisons distinctes : la CSG
et la CRDS sont assises sur le BRUT, que le partage déplace ; et la réduction
générale n'efface que des cotisations PATRONALES. À deux fois le SMIC, le gain net
mensuel du partage retenu vaut **+182 € dès le premier mois et +175 € une fois
le brut stabilisé** ; il valait −7 puis +81 sous le moitié-moitié, −426 puis
−141 si les 23 points étaient entièrement salariaux, +412 puis +286 s'ils
étaient entièrement patronaux. Ces quatre lectures isolent le partage : elles
neutralisent la restitution aux salaires décidée le même jour, qui s'ajoute à
toutes et que les réserves 8 et 9 de ce bloc décrivent. Le paramètre pèse donc toujours plus que la
baisse de taux elle-même, et c'est ce qui rend son arbitrage politique.

**Ce que le choix retenu achète, et ce qu'il coûte**, mesuré par
`scripts/partage_taux_unique.py` et détaillé à l'action 56 de la feuille de
route. Il achète l'immédiateté : la baisse est sur la fiche le lendemain de la
réforme, sans hypothèse d'incidence, et elle ne fuit pas, le brut ne bougeant
pas pour grossir l'assiette de la CSG et des autres branches. Il coûte le
brut : celui-ci ne monte pas, donc ni les droits qui en dépendent, ni le crédit
au compte notionnel. Le partage inverse ferait monter le brut de 2,9 %, mais
des années plus tard, amputé du quart en chemin, et de rien du tout au SMIC.
C'est la réserve la plus lourde de ce bloc, et elle n'a pas disparu en étant
tranchée : elle a changé de nature, d'un paramètre non mesuré à un arbitrage
entre le net d'aujourd'hui et le brut de demain.

**3. Le résultat au voisinage du SMIC était négatif, et ne l'est plus.** Il
l'était sous le moitié-moitié, pour une raison qui tient et qu'il faut garder
en tête : la réduction générale dégressive unique efface depuis 2026 la
totalité des cotisations patronales de son périmètre au niveau du SMIC — son
coefficient maximal, <!--chiffre:valeur(data/reference/legislation/prelevements_remuneration.yaml:reduction_generale.coefficient_maximal*100)-->40,21<!--/--> %, est exactement leur somme —, si bien qu'un
salarié au SMIC ne supporte aujourd'hui que ses <!--chiffre:mesure(fiche?exemple=smic&quoi=salarie)-->11,3<!--/--> points salariaux, et que
baisser la part patronale ne lui rend rien. Le partage retenu ne touche pas à
cette part : il ramène la retenue de l'assuré à <!--chiffre:mesure(fiche?exemple=smic&quoi=salarie&systeme=proposition)-->6,33<!--/--> points, et le gain au SMIC
est de **+<!--chiffre:mesure(gain_net?exemple=smic&en=mensuel)-->80<!--/--> € par mois à coût du travail inchangé**, et davantage le premier
mois, à brut inchangé. *Corrigé le 23 septembre 2026* : la phrase disait
l'inverse, ce chiffre pour celui du premier mois.

**Deux réserves subsistent au SMIC, et elles sont de sens opposé.** Le coût du
travail y monte, à brut inchangé, de **66 € par mois** : la part patronale du
pilier capitalisé est hors du périmètre de la réduction générale, donc
l'employeur la verse pour de bon, là où la réduction absorbait ce que le
régime général lui prenait. Ce n'est pas le seul niveau où il bouge, comme
cette réserve l'écrivait jusqu'au 23 septembre 2026 : la réduction s'éteignant
à mesure que le salaire monte, la hausse diminue — 48 € à 1,2 SMIC, 30 € à 1,5,
12 € à 2 — et devient une baisse à 3 SMIC, où la réduction ne mord plus.
`scripts/partage_taux_unique.py` imprime la colonne entière. Et la lecture de long terme y est
impossible en droit, comme la réserve 4 le dit : elle supposerait un brut
inférieur au salaire minimum.

**4. L'incidence intégrale n'est pas praticable au SMIC.** Elle y supposerait un
salaire brut inférieur au salaire minimum, ce que la loi interdit. Dans la
réalité, c'est le coût du travail qui monterait. Le site pose un avertissement
quand le cas se produit ; le modèle, lui, ne recalcule pas la variante « coût du
travail en hausse », qui supposerait de décider ce que l'employeur en fait.

**5. Le gain d'un fonctionnaire et celui d'un salarié du privé ne se comparent
pas terme à terme.** Le site couvre désormais quatre profils, et le découpage
n'est pas celui des familles de statut : c'est celui de ce que l'on sait de
l'employeur. Quand il verse des taux de DROIT COMMUN — un salarié du privé, un
agent d'un régime spécial que la fermeture de 2023 a versé au régime général, un
agent public non titulaire —, le site affiche un coût du travail et le tient
fixe : l'incidence est intégrale. Quand ce qu'il verse est un taux
d'ÉQUILIBRE — <!--chiffre:cellule(data/reference/legislation/contribution_employeur_public.csv:taux*100?annee=2026&regime=fonction_publique_etat)-->82,28<!--/--> % du traitement pour l'État en 2026, <!--chiffre:cellule(data/reference/legislation/contribution_employeur_public.csv:taux*100?annee=2026&regime=cnracl)-->37,65<!--/--> % pour la
CNRACL —, **le site n'affiche pas de coût du travail** : ce taux est fixé pour
que le compte d'affectation spéciale « Pensions » tombe juste, non parce que
l'agent acquerrait <!--chiffre:cellule(data/reference/legislation/contribution_employeur_public.csv:taux*100?annee=2026&regime=fonction_publique_etat)-->82<!--/--> % de son traitement en droits nouveaux, et poser dessus
l'incidence intégrale afficherait une hausse de salaire qui n'existe pas —
soixante-six points de traitement pour un civil de l'État, vingt et un pour un
agent de la CNRACL —, la dette de pensions qu'il finance, elle, restant à payer. Pour
ces statuts, le traitement n'est donc ni tenu fixe ni porté à l'incidence
intégrale : la moitié de ce que l'employeur cesse de verser remonte dans le
traitement, l'autre moitié paie la dette de pensions déjà promises
(`Incidence.PARTAGEE`, décidée le 20 septembre 2026). L'État garde en entier ce
que son taux payait de départs anticipés, que la proposition supprime
(<!--chiffre:cellule(data/reference/legislation/contribution_etat_retraite_seule.csv:taux*-100?population=militaires&poste=avantages_professionnels)-->33,8<!--/--> points de la solde d'un militaire, <!--chiffre:cellule(data/reference/legislation/contribution_etat_retraite_seule.csv:taux*-100?population=civils&poste=avantages_professionnels)-->1,5<!--/--> point du traitement d'un civil
dans le tableau de la Cour des comptes) : seul le reste se partage, depuis le
24 septembre 2026. Le partage est une décision, non une mesure, et mettre le
gain qu'il donne en regard de celui d'un salarié du privé compare deux
hypothèses et non deux statuts. La page le dit à l'endroit où elle affiche le
chiffre. Un indépendant, lui, tient son revenu fixe, et là ce n'est pas une
hypothèse : il n'a pas d'employeur, donc rien à répercuter.

**5 bis. Quatre familles de statut ne reçoivent toujours aucune fiche de paie.**
Les salariés et exploitants agricoles — la MSA a ses propres taux hors
retraite —, l'outre-mer, dont chaque collectivité a sa caisse, les élus, dont
l'indemnité de fonction n'est pas un salaire, et qui n'a pas d'emploi. Mieux
vaut rien qu'un net faux, et c'est un test qui le tient.

**5 ter. Ce que chaque profil laisse dehors.** Pour un fonctionnaire, peu de
chose. La fiche porte sa rémunération entière : son traitement, ses primes et,
depuis 2018, l'indemnité compensatrice de la hausse de la CSG (décret
n° 2017-1889), <!--chiffre:mesure(indemnite_csg?exemple=fonctionnaire)-->31,90<!--/--> € par mois en 2026 pour la fonctionnaire de l'exemple du README.
Elle n'assied la retenue pour pension et la contribution de l'État que sur son
traitement, et sur la prime que la loi y assujettit — l'indemnité de sujétions
spéciales du policier, la prime spéciale de sujétion de l'aide-soignant,
l'indemnité de feu du sapeur-pompier —, avec leurs retenues supplémentaires ;
elle prélève sur les autres primes et sur l'indemnité la cotisation de la RAFP,
<!--chiffre:valeur(data/reference/regimes/rafp.yaml:cotisation.du=2011-01-01.taux_cotisation_retraite*100)-->10<!--/--> % partagés par moitié avec l'employeur, dans la limite de <!--chiffre:valeur(data/reference/regimes/rafp.yaml:cotisation.du=2011-01-01.plafond_primes_traitement*100)-->20<!--/--> % du traitement,
sous les deux systèmes : une réforme de la répartition ne l'atteint pas. Restent
dehors la GIPA et les jours de compte épargne-temps, que la RAFP prend sans
plafond, et l'indemnité exacte de chacun : la fiche la tire du décret et de la
carrière, la rémunération annualisée de l'année d'entrée tenant lieu du premier
mois complet, sans quotité ni congé de maladie ; la saisie d'un net la prête à
un agent payé fin 2017 dont la rémunération a suivi le salaire moyen ; un brut
saisi se lit sans elle, comme le traitement et les primes. La pension de la RAFP
ne compte pas encore l'indemnité, que la fiche prélève : rien n'y manque quand
les primes atteignent déjà le plafond, un douzième des points à qui en touche un
dixième. La proposition ne dit rien de l'indemnité : le dépôt la garde, assise
comme le reste de la rémunération à son taux unique. Le contractuel n'en a pas :
en poste fin 2017, sa cotisation maladie et la contribution de solidarité qu'il
payait en absorbaient presque tout ; recruté depuis, le décret l'exclut. Pour un
indépendant, la contribution à la formation
professionnelle (un forfait de <!--chiffre:illustration()-->0,25<!--/--> % du plafond, et non un taux, laissé dehors
par symétrie avec les taxes sur salaires du privé) et l'assiette minimale que la
loi impose aux très bas revenus, faute de savoir si l'assuré relève d'une de ses
exonérations : le net affiché en bas de barème est un plafond. Ses cotisations
de retraite sont celles de son barème : au régime général depuis 2018,
l'artisan et le commerçant versent <!--chiffre:cellule(data/reference/regimes/taux_cotisation_annuels.csv:valeur*100?regime=regime_general&annee=2026&mesure=taux_plafonne_non_salarie)-->17,15<!--/--> %
sous le plafond et <!--chiffre:cellule(data/reference/regimes/taux_cotisation_annuels.csv:valeur*100?regime=regime_general&annee=2026&mesure=taux_deplafonne_non_salarie)-->0,72<!--/--> % sur la totalité
(D. 633-3), et non les <!--chiffre:valeur(data/reference/regimes/regime_general.yaml:cotisation.du=2023-01-01.taux_cotisation_retraite*100)-->15,45<!--/--> %
et <!--chiffre:cellule(data/reference/regimes/taux_cotisation_annuels.csv:valeur*100?regime=regime_general&annee=2026&mesure=taux_deplafonne)-->2,51<!--/--> % du salarié et de son employeur ; le compte notionnel porte
ce qu'il a versé, comme la fiche de paie le prélève. Sa complémentaire
s'arrêtait de 2013 à 2024 au plafond propre du RCI, <!--chiffre:illustration()-->42 946<!--/--> € en 2024, et
non au plafond de la sécurité sociale. Enfin, pour un agent public non
titulaire, le coefficient maximal de la réduction générale reste celui du décret
— un chiffre national bâti sur les taux du privé —, alors que le périmètre de
son employeur est plus étroit de la CEG et plus large de l'Ircantec ; ce qui
borne la réduction est alors la règle générale, qui interdit d'effacer plus que
ce qui est dû.

Deux statuts portent le profil du salarié du privé, qui n'est pas tout à fait le
leur. Le ministre du culte : ses cotisations de retraite sont assises sur le
salaire déclaré, quand la Cavimac les assoit sur un forfait, le SMIC, et la
fiche lui prélève le chômage, la garantie des salaires et l'aide au logement,
qu'aucun employeur ne doit pour lui. Le maître du privé sous contrat : agent
public que l'État paie, il garde les cotisations de chômage et la mutuelle d'un
salarié du privé.

Pour le salarié de Guadeloupe, de Guyane, de Martinique ou de La Réunion dont
l'employeur relève de la Lodeom — moins de onze salariés, ou l'un des secteurs
que L. 752-3-2 énumère —, la fiche met l'exonération de son barème à la place
de la réduction générale, qui ne la relaie pas au-delà : totale jusqu'à
<!--chiffre:valeur(data/reference/legislation/prelevements_remuneration.yaml:lodeom.baremes.competitivite.seuil_total)-->1,3<!--/--> SMIC (compétitivité), <!--chiffre:valeur(data/reference/legislation/prelevements_remuneration.yaml:lodeom.baremes.competitivite_renforcee.seuil_total)-->2<!--/--> (compétitivité renforcée) ou <!--chiffre:valeur(data/reference/legislation/prelevements_remuneration.yaml:lodeom.baremes.innovation_et_croissance.seuil_total)-->1,7<!--/--> (innovation et
croissance), nulle à <!--chiffre:valeur(data/reference/legislation/prelevements_remuneration.yaml:lodeom.baremes.competitivite.seuil_de_sortie)-->2,2<!--/-->, <!--chiffre:valeur(data/reference/legislation/prelevements_remuneration.yaml:lodeom.baremes.competitivite_renforcee.seuil_de_sortie)-->2,7<!--/--> et <!--chiffre:valeur(data/reference/legislation/prelevements_remuneration.yaml:lodeom.baremes.innovation_et_croissance.seuil_de_sortie)-->3,5<!--/--> SMIC, sur le périmètre de la
réduction générale d'avant 2025, T valant <!--chiffre:valeur(data/reference/legislation/prelevements_remuneration.yaml:lodeom.coefficient_maximal)-->0,3241<!--/--> ; l'employeur y garde
la maladie à <!--chiffre:valeur(data/reference/legislation/prelevements_remuneration.yaml:lodeom.taux_reduits.poste=maladie.taux*100)-->7<!--/--> % et la famille à <!--chiffre:valeur(data/reference/legislation/prelevements_remuneration.yaml:lodeom.taux_reduits.poste=famille.taux*100)-->3,45<!--/--> %, jusqu'à <!--chiffre:tenu(test_les_taux_reduits_s_arretent_a_2_5_et_3_5_smic_de_2023)-->52 416<!--/--> et <!--chiffre:tenu(test_les_taux_reduits_s_arretent_a_2_5_et_3_5_smic_de_2023)-->73 382,40<!--/--> €
par an. Elle ne déplace que le coût du travail, et, sous l'incidence
intégrale, le brut que la proposition en tire ; le net du droit en vigueur ne
bouge pas. Le site la demande d'un menu, « Lodeom de l'employeur », que tous
les emplois portent, métiers et lignes du relevé, et la fiche dit alors
l'exonération à la place de la réduction générale. Restent dehors
Saint-Barthélemy et Saint-Martin, dont la
Lodeom a ses propres barèmes (L. 752-3-3), et Mayotte, où elle n'entre qu'au
1er juillet 2026.

**Le 9 octobre 2026, les primes sur la fiche.** Jusque-là, la fiche prélevait la retenue
pour pension et la contribution de l'État sur les primes aussi : elle sous-estimait
le net d'un agent qui en touche, et surestimait ce que la proposition lui rend —
+36,9 % de traitement net au lieu de +33,1 % pour la fonctionnaire de l'exemple du
README, +42,2 % au lieu de +38,3 % de solde nette pour le militaire (action 138,
étape 9).

**Le 10 octobre 2026, la RAFP, l'indemnité et le taux d'équilibre.** La correction
du 9 octobre avait ôté les primes de la retenue, non de la contribution de
l'État : la dépense que la proposition libère comptait encore 82,28 % des primes,
quand le taux d'équilibre n'est assis que sur le traitement. La fiche ne
prélevait pas non plus la RAFP, 31,15 € par mois pour la fonctionnaire de
l'exemple du README, et ne lui ajoutait pas son indemnité compensatrice de la
CSG, 31,90 €. Corrigé le même jour (action 138, étape 12) : son traitement net
passe de 3 177,20 € à 3 174,90 €, et ce que la proposition lui rend, de
+1 052,91 € à +808,83 € par mois, soit +25,5 % au lieu de +33,1 % — l'assiette
du taux d'équilibre en ôte 7,2 points, la RAFP et l'indemnité 0,1 chacune ; le
militaire passe de +38,3 % à +29,6 %. Le revenu net des indicateurs de cycle de
vie perd 0,8 point de son brut par la RAFP depuis 2005, et en regagne 0,7 par
l'indemnité depuis 2018 ; confronté à TRAJECTOiRE, qui prélève la RAFP et ne
porte pas l'indemnité, le taux de remplacement net des fonctionnaires reste à
0,8 % près.

**6. Le coût du travail affiché est un plancher.** Ne sont comptées ni la taxe
d'apprentissage, ni la contribution à la formation, ni la participation à la
construction, ni le versement mobilité, ni la prévoyance et la mutuelle
d'entreprise. Aucune ne bouge d'un système à l'autre, et plusieurs dépendent de
la commune ou de la taille de l'entreprise ; les porter demanderait de choisir
un employeur type de plus. L'employeur retenu est une entreprise de cinquante
salariés et plus ; sous le seuil, le FNAL et le coefficient de la réduction
générale valent <!--chiffre:illustration()-->0,40<!--/--> point de moins. Le taux d'accidents du travail est le taux
moyen d'OpenFisca (<!--chiffre:valeur(data/reference/legislation/prelevements_remuneration.yaml:profils.salarie_prive.postes.code=accidents_travail.employeur.0.taux*100)-->3,00<!--/--> %), au-dessus du taux net moyen national ; il ne déplace
aucun écart entre systèmes, seulement le niveau du coût affiché.

**7. Les taux sont ceux d'un millésime, appliqués aux années à venir.** Le
barème est celui en vigueur au 1er janvier 2026, reconduit tel quel jusqu'au
départ : le modèle ne prévoit pas la prochaine loi de financement. Les salaires,
le plafond et le SMIC, eux, suivent les séries projetées, si bien que le rapport
du salaire au SMIC — ce qui commande la réduction générale — reste stable. Les
taux viennent d'OpenFisca-France, transcription tierce du Journal officiel :
fiabilité `haute`, jamais `certifiee`. Quatre barèmes ont en revanche été lus à
la source dans l'index LEGI : la réduction générale (L. 241-13, version du
1er janvier 2026, LEGIARTI000053280526) et les trois barèmes d'indépendant que
la réforme de l'assiette unique de 2024 a réécrits et dont OpenFisca porte
encore la rédaction de 2018 — maladie et maternité (D. 621-1 et D. 621-2),
allocations familiales (D. 613-1) et indemnités journalières (D. 621-3). C'est
la réserve à surveiller en sens inverse : là où OpenFisca a du retard, le dépôt
ne le voit que s'il va lire.

**8. La suppression de la taxe sur les salaires ne se voit sur aucune fiche de
paie du modèle, et c'est un manque, pas un oubli.** Depuis le 20 septembre
2026, la proposition supprime les deux impôts du poste « impôts et taxes
affectés » qui sortent d'une rémunération — la taxe sur les salaires, dont
<!--chiffre:illustration()-->58,35<!--/--> % va à la branche vieillesse (L. 131-8, 1°), et le forfait social, qui
lui va en entier (L. 241-3, 1°). Or la taxe sur les salaires n'est due que par
les employeurs NON assujettis à la TVA — hôpitaux, banques, assurances,
associations —, et le profil d'employeur du dépôt est une entreprise de
cinquante salariés et plus assujettie à la TVA : la ligne n'y est pas, et sa
suppression n'y rend donc rien. Un salarié d'hôpital ou d'association verrait,
lui, son coût du travail baisser d'autant, et sous l'hypothèse d'incidence du
module cela remonterait dans son salaire. Le dépôt COMPTE cette suppression
dans l'enveloppe rendue — c'est ce que la page Coût chiffre —, mais ne la
RÉPARTIT sur personne. Le corriger demanderait un cinquième profil, celui de
l'employeur non assujetti, et le barème de la taxe, qui est progressif par
tranches. Même remarque pour le forfait social, assis sur l'intéressement et la
participation, que la fiche du dépôt ne porte pas davantage.

**9. La pension est calculée sur le revenu de la carrière, pas sur le brut que
la fiche affiche.** C'est vrai depuis toujours et cela ne pesait presque rien :
sous l'incidence intégrale, le brut d'un salarié du privé monte de quelques
pour cent, et la pension calculée sur l'ancien brut est sous-estimée d'autant.
Depuis que la contribution d'équilibre d'un employeur public est partagée, cela
pèse beaucoup plus : le traitement d'un fonctionnaire d'État monte d'un quart
sur la fiche sans primes, d'un cinquième à un cinquième de primes, et sa pension
continue d'être calculée sur le traitement d'avant. **Le dépôt sous-estime donc la pension de la proposition pour les
agents publics**, et l'écart est du même ordre que la hausse du traitement. Le
corriger demanderait de reboucler la fiche de paie sur la carrière — le brut
sous la proposition devenant l'assiette de la cotisation —, ce qui est une
boucle de point fixe et non un calcul de plus. La fiche de paie et la pension
restent, pour l'instant, deux lectures d'un même monde qui ne se parlent pas.

Rien de tout cela ne touche une pension, sinon par le brut que la saisie d'un
net tire de la fiche : retiré, le modèle calcule exactement les mêmes six
scénarios d'une carrière saisie en brut.
