#!/usr/bin/env bash
# Dit si une version plus récente que celle de la course a déjà passé la suite
# (action 135) : les courses se suivent de front, et la plus ancienne peut finir
# la dernière. Lancé par le travail `en_ligne` de `.github/workflows/tests.yml`,
# un déploiement à la fois, juste avant de déployer, dans un clone posé sur les
# sources de la course. Une version plus récente mais rouge ne retient rien.
#
# Sortie : `depasse=oui` dans GITHUB_OUTPUT quand le journal des verdicts de
# main porte une ligne verte dont les sources descendent de celles-ci.

set -euo pipefail

source=$(git rev-parse HEAD)
git fetch --quiet origin "${GITHUB_REF_NAME:?}"
while IFS=$'\t' read -r _ autre etat _; do
    [ "$etat" = vert ] || continue
    # Une course plus ancienne que ce clone n'y a pas ses sources.
    autre=$(git rev-parse --quiet --verify "$autre^{commit}" 2>/dev/null) || continue
    if [ "$autre" != "$source" ] && git merge-base --is-ancestor "$source" "$autre"; then
        echo "::notice::${autre:0:7}, plus récente que ${source:0:7}, a passé la suite : le site la garde."
        echo "depasse=oui" >> "${GITHUB_OUTPUT:-/dev/null}"
        exit 0
    fi
done < <(git show "FETCH_HEAD:.github/verdicts.tsv" 2>/dev/null)
