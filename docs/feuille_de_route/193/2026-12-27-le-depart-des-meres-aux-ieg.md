# Les mères de l'électricité et du gaz partent plus tôt (action 193, 27 décembre 2026)

Suite de `2026-12-26-l-age-de-depart-des-electriciens.md`, qui laissait de côté l'âge des parents. Le modèle ne
servait aucun de ces départs : il fermait leur droit à des mères que leur caisse paie déjà, et leur retirait trop de
décote.

**La règle.** Après quinze ans de services, l'agente qui a eu un enfant avant juillet 2008 ouvrait son droit à 59 ans,
celle qui en a eu deux à 57, celle qui en a trois, ou un enfant invalide à 80 %, à tout âge. Un décret de 2011 éteint
ces départs. Depuis 2017, l'âge remonte de six mois par an avec un enfant, de dix avec deux ; les trois enfants et les
quinze ans doivent être là avant 2017. Le départ au titre d'un enfant invalide reste ouvert. Les années de services
actifs s'y ajoutent, avec un ou deux enfants.

Pension des électriciens et gaziers en euros par an, avant la majoration pour trois enfants ; des agentes de bureau,
sauf mention :

| Née en | Entrée en | Enfants | Son droit s'ouvre | Départ | Avant | Après |
|---|---|---|---|---|---|---|
| juillet 1962 | juillet 1990 | 2 | à 59 ans et 6 mois, et non 62 ans | 62 ans | 25 025 € | 29 465 € |
| juillet 1961 | juillet 1992 | 1 | à 61 ans, et non 61 ans et 8 mois | 62 ans | 21 434 € | 22 455 € |
| juillet 1965 | juillet 1995 | 2 | à 62 ans, et non 62 ans et 9 mois | 63 ans | 27 182 € | 30 580 € |
| juillet 1963, six ans actifs | juillet 1993 | 2 | à 58 ans, et non 59 ans et 8 mois | 61 ans | 25 428 € | 28 464 € |
| juillet 1960 | juillet 1992 | 3 | à tout âge, depuis ses quinze ans de services | 62 ans | 22 010 € | 27 418 € |

- **La pension monte, même sans partir plus tôt** : la décote se compte de l'âge où le droit s'ouvre, et la durée
  exigée est celle de cette année-là. La mère de deux enfants née en 1962 perdait dix-huit trimestres de décote, elle
  en perd sept.
- **La mère de trois enfants qui part depuis 2017** a la durée et la décote de l'année de ses soixante ans, ou celles
  d'un autre droit s'il s'est ouvert plus tôt (circulaires de la caisse n° 2024/10 et 2024/15).
- **Le droit du troisième enfant s'ouvre au bout des deux mois de congé** que la règle demande, et non à sa naissance
  : né après le 29 novembre 2016, il arrive trop tard (circulaire n° 2024/08).
- **Avant juillet 2008, chaque enfant comptait aussi dans les quinze ans de services**, et de 2008 à juin 2014,
  l'enfant né pendant un autre emploi ne donnait rien.
- **Qui avait ouvert son droit avant 2025 garde les règles d'avant**, durée, décote et âge de la surcote, à quelque
  date qu'elle parte (annexe 3, article 45, I ter).
- **Dans 15 carrières de mères sur 130 qui bougent, la pension baisse.** Celle qui partait à un âge où le modèle
  fermait son droit doit la durée de ses soixante ans, plus longue ; celle qui travaille jusqu'à la limite d'âge
  s'arrête jusqu'à un an plus tôt, parce qu'elle a plus vite sa durée ; et la pension servie dès 57 ans est plus
  faible que celle que le modèle repoussait à 64.
- **Les pères n'ont rien** : la loi leur demande un congé ou un temps partiel pris pour chaque enfant, que la saisie
  ne porte pas. La caisse écrit que ces départs « ne concernent quasiment que les femmes ». La page de résultats le
  dit au père qui pourrait y avoir droit.
- **L'abaissement d'un an par trois années de services actifs date de juillet 1968**, et non de 1946 (statut annoté,
  note 56). Aucune pension encore versée n'en dépend.
- **La page de résultats taisait le taux plein** de qui l'a eu à un départ passé, l'a perdu depuis et le retrouve plus
  tard : des mères de trois enfants, ici et dans la fonction publique, quelques militaires et marins. Elle le donne :
  avril 2027 à celle qui est née en mars 1966, entrée aux industries électriques et gazières en janvier 1988.
- **L'enfant invalide à 80 % compte pour deux dans la majoration de pension**, et vaut 10 % à lui seul, s'il est reconnu
  invalide avant ses vingt ans et avant le départ (article 21, I ; circulaire n° 2024/02) ; le modèle le comptait comme
  un autre. La mère d'un enfant unique, née en mars 1966, entrée en janvier 1992 et partie en avril 2024, reçoit
  34 892 € par an au lieu de 31 720. Les douze exemples de la circulaire tombent juste.

Contrôles : cinq exemples publiés par la caisse, qui tombent juste (`cnieg_2024_11_madame_a` et `_b`,
`cnieg_2024_10_madame_x` et `_y`, `cnieg_2024_04_surcote_madame_h`) ; 670 carrières au hasard, avant et après : aucun
homme ni aucune agente sans enfant ne bouge, aucune mère n'ouvre son droit plus tard. Un sixième exemple ne tombe pas
juste, Madame X de la circulaire n° 2024/15 : la caisse y oublie le droit que deux de ses enfants lui ouvraient,
contre ses propres circulaires n° 2024/10 et 2024-04, et le modèle lui sert 13 % de plus. Un second Claude a refait la
règle sur 3 400 mères, en deux fois ; ce qu'il a trouvé est corrigé, ou dit ci-dessous.

Le code est dans `moteur/js/droit/ieg.js` ; la règle, dans la fiche `depart_anticipe_parents_ieg`. La page du
simulateur d'un agent de ces industries, qui prenait plus de quatre secondes, en prend un peu plus d'une
(`carriere.js`, `retours`).

**Reste** :

- le même départ à la SNCF et à la RATP, dont les textes sont lus : trois enfants et quinze ans de services avant
  2017, et, à la RATP, l'âge abaissé pour chaque enfant né avant juillet 2008 ;
- la circulaire de la caisse du 27 octobre 1981, d'où viennent les 59 et 57 ans, que le statut annoté cite sans la
  reproduire ;
- depuis 2025, la mère de deux enfants qui a aussi des services actifs, née en 1965 ou 1966 : l'âge où sa décote
  s'annule est celui des agents sans enfant, faute d'exemple de la caisse ;
- la majoration pour enfants, servie dès le départ quand le statut demande de les avoir élevés neuf ans (article 21,
  I) ; à la SNCF et à la RATP, elle commence aux seize ans de l'enfant ;
- la pension de l'orphelin invalide, qui le retire de la majoration de la réversion tant qu'elle est servie
  (article 21, IV) ;
- la mère de trois enfants qui avait aussi droit à une carrière longue, ou à un départ pour inaptitude ou handicap :
  la caisse lit sa durée au plus ancien de ces droits, le modèle à celui des enfants ou des services ;
- la mère qui avait l'âge et les services avant juin 2014, et dont un enfant est né quand elle travaillait ailleurs :
  le modèle date son droit de la réforme qui le lui donne, ce qu'aucun texte ne dit (environ 1 % de sa pension).
