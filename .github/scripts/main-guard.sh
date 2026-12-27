#!/bin/sh
# Échoue si un add-on de .github/dev-only.txt est présent dans l'arborescence.
set -eu

list=.github/dev-only.txt
if [ ! -f "$list" ]; then
    echo "::error::$list est absent : impossible de savoir quels add-ons restent sur dev."
    exit 1
fi

failed=0
for name in $(sed 's/#.*//' "$list"); do
    slug=$(printf '%s' "$name" | tr '[:upper:]' '[:lower:]')
    for path in "$name" ".github/workflows/$slug-build.yml"; do
        if [ -e "$path" ]; then
            echo "::error::$path est réservé à dev et ne doit pas arriver sur main."
            failed=1
        fi
    done
    if grep -q "($name/" README.md; then
        echo "::error file=README.md::README.md présente $name, réservé à dev."
        failed=1
    fi
done

if [ "$failed" = 0 ]; then
    echo "Aucun add-on réservé à dev."
fi
exit "$failed"
