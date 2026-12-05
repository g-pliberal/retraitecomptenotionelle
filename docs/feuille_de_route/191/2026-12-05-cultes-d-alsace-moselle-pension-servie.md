# Cultes d'Alsace-Moselle : la pension de l'État du ministre, servie par le moteur

**Reprise, au 5 décembre 2026.** Le statut `ministre_culte_concordataire` route
le ministre d'un culte reconnu d'Alsace-Moselle au régime
`cultes_alsace_moselle`, et le moteur sert sa pension au barème de 1873 :
rien sous dix années, 20/60 à dix, 1/60 par année jusqu'à trente, 1/120
au-delà, 45/60 au plus. Restent, une session chacune : la réversion aux
veuves et orphelins (fiche `cultes_alsace_moselle_reversion`, 50 % et 10 %) ;
le temps de service de l'ordonnance de 1910 (fiche
`cultes_alsace_moselle_services`) ; la place du statut dans la saisie du
site, que la zone du site décide. La pratique du bureau des cultes
(arrondi, revalorisation, émoluments) attend la question au bureau. Détail :
cette note.

**La demande.** Le 4 décembre au soir, porter le manque du fichier de régime,
puis brancher le moteur, en deux envois, sur Opus 5.5, relu sur Fable 5.2.

**Fait.**

- Premier envoi (f2ec1c1) : le texte du manque proposé le 29 novembre.
- Second envoi : le statut (`legislation/affiliations.yaml`), les trois
  périodes de liquidation du régime (âge qui présume l'incapacité : 70 ans,
  65 ans au 6 mars 1978, 60 ans au 25 juin 2001), sans retenue ;
  l'interrupteur `bareme_de_1873`, que la fiche de la pension déclare
  (`code.interrupteurs`), lu par `liquider.js` (`tauxDuBaremeDe1873`) ; la
  fiche passe `approchee`, avec ses approximations.
- Tests : `tests/test_cultes_alsace_moselle.py`, vu rouge (statut inconnu),
  puis vert. Le curé de quarante années à l'indice majoré 565, parti à
  soixante ans en février 2026 : 33 376,47 € × 45/60 = 25 032,35 € par an,
  0 € jusque-là. Le pasteur de vingt-cinq années, 35/60 ; huit années, rien.
  `test_taux_de_cotisation_plausibles` admet le régime sans retenue.
- Témoins : aucune pension ne bouge, aux six scénarios, sur les 988 cas.

**La relecture sur Fable 5.2.** Barème, bornes, cas chiffrés et code
conformes. Corrigés sur sa demande : l'interrupteur au schéma (`renvoi`),
deux citations guillemetées que la fiche ne porte pas (L. 382-15, base
Ircantec), mises en paraphrase, et quatre approximations ajoutées (l'âge lu
à la date d'effet, la pension de besoin, la majoration pour enfants de 1930,
le ministre parti avant dix années, sans coordination).

**Limites.** Les scénarios de la proposition ne créditent rien sur ces
années, faute de retenue : à reprendre avec le taux implicite de l'État
(action 129). L.382-15 reste à lire au texte, pour la fiche.
