#!/bin/sh
# For a wgpu-native outside /usr/local, which a fetched `ui` cannot link: copy this repo and a
# local copy of Blood's packages into one workspace, with `ui` as a member.
# usage: tools/local.sh <dir holding Blood's pkg/{abi,color,gpu,motion,ui}> <new dir>
set -eu
root=$(cd "$(dirname "$0")/.." && pwd)
mkdir "$2"
cp -r "$root/lucide" "$root/examples" "$2/"
cp -r "$1" "$2/pkg"
# ui and ui.tokens become workspace members, so their Deps lose `source` and the callback approval.
sed -i '/name: "ui\(\.tokens\)\{0,1\}"/s/, source: \.Blood//; s/, allow_callbacks: \["[a-z_]*"\]//' \
    "$2"/lucide/package.blood "$2"/examples/*/package.blood
members='"lucide", "examples/*"'
for p in abi color gpu motion image ui ui/app ui/authority ui/doc ui/handoff ui/render_plan ui/tokens; do
    [ -f "$2/pkg/$p/package.blood" ] && members="$members, \"pkg/$p\""
done
printf 'Workspace { members: [%s] }\n' "$members" > "$2/workspace.blood"
