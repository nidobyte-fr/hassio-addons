#!/bin/sh
# Dit s'il faut publier : publish=true seulement sur dev ou main, et si ce numéro
# n'existe pas encore sur GHCR. Une version publiée n'est jamais réécrite.
# Usage : published.sh <image> <version> <branche>
set -eu

image=$1 version=$2 branch=$3
registry=https://ghcr.io
token=$(curl -fsS --retry 3 "$registry/token?scope=repository:$image:pull" | jq -r .token)
code=$(curl -sS --retry 3 -o /dev/null -w '%{http_code}' \
    -H "Authorization: Bearer $token" \
    -H "Accept: application/vnd.oci.image.index.v1+json, application/vnd.docker.distribution.manifest.list.v2+json" \
    "$registry/v2/$image/manifests/$version")
echo "$image:$version : réponse $code (200 : déjà publiée, 404 : nouvelle)" >&2
case $code in
200) echo "publish=false" ;;
404) case $branch in dev | main) echo "publish=true" ;; *) echo "publish=false" ;; esac ;;
*) echo "::error::$image:$version : réponse $code de GHCR, impossible de savoir si la version existe." >&2; exit 1 ;;
esac
