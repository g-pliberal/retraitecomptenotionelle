# La durée requise des régimes en points (action 193, 24 décembre 2026)

Suite de la note du 23 décembre sur le CESE. Le moteur opposait à la CNAVPL, à la CIPAV,
à la CNBF complémentaire et à la MSA des exploitants la plus longue durée des régimes en
annuités de la carrière. Chacune lit désormais celle que son texte nomme, la durée de la
génération (L. 643-3 CSS, L. 732-25 du code rural) : `dureeDuRegimeEnPoints`,
`moteur/js/droit/liquider.js`.

Né en 1960, à la RATP de 24 à 40 ans puis libéral, parti à 62 ans avec 152 trimestres :
167 trimestres requis et non 154, coefficient de 0,8125 et non 0,975. CNAVPL
6 263 → 5 219 €, CIPAV 19 096 → 15 913 €, total 41 541 → 37 314 € par an.

Le même écart touchait les anciens de la SNCF, des IEG, de la marine (150 trimestres à
toute génération), des emplois actifs de la fonction publique et, aux
générations 1945 ou 1952 mesurées, des sédentaires de l'État, de la Banque de France et du notariat. Exploitant agricole né en 1960, ancien de la SNCF :
11 110 → 9 583 € à la MSA. Il touchait aussi le mineur, à qui l'Arrco opposait les 120
trimestres des mines : né en 1945, parti à 62 ans avec 140 trimestres, CARCOM
4 513 → 3 972 €.

La relecture a trouvé une seconde erreur, que la première masquait : les 154 à 158
trimestres des exploitants nés de 1945 à 1947 ne valent que pour les pensions d'avant 2009
(R. 732-39) ; ensuite, 160. Né en 1945, parti en 2009 avec 152 trimestres : 11 830 →
11 273 €. La surcote lit la même durée : né en 1943, parti en 2009 à 66 ans avec 172
trimestres, 16 076 → 14 711 €. Dans l'autre sens, un salarié né en 1945 devenu exploitant et parti en 2007 en
doit 154 et non 160 : 7 620 → 8 374 €.

L'Agirc-Arrco et l'Ircantec suivent le taux plein de la base, comme avant. Avant 2004, rien
ne bouge pour les libéraux : aucun texte lu ne dit la durée que leurs complémentaires
opposaient.

**Reste.** L'âge du taux plein proposé (`ageTauxPleinDroit`) ne lit que les régimes en
annuités : à un ancien de la SNCF devenu libéral, il peut proposer un âge où la CNAVPL est
encore minorée. Quand les pensions partent à deux dates, la durée affichée est celle du
seul départ principal : 154 pour l'ancien de la SNCF devenu avocat, dont la CNBF en demande
167 ; `cumul.js` lit ce nombre. Ni l'un ni l'autre n'est mesuré.
Le mineur devenu salarié à Saint-Pierre-et-Miquelon, cas rarissime, devrait suivre cette
base à l'Arrco, et non la durée du régime général.
