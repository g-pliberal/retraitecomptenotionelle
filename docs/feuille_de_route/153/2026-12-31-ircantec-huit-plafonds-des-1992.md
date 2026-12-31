# Action 153 : l'assiette de l'Ircantec va jusqu'à huit plafonds dès 1992

Le 31 décembre 2026. Une relecture des tests a trouvé que deux d'entre eux
exigeaient un désaccord avec OpenFisca là où OpenFisca avait raison.

**Le droit.** L'article 7 du décret n° 70-1277 limite l'assiette des
cotisations à 4,75 plafonds de la sécurité sociale. Le décret n° 91-1375 du
30 décembre 1991 y ajoute : « A compter du 1er janvier 1992, cette limite est
portée à huit fois ce plafond » (`LEGIARTI000006368125`). L'arrêté des taux du
même jour appelle les cotisations « entre le plafond visé ci-dessus et huit
fois ledit plafond » (`JORFTEXT000000685421`). Les barèmes de l'IPP disent de
même.

**L'erreur.** Le modèle gardait 4,75 plafonds jusqu'en 2008. Il s'appuyait sur
le décret n° 2008-996, qui récrit l'article et n'y laisse que « huit fois » :
une nouvelle rédaction avait été prise pour un changement de règle. Deux tests
et le registre des autres modèles donnaient tort à OpenFisca pour cela.

**Ce qui change.**

- `regimes/ircantec.yaml` : la tranche B va d'un à huit plafonds dès 1992.
- La règle a sa fiche, `ircantec_limite_de_l_assiette`, qui répond aux onze
  rédactions de l'article ; la réforme de 1992 entre au calendrier.
- `tests/test_ircantec_taux_de_cotisation.py` pose les points de 1991, de 1992
  et de 2008 à la main, depuis les textes. `tests/test_oracle.py` lit la limite
  dans les cotisations d'OpenFisca, année par année, et compare les points de
  ses onze carrières, qui concordent au millième.

**Ce qui bouge.** La pension des contractuels payés plus de 4,75 plafonds une
année au moins de 1992 à 2008, soit plus de 158 061 € en 2008. Né en 1957,
contractuel de 1985 à 2019, parti à 63 ans en 2020, au coefficient
d'anticipation de 0,83, par an :

| Salaire, en plafonds | Ircantec avant | Ircantec après | En tout avant | En tout après |
|---|---:|---:|---:|---:|
| 4,75 et moins | inchangée | inchangée | inchangé | inchangé |
| 6 | 87 109 € | 99 949 € | 99 492 € | 112 332 € |
| 8 et plus | 98 763 € | 132 146 € | 111 146 € | 144 530 € |

Aucun des 1 064 témoins de simulation ne bouge, ni la page Coût : personne n'y
est payé autant à l'Ircantec.

**La même erreur ailleurs.** Cherchée là où l'assiette se compte en plafonds et
change au fil des ans : dans les textes des artisans, des commerçants, de la
base des libéraux, des dentistes, des médecins, de l'IPACTE et de l'IGRANTE,
et dans les fiches de la Cipav et des navigants. Aucune autre. Un commentaire
du code datait de 2004 les quatre plafonds des artisans, qui sont de 1997 ;
les données, elles, étaient justes.

**Un écart expliqué.** En 1991, OpenFisca et le modèle n'ont pas le même taux.
L'arrêté du 28 mars 1991 l'a relevé au 1er avril : OpenFisca lit le
1er janvier, le modèle porte la moyenne de l'année que publie la Caisse des
dépôts. Le modèle a raison.

**La relecture.** Un second Opus a relu la règle avant l'envoi, textes d'abord :
la limite et ses dates sont justes. Il a trouvé la fiche muette sur quatre
points, qu'elle dit maintenant parmi ses approximations : les employeurs
simultanés, les médecins hospitaliers, les agents hors de la métropole, l'année
incomplète.

**Reste.**

- **Les employeurs simultanés : le modèle s'écarte du texte.** Qui a plusieurs
  employeurs et le leur déclare partage ses tranches entre eux (article 7,
  paragraphe 6, depuis 1979 ; tous employeurs compris depuis 1993). Le modèle
  donne à chaque activité son propre plafond, donc trop peu de points à qui le
  dépasse en additionnant ses emplois : contractuel à 0,6 plafond et salarié du
  privé à 0,9 en 2008, 311 points au lieu de 529. L'Agirc-Arrco partage de même
  sa tranche 1 (circulaire 2019-1-DRJ, fiche 3, II.1.2.4 ; L. 242-3 du code de
  la sécurité sociale). À corriger aux deux régimes, dans une étape à part.
- Lire la limite de 1992 dans une publication de l'Ircantec : ses sites étaient
  fermés le jour de la correction. Les textes sont sans ambiguïté.
- Relire de la même façon les vingt-six autres erreurs prêtées à OpenFisca,
  avant tout signalement.
