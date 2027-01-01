# Action 153 : le partage de la réversion Agirc-Arrco entre trois conjoints

Le 1er janvier 2027. La note du même jour sur la réversion de l'Agirc laissait une erreur,
dont la formule manquait au guide réglementaire : la part du conjoint quand le défunt
avait divorcé deux fois, une avant juillet 1980, l'autre après.

**Les sources.** La convention du 14 mars 1947, annexe I, article 13 quinquiès, § 2
(page 44 de la copie gardée au dossier du projet). L'accord du 17 novembre 2017,
article 113, dans l'index KALI. La circulaire 2020-02-DRJ, fiche 6, II.2.2 et II.3. La
fiche pratique de l'Agirc-Arrco du 2e trimestre 2006, « Pension de réversion, règles de
partage », qui donne la même formule aux deux régimes.

**La règle.** Chacun reçoit la réversion au prorata de son mariage. Mais au conjoint
épousé avant le 13 janvier 1998, l'Agirc-Arrco compte aussi le mariage que le défunt avait
dissous avant le 1er juillet 1980. Seul avec ce premier conjoint, il reçoit tout. Quand un
second a divorcé depuis, il reçoit la somme de son mariage et du premier, rapportée à celle
des trois.

**Le premier conjoint remarié.** Son mariage ne compte à personne : ni à lui, ni au
conjoint. Prise à la lettre, la convention donnerait alors tout au conjoint ; le guide et
la circulaire tranchent : « Il n'est donc pas tenu compte des mariages que le participant
avait contractés avec des conjoints décédés ou remariés ».

**Ce qui était faux.** Le modèle ne donnait tout au conjoint que si aucun divorce n'avait
suivi juin 1980. Avec un second divorce, il ne lui comptait que son propre mariage ; et si
ce second conjoint s'était remarié, il partageait encore avec le premier. Un mariage de
moins d'un mois valait zéro : la caisse en compte un.

**Ce qui bouge.** Un cadre né en 1940, payé deux fois le salaire moyen, parti à soixante
ans, meurt en mai 2016. Il avait été marié de juin 1962 à juin 1975, 156 mois, puis de
septembre 1980 à septembre 1990, 120 mois, et depuis juin 1992 à son conjoint, 287 mois.

| Réversion du conjoint, par an | Avant | Après |
|---|---|---|
| Sa part, à l'Agirc et à l'Arrco | 287 / 563, 51,0 % | 443 / 563, 78,7 % |
| Agirc et Arrco | 4 476,93 € | 6 910,38 € |
| Régime général | 4 427,34 € | 3 985,01 € |
| Ensemble | 8 904,27 € | 10 895,38 € |

Le régime général partage toujours entre les trois. Il baisse parce que sa majoration de
11,1 %, 442,34 €, est réservée aux petites retraites, complémentaires comprises
(L. 353-6) : le conjoint dépasse désormais le plafond. C'est le témoin
`reversion_agirc_arrco_trois_conjoints`. Aucun autre témoin de simulation ne bouge.

**La page.** À l'Agirc et à l'Arrco, elle dit que le mariage dissous avant juillet 1980
compte avec celui du conjoint ; l'aide de la saisie le dit aussi.

**La relecture.** Un second modèle a tiré la règle des textes, puis l'a confrontée au
moteur sur 8 133 carrières : aucun écart, et aucun autre régime ne change de part. Il a
fait compléter la fiche, les tests et cette note.

## Ce qui reste, pour qui reprendra

Le travail s'arrête ici, sur décision du 1er janvier. Rien de ce qui suit n'est commencé.
Les fiches déclarent ces écarts, sauf celui du versement unique, que dit la note du
31 décembre sur la réversion.

**À la réversion de l'Agirc et de l'Arrco, où le texte est clair.** Les références sont
celles du guide réglementaire de mars 2016 et de la circulaire 2020-02-DRJ, au dossier du
projet, `sources/agirc-arrco/`.

- La majoration pour enfants à charge se reverse au conjoint, et le modèle l'oublie : 5 %
  par enfant des droits du défunt, sans son coefficient d'anticipation, jusqu'à la fin de
  la charge. Entière à l'Arrco depuis 1999 (X.4.2.1.3, b, et X.3.5.2.2) et dans le régime
  unifié (fiche 6, I.1.2.2, 2) ; au taux de la réversion à l'Agirc depuis 2012 (X.3.5.2.2).
  C'est le point qui pèse le plus : commencer par lui.
- Le remariage d'un précédent conjoint se juge au jour où la première réversion prend effet
  (VIII.4.7.1.5, 1, a), et non au décès. Il faut pour cela dater aussi la réversion des
  précédents conjoints.
- Avant 2019, le seuil du versement unique se compare à l'allocation, majorations comprises ;
  le modèle compare le nombre de points.
- La réversion de l'Agirc d'une retraite prise avant 1992, quand le conjoint n'a pas l'âge au
  décès, attend le trimestre civil qui suit (VIII.4.4, 5, b).
- À vérifier d'abord dans le texte : le veuf d'une cadre morte du 17 mai 1990 à février 1994,
  à cinquante ans pour les droits acquis depuis 1990 (VIII.4.5.1) ; la majoration d'un assuré
  mort en activité, selon le jour où la réversion prend effet (X.3.4.2) ; le pourcentage de
  la majoration de l'Agirc servie de 1994 à 1996 (X.4.1.2).

Aucun texte lu ne règle la majoration de l'Arrco d'avant 1999, les âges propres à chaque
caisse, le jour de paiement d'une allocation annuelle, ni le partage d'avant 1998. Et le
modèle ne sait pas que le défunt avait épousé deux fois le même conjoint, dont la caisse
additionne les deux mariages : la saisie ne le demande pas.

**À la réversion des chirurgiens-dentistes.** La fiche `reversion_carcdsf` dit que le
conjoint peut la demander dès soixante ans, minorée de 1,25 % par trimestre ; le modèle ne
la sert qu'à soixante-cinq. Vérifier d'abord qu'aucun autre travail n'est ouvert sur les
caisses des professions libérales.
