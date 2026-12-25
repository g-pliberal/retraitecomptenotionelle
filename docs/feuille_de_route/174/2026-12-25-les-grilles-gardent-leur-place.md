# Les grilles du haut d'une page gardent leur place pendant qu'elle arrive

**Le 25 décembre 2026**, une course de GitHub rougit sur
`test_aucune_page_ne_se_decale_en_se_chargeant` : à la page Partager, à
1 440 points, un CLS de 0,090. Le même test passait à la course précédente et
passe ici, et la mise en ligne a attendu une seconde course. Il avait déjà
rougi une fois ainsi les 27 et 29 octobre et le 2 novembre, sans que la page en
cause soit notée ni la raison trouvée.

## La cause

- Une machine chargée peint la page avant d'en avoir lu la fin. Servie en deux
  morceaux, coupée au milieu de la première carte, la page donne ici la même
  signature que là-bas : `div` de 602 à 549, le pied de la carte de 0 à 737.
- Les grilles étaient en `auto-fit`, qui replie les colonnes vides : la
  première case arrivée prenait toute la largeur, puis se réduisait quand la
  suivante arrivait. Coupées avant la troisième case, Coût, Pourquoi changer,
  Carrières types, Droits non cotisés et Méthode bougeaient de même, de 0,019 à
  0,025.
- Sur « Le saviez-vous ? », où l'on avait mesuré 0,016 en ligne le 28 octobre :
  le titre du thème, centré dans une rangée que la carte n'avait pas encore
  ouverte, descendait de 200 points ; et le texte d'une carte sans pied se
  posait tout en bas.
- Ce n'étaient pas les polices : retardées seules, elles déplacent toute la
  page, d'une autre façon.

## Ce qui a changé

- **Le test d'abord** :
  `test_ce_qui_est_peint_garde_sa_place_quand_la_suite_de_la_page_arrive` coupe
  sept pages au bon endroit, huit chargements en sept secondes. Le serveur des
  tests sait envoyer une page en deux temps (`?coupe=<octets>`).
- **La feuille de style** : `auto-fill` pour les cartes, les idées et les
  repères, ceux-ci à trois par rangée au plus ; une rangée de « Le saviez-vous ? »
  a d'emblée la hauteur d'une carte ; le texte d'une carte se centre au lieu de
  se répartir.
- **L'aspect ne change pas** : 6 072 places de cases et de textes, sur sept
  pages, à onze largeurs et aux trois tailles de texte, avant et après, sans
  un écart.

## Ce qui reste

Une coupe au milieu d'un titre, ou de la liste des bulles des régimes, donne
encore de 0,011 à 0,023 : la fenêtre est de quelques dizaines d'octets, et
aucune course ne l'a rencontrée. Si l'une d'elles rougit, la cause est là.
