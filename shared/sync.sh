#!/bin/sh
# Distributes each canonical shared guidance file in this directory to the skills that consume it.
# Edit only the canonical file here, then run this script. Installation copies skill directories only,
# so every consuming skill carries its own identical copy in skills/<skill>/shared/.
#
#   shared/sync.sh          copy every canonical file to its consumers
#   shared/sync.sh --check  copy nothing; exit 1 if any copy is missing or differs

set -eu

root=$(cd "$(dirname "$0")/.." && pwd)

# <canonical file> <consuming skills...>
consumers='project-policy.md plan-it implement-it ship-it
writing.md implement-it ship-it'

mode=${1:-sync}
case $mode in
  sync|--check) ;;
  *) echo "usage: $0 [--check]" >&2; exit 2 ;;
esac

status=0
while read -r file skills; do
  src="$root/shared/$file"
  [ -f "$src" ] || { echo "missing canonical source: shared/$file" >&2; exit 1; }
  for skill in $skills; do
    [ -d "$root/skills/$skill" ] || { echo "unknown consumer: skills/$skill" >&2; exit 1; }
    dst="$root/skills/$skill/shared/$file"
    if [ "$mode" = --check ]; then
      if [ ! -f "$dst" ]; then
        echo "missing: skills/$skill/shared/$file"; status=1
      elif ! cmp -s "$src" "$dst"; then
        echo "drift: skills/$skill/shared/$file"; status=1
      fi
    else
      mkdir -p "$(dirname "$dst")"
      cp "$src" "$dst"
      echo "synced: skills/$skill/shared/$file"
    fi
  done
done <<EOF_LIST
$consumers
EOF_LIST

# An unlisted file in a skill's shared/ folder would never be kept in sync.
for dst in "$root"/skills/*/shared/*; do
  [ -e "$dst" ] || continue
  rel=${dst#"$root"/}
  skill=$(echo "$rel" | cut -d/ -f2)
  file=$(basename "$dst")
  if ! printf '%s\n' "$consumers" | grep -Eq "^$file( .*)? $skill( |\$)"; then
    echo "unlisted: $rel"; status=1
  fi
done

[ "$status" -eq 0 ] || exit 1
[ "$mode" = --check ] && echo "shared guidance: all copies identical"
exit 0
