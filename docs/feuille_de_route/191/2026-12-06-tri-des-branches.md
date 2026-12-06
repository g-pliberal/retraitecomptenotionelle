# Le tri des branches hors de `main`, au 6 décembre 2026

**La demande.** Gilles : supprimer les branches déjà dans `main`, verser le
reste selon la lecture la mieux sourcée, laisser les chantiers en cours
(buralistes, militaires, surcote agricole, CARCOM).

**Le relevé.** 44 branches hors de `main`. Un clone superficiel les montrait
toutes sans ancêtre commun : il faut `git fetch --unshallow` avant de
comparer. Trente et une sont déjà dans `main`, par leurs commits ou par un
contenu que `main` a repris puis dépassé : les dix `ccr-…`, dix-neuf
`claude/…`, `veille-2026-10-19` et `attente/pension-servie-points`. La
CAVOM de `gul5sz` décrivait encore les classes au rendement, que `main`
compte désormais en points.

**Versé.** La règle de Mayotte (trois enfants, `tobknu`), sa note et son
entrée de veille ; le relevé du simulateur de la CNRACL sur le cumul
(`sources_a_explorer.yaml`) ; la note du classement des renvois par le poids
de leur date (étape 4 de la note 0009), close.

**Écarté, gardé dans l'archive** (`archives/patchs-du-projet`) : la lecture
« 160 trimestres pour toutes les générations » du RETREP, que la relecture
a écartée au texte ; la variante de la durée au mois des régimes spéciaux,
un instrument de mesure ; l'essai des points de la CARMF depuis 1996, déjà
certifié dans `main`.

**Reste.** Les fiches des enfants et de la réversion de la CRPCEN, lues au
texte (un chantier de règle, sur Opus, relu sur Fable) ; la table des
références de l'action 137 et sa carte de justesse, en attente de l'état
calculé de l'action 194 ; la surcote agricole, à son chantier ;
`jaune-2027`, miroir du jaune budgétaire que `data/sources.yaml` cite, à
garder. Le jeton d'une session ne supprime pas de branche (403) : la liste
des branches à supprimer est remise au propriétaire.
