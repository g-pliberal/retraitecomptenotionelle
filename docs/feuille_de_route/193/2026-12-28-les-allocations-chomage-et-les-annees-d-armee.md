# Les allocations chômage s'arrêtent à l'âge du régime général, et les années d'armée font la pension civile (action 193, 28 décembre 2026)

Suite de `2026-12-28-l-annee-du-changement-d-emploi.md`, dont elle ferme deux restes : le chômeur dont un régime s'ouvre tôt, et
l'ancien militaire devenu agent communal.

## Le chômeur dont un régime s'ouvre tôt

**Ce qui était faux.** Le modèle cessait d'indemniser le chômeur à l'âge du premier de ses régimes : dès la cinquantaine, à
l'ancien policier, à l'ancien cheminot ou à l'ancien navigant. Le code du travail lit l'âge et la durée du régime général
(L. 351-19, puis L. 5421-4 depuis 2008) : l'allocation cesse à l'âge légal de qui a la durée du taux plein, et à l'âge du taux
plein automatique pour les autres. À Mayotte, les âges sont ceux de la caisse de l'île (L. 5524-2).

## L'ancien militaire sans pension militaire

**Ce qui était faux.** Moins de quinze ans d'armée n'ouvrent pas de pension militaire à qui s'est engagé avant 2014 (code des
pensions, L. 6). Le modèle envoyait ces années au régime général, même à qui entrait ensuite dans une commune, un hôpital ou un
atelier de l'État. Or la pension civile les compte (L. 5, 2° ; décret n° 2003-1306, article 8, pour la CNRACL ; décret
n° 2004-1056, article 4, pour les ouvriers de l'État) : une seule pension, sur tous les services.

Quatre règles qui s'ensuivent :

- **le militaire déjà pensionné** garde sa pension, et ses années d'armée ne sont pas payées deux fois ; mais elles comptent
  pour les deux ans, ou les quinze ans d'avant 2011, qui ouvrent la pension d'un emploi communal court ;
- **qui finit sa carrière sous l'uniforme** a une pension militaire sur tous ses services, civils compris, s'il en réunit la
  durée ; sa décote ne lit que la durée des services militaires (L. 14, II) ;
- **s'il ne la réunit pas**, il garde la pension civile que son emploi d'avant lui avait acquise, à l'âge du fonctionnaire, et
  ses seules années d'armée vont au régime général (L. 65) ;
- **radié pour invalidité**, il a sa pension sans condition de durée (L. 6, 2°).

| Carrière | Avant | Après |
|---|---|---|
| Né en janvier 1960, policier de 1980 à 2001, puis salarié, au chômage de 2016 à 2021, parti en janvier 2023 | 20 391 € par an | 27 261 € |
| Né en janvier 1958, agent de la SNCF de 1978 à 1994, puis salarié, au chômage de 2014 à 2020, parti en janvier 2021 | 22 375 € | 24 707 € |
| Né en janvier 1962, militaire de 1985 à 1994, agent communal depuis 1995, parti en juillet 2024 | 24 104 € | 27 011 € |
| Le même, ouvrier de l'État depuis 1995 | 26 853 € | 30 692 € |
| Le même, agent communal de 1995 à 1999, puis salarié | 23 121 € | 21 515 € |
| Né en janvier 1960, salarié en 1980, à l'État de 2005 à 2011, militaire de 2012 à 2015, puis salarié, parti en janvier 2024 | 30 839 € | 31 068 € |

L'avant-dernière carrière y perd : ses quinze ans font une pension de la CNRACL, arrêtée à son traitement de 1999, quand le
modèle les comptait tous au régime général et à l'Ircantec.

**Une règle voisine** : le médecin conventionné installé en cours d'année 1972, avant le 1er juillet, ne doit la cotisation et
les points du régime des avantages sociaux vieillesse que pour les mois exercés depuis ce jour, et non pour la moitié des siens.

**Les vérifications.** Un second Opus a relu le code et les textes cinq fois. Chaque faute qu'il a trouvée est corrigée, avec son
test écrit d'abord (`tests/test_services_au_mois.py`, `tests/test_interpenetration.py`, `tests/test_chomage_complementaires.py`).
Sur environ trois mille carrières tirées au hasard, seules bougent celles qui mêlent l'armée et un emploi civil public, ou le
chômage et un régime qui s'ouvre tôt ; aucune ne perd de trimestre, ni n'en compte un deux fois. La pension d'un militaire ou
d'un fonctionnaire de toujours ne change pas.

Les règles sont dans les fiches `fin_indemnisation_chomage`, `interpenetration_fonction_publique`,
`retablissement_fonction_publique` et `ouverture_pension_militaire` ; le code, dans `coordonner.js` (`regimesInterpenetres`,
`droitAPension`), `ouvrir.js` (`periodesDeLIndemnisation`, `droitMilitaire`) et `limite_age.js` (`regimesDeLEmploi`).

**Reste** :

- le navigant sans emploi : le modèle lui compte des années que sa caisse ne valide pas, ou pas dans le montant de la pension
  (code des transports, R. 6527-28 et R. 6527-29 ; notice « Validations gratuites, versements de cotisations et rachats » de
  janvier 2026). C'est l'étape suivante ;
- le militaire déjà pensionné qui prend ensuite un emploi civil de l'État : le modèle lui sert une seule pension, quand il en a
  deux (L. 77) ;
- la pension militaire qui réunit des services civils est servie au départ déclaré, et non à la sortie de l'armée ;
- l'agent communal devenu militaire, et pensionné par l'armée seule, garde deux pensions, quand L. 11, 2° et L. 77 n'en font
  qu'une ;
- la décote du fonctionnaire de longue date devenu militaire sur le tard suit la lettre de L. 14, II : aucun exemple de caisse
  ne la confirme ;
- le chômeur physiquement inapte, et le mineur titulaire de sa « pension normale », que le règlement d'assurance chômage
  n'indemnise plus : le modèle les laisse indemnisés.
