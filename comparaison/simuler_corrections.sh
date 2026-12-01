#!/bin/bash
# Comment les corrections n° 2 et n° 12 ont été simulées le 1er décembre 2026,
# dans des copies du modèle posées HORS du dépôt, faute de leurs vrais commits.
# Rien ici n'écrit dans le dépôt. À relancer, ou à remplacer par les vrais
# commits des corrections dès qu'ils existent :
#   git archive <commit> | tar -x -C <copie> ; python scripts/construire_donnees.py
#
#   bash simuler_corrections.sh <dépôt> <dossier des copies>
set -eu
depot=$1
copies=$2
mkdir -p "$copies"

# Correction n° 2 : la fiche des travailleurs manuels, sa borne du 16 mars 1978
# ramenée au 27 juillet 1977 ; le paquet est refait dans la copie (trois minutes).
rm -rf "$copies/simule-n2" && mkdir -p "$copies/simule-n2"
git -C "$depot" archive origin/main | tar -x -C "$copies/simule-n2"
sed -i -e 's/liquidation.date_effet: \[1977-07-01, 1978-03-16\]/liquidation.date_effet: [1977-07-01, 1977-07-27]/' \
    -e 's/liquidation.date_effet: \[1978-03-16, 1983-04-01\]/liquidation.date_effet: [1977-07-27, 1983-04-01]/' \
    "$copies/simule-n2/data/reference/regles/taux_plein_travailleurs_manuels.yaml"
(cd "$copies/simule-n2" && python scripts/construire_donnees.py)

# Correction n° 12 : la constante du moteur, l'année d'où l'activité accessoire
# n'ouvre plus rien au régime général. « a » : 1951, la règle partant des paies
# du 1er octobre 1950 ; « b » : 1950 ; « c » : 1951, et le militaire rangé parmi
# les agents visés jusqu'en 1985 (article 61 du décret n° 46-1378).
for variante in a b c; do
    copie="$copies/simule-n12$variante"
    rm -rf "$copie" && mkdir -p "$copie/moteur"
    cp -r "$depot/moteur/js" "$copie/moteur/js"
    ln -s "$depot/moteur/donnees.json" "$copie/moteur/donnees.json"
    annee=1951; [ "$variante" = b ] && annee=1950
    sed -i "s/^export const ACCESSOIRE_SANS_DROIT_DEPUIS = 1981;/export const ACCESSOIRE_SANS_DROIT_DEPUIS = $annee;/" \
        "$copie/moteur/js/droit/coordonner.js"
done
sed -i 's/|| Object.prototype.hasOwnProperty.call(militaires, principale.affiliation)$/|| (Object.prototype.hasOwnProperty.call(militaires, principale.affiliation) \&\& ligne.annee > 1985)/' \
    "$copies/simule-n12c/moteur/js/droit/coordonner.js"
grep -n "ACCESSOIRE_SANS_DROIT_DEPUIS = \|militaires, principale" "$copies"/simule-n12*/moteur/js/droit/coordonner.js
