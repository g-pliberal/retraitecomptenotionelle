# Le mois d'entrée d'un relevé, l'année où un régime ferme

**La demande.** Lot 6 de l'évaluation du dossier de GPT, accordé par le
propriétaire le 22 décembre 2026. Un relevé ne porte que l'année : « 2023 »
s'y lisait janvier 2023, et l'embauché d'octobre à la RATP, fermée aux
recrutés depuis le 1er septembre, gardait le régime spécial. La saisie par
métier, datée au mois, le refusait déjà ; elle ne change pas.

**Ce qui est fait.** Neuf statuts ferment en cours d'année : la RATP, les IEG,
les clercs de notaire, la Banque de France et le CESE en septembre 2023, les
mineurs en septembre 2010, les agents de la CANSSM en mai 2005, les deux
catégories des chemins de fer secondaires en octobre 1954
(`Affiliations.fermetureEnCoursDAnnee`). Quand la première année d'emploi sous
l'un d'eux est celle de sa fermeture, la page demande le mois
(`entree_<statut>=AAAA-MM`). Avant la fermeture, l'ancien régime ; ce mois-là
ou après, le refus de la saisie par métier, qui nomme le statut de droit commun
et son code. Sans mois, le calcul suppose comme avant une entrée d'avant la
fermeture, et la page le dit : une adresse déjà partagée rend le même chiffre.

Le relevé d'info-retraite date ses périodes : déposé, il donne le mois, que
personne n'a à redire (`moisDEntreeLus`, `releve-lu.js`). Toute période datée du
statut compte, même sans montant ou de maladie ; commencée une année d'avant,
elle vaut janvier.

**Ce que montrent les mesures.** Les 1 011 témoins de simulation ne bougent
pas ; un s'ajoute, `releve_entree_l_annee_de_la_fermeture`. Né en 1998, entré
en 2023 à 30 000 € par an, parti à 64 ans : 29 340 € par an à la RATP ;
25 045 € au régime général et à l'Agirc-Arrco, son droit s'il est entré en
octobre.

**La relecture** (Opus 5.6, qui n'avait pas écrit le code) a trouvé cinq
défauts, corrigés avec leurs tests ; le plus grave, un mois repris trop tard
d'un relevé daté, aurait fait refuser un agent d'avant la fermeture.

**Ce qui reste.** Les retours à la CRPCEN et aux IEG se datent toujours de
janvier, sur un relevé comme par métier : seul celui qui y revient en 2023
après plus de dix ans d'absence en dépend.
