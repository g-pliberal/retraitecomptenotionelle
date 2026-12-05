# Les vétérinaires cotisent au trimestre civil la première et la dernière année

Le 5 décembre 2026, suite de `2026-12-04-carpv-grille-2001-2015.md`, sur la
lecture que le lot du 4 décembre retient faute que le texte tranche (Q11 ;
dossier du projet, `architecture/lot-du-4-decembre-par-les-sources/`). Règle 1
du projet ; relu sur Fable 5.2.

**Lu.** Statuts captés en 2013 et arrêtés de 2014 et 2015 : la cotisation
« est due à compter du premier jour du trimestre civil suivant son
installation », et, à la radiation, « tout trimestre commencé étant dû ».
Statuts de 2021 (article 44), puis décret n° 50-1318, article 2, depuis le
1er juillet 2026 : « proratisée au nombre de trimestres », et « reste due
jusqu'au dernier jour du trimestre civil suivant la date de cessation ».

**Corrigé.** Un champ versionné, `prorata_au_trimestre_civil`, sur les
périodes de la fiche depuis 2013, que lit `partAuTrimestreCivil`
(`moteur/js/droit/acquerir.js`), par `partDeLExercice` : les points et le
compte. La dernière année compte ses trimestres commencés ; la première, les
trimestres qui suivent l'installation, et le sien quand elle en ouvre un (le
livret de 2026, pour l'invalidité-décès). Une année isolée, ou entre deux,
reste au mois ; avant 2013, aucun texte lu. Aucun autre régime ne porte le
champ ; la CAVAMAC suit le même chemin qu'avant.

**Ce qui bouge.** Né le 10 janvier 1961, vétérinaire de janvier 2019 à
janvier 2026 en classe B, parti le 1er février 2026 : 116,25 points au lieu
de 113,42, 4 596,53 € par an au lieu de 4 484,50 € (+2,5 %). Installé le
1er février 2019 : 12 points en 2019 au lieu de 14,67, 4 438,37 €. Trois
témoins vétérinaires, +0,29 % à +0,31 % au scénario 1, +0,3 à +0,4 % au
compte notionnel.

**Reste.** La réponse de la caisse à Q11 (un trimestre de plus à la
cessation depuis 2021, +168 € dans l'exemple ; l'installation au 1er avril à
la lettre des statuts, -158 €) ; la règle de 2011 et 2012, que la capture de
2013 laisse supposer.
