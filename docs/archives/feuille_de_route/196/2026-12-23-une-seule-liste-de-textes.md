# Une seule liste de textes, une seule population, les codes dans la fiche

*Action 196, fin des étapes B et C, étape D et clôture, 23 décembre 2026.*

**Les textes.** Un régime les écrit une fois, dans `inventaire.textes` ; ceux
que sa fiche cite y portent `fiche` : `true`, ou la phrase où elle dit ce qu'on
y lit. `caisse.textes` est refusé au chargement. Le test aux 22 premiers signes
n'a plus d'objet ; un autre refuse qu'un texte soit écrit deux fois.
Comparées par identifiant, 27 fiches ne partageaient aucun texte avec leur
ligne : pour la plupart, le même décret, sans son identifiant à l'inventaire,
qui le prend de la fiche. Quatre n'en citaient vraiment aucun ; elles citent
désormais le texte qui dit qui est affilié, ou quelles règles s'appliquent :
L. 640-1 (CNAVPL), L. 651-1 (CNBF), L. 722-20 et L. 732-18 du code rural (MSA).

**Des rédactions périmées.** Relevées en passant, à l'index LEGI du 20 décembre
2026 : quatorze fiches liaient une rédaction abrogée. Elles
mènent à celle du jour : sages-femmes, auxiliaires médicaux, vétérinaires,
Cipav, Saint-Pierre-et-Miquelon, IEG, RAAP, RACD, RACL, micro-entrepreneurs
(L. 613-7, qui a pris la suite de L. 133-6-8), Opéra, RCI, régies ferroviaires,
sapeurs-pompiers. Aucun test ne le garde : l'index n'est pas dans le dépôt.

**La population.** Une phrase, `population`, que lisent le modèle, l'inventaire
et la fiche ; ce que l'ancien champ racontait de plus est aux `notes` du régime.
C'est la phrase de la fiche, relue le jour même, sauf trois, corrigées : les
marins (la plaisance manquait), les exploitants agricoles (les conjoints et les
aides familiaux), les mines (des cotisants y restent).

**Les effectifs.** `caisse.chiffres` dit qui suit la caisse et sous quel code ;
`drees` et `section_cnavpl`, dans `_gestionnaires.yaml`, le disent des
organismes. Les six listes de `caisses_du_site.py` et ses deux tables sont
parties, et le paquet porte les mêmes chiffres.

**Les nombres.** Un seul restait tapé quand la règle le porte : les 40 ans du
ballet de l'Opéra. Le test compare aussi, désormais, l'âge d'ouverture et le taux
plein, et la phrase `fait`. La valeur du point de la RCO, que porte
`valeurs_point.csv`, est tenue par un test. Les autres montants — le prix d'achat
des points de l'Ircec, une subvention — ne sont dans aucun champ : la phrase les
donne avec leur année.

**Vérifié.** Onze tests nouveaux ou changés, vus rouges ; hors ces textes et ces
phrases, le paquet est identique, et aucune simulation témoin ne bouge.

**Reste.** `scripts/tableau_de_bord.py` garde sa propre table des codes de la
DREES, par régime (`CAISSES`), pour peser la couverture. L'arrêté du 13 novembre
1963, que cite la fiche des gérants de tabac, est lié à sa dernière rédaction
connue de l'index, close en 2006.
