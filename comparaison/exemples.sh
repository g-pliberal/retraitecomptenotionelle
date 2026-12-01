#!/bin/bash
# Les exemples chiffrés du compte rendu : la pension du scénario 1, régime par
# régime, sur le dépôt et sur les trois variantes simulées de la correction n° 12.
#   bash exemples.sh <dépôt> <dossier des copies>
depot=$1; copies=$2
ex() {
    echo "== $1"
    for racine in "$depot" "$copies/simule-n12a" "$copies/simule-n12b" "$copies/simule-n12c"; do
        nom=$(basename "$racine"); [ "$racine" = "$depot" ] && nom="modele-publie"
        printf '%-14s ' "$nom"; node pension.mjs "$racine" "$2" 2>&1
    done
}
ex "cheminot né en janvier 1935, salarié du privé en plus de 1970 à 1974, parti à 60 ans" \
   '{"annee_naissance":1935,"mois_naissance":1,"sexe":"H","age_liquidation":60,"nombre_enfants":0,"metiers":[{"affiliation":"agent_sncf","age_debut":20,"niveau_salaire":1.0},{"affiliation":"salarie_prive_non_cadre","age_debut":35,"age_fin":40,"cumul":true,"niveau_salaire":0.3}]}'
ex "militaire né en janvier 1935, engagé de 20 à 45 ans, salarié du privé en plus de 1970 à 1974, puis salarié du privé jusqu'à 65 ans" \
   '{"annee_naissance":1935,"mois_naissance":1,"sexe":"H","age_liquidation":65,"nombre_enfants":0,"metiers":[{"affiliation":"militaire","age_debut":20,"age_fin":45,"niveau_salaire":1.0},{"affiliation":"salarie_prive_non_cadre","age_debut":45,"niveau_salaire":1.0},{"affiliation":"salarie_prive_non_cadre","age_debut":35,"age_fin":40,"cumul":true,"niveau_salaire":0.3}]}'
ex "cheminot né en janvier 1910, salarié du privé en plus la seule année 1950, parti à 60 ans" \
   '{"annee_naissance":1910,"mois_naissance":1,"sexe":"H","age_liquidation":60,"nombre_enfants":0,"metiers":[{"affiliation":"agent_sncf","age_debut":20,"niveau_salaire":1.0},{"affiliation":"salarie_prive_non_cadre","age_debut":40,"age_fin":41,"cumul":true,"niveau_salaire":0.3}]}'
