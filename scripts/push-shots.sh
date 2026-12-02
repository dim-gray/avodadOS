#!/usr/bin/env bash
# Publishes CI screenshots to the orphan branch "ci-shots" so they can be looked at.
# usage: scripts/push-shots.sh DIR NAME   (needs the checkout's token; skips unchanged pictures)
set -euo pipefail
DIR=$1
NAME=$2
tmp=$(mktemp -d)
mkdir -p "$tmp/$NAME"
last=""
for f in "$DIR"/t*.png; do
    [ -e "$f" ] || continue
    sum=$(convert "$f" rgb:- | md5sum | cut -d' ' -f1)
    if [ "$sum" != "$last" ]; then convert "$f" -resize 1024x "$tmp/$NAME/$(basename "$f")"; fi
    last=$sum
done
[ -f "$DIR/shell.log" ] && cp "$DIR/shell.log" "$tmp/$NAME/shell.log"
cd "$tmp"
git init -q -b ci-shots
git config user.name "ci"
git config user.email "ci@users.noreply.github.com"
git add -A
git commit -q -m "screenshots $NAME run ${GITHUB_RUN_NUMBER:-0}"
git remote add origin "https://x-access-token:${GITHUB_TOKEN}@github.com/${GITHUB_REPOSITORY}.git"
git push -q -f origin "HEAD:refs/heads/ci-shots-$NAME"
ls "$tmp/$NAME" | wc -l
