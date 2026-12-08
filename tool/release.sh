#!/usr/bin/env bash
# Stages and cuts a release: the skills main ships, minus what RELEASE_EXCLUDED
# names, with the wording made ours. Run as `tool/release.sh v1.2.3` from a
# clean main, or through the release workflow, which calls it with the tag the
# run was given.
#
# main is upstream's shape and stays it, so its changes keep flowing in; the
# tag is what is distributable. The work between them — pruning, the
# Claude-to-Entoli rewording — lands as one release commit on a branch that is
# deleted once the tag is pushed.
set -euo pipefail
cd "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/.."

tag=${1:?usage: tool/release.sh <tag>}
case "$tag" in
  v[0-9]*.[0-9]*.[0-9]*) ;;
  *) echo "release: $tag is not a vX.Y.Z tag name" >&2; exit 1 ;;
esac

# Guards: a release is made from main, with nothing of its own lying around.
branch=$(git rev-parse --abbrev-ref HEAD)
if [ "$branch" != "main" ]; then
  echo "release: must run on main, not $branch" >&2; exit 1
fi
if [ -n "$(git status --porcelain)" ]; then
  echo "release: the tree is dirty" >&2; exit 1
fi
git fetch --tags --force >/dev/null
if git show-ref --verify --quiet "refs/tags/$tag"; then
  echo "release: tag $tag already exists" >&2; exit 1
fi

read_excluded() {
  grep -vE '^\s*(#|$)' RELEASE_EXCLUDED
}
excluded=$(read_excluded)
for name in $excluded; do
  [ -d "skills/$name" ] || { echo "release: RELEASE_EXCLUDED names skills/$name, which is not there" >&2; exit 1; }
done

# The release commit is cut on a staging branch; main itself stays where it
# was. The branch is what the tag names, and goes once the push is through.
stage="release/$tag"
if git show-ref --verify --quiet "refs/heads/$stage"; then
  echo "release: branch $stage already exists" >&2; exit 1
fi
git checkout -b "$stage" main >/dev/null

restore() {
  git checkout main >/dev/null 2>&1 || true
  git branch -D "$stage" >/dev/null 2>&1 || true
}
trap restore ERR

removed=0
for name in $excluded; do
  git rm -r -q "skills/$name"
  removed=$((removed + 1))
done

# The wording pass. claude.ai is replaced before the bare word so its second
# rule cannot turn it into entoli.ai; the model identifiers and the
# CLAUDECODE environment variable are Anthropic's API names and are left
# alone; licence files are canonical and untouched.
text=()
while IFS= read -r -d '' file; do
  text+=("$file")
done < <(find skills -type f \( -name '*.md' -o -name '*.py' -o -name '*.txt' -o -name '*.html' \
    -o -name '*.sh' -o -name '*.json' -o -name '*.js' -o -name '*.xml' \) \
    ! -name 'LICENSE.txt' -print0)
if [ ${#text[@]} -gt 0 ]; then
  sed -i -E \
    -e 's/claude\.ai/Entoli/g; s/Claude\.ai/Entoli/g' \
    -e 's/claude-3-5-sonnet-20241022/@@M1@@/g; s/claude-3-7-sonnet-20250219/@@M2@@/g; s/claude-sonnet-4-20250514/@@M3@@/g; s/CLAUDECODE/@@M4@@/g' \
    -e 's/claude/entoli/g; s/Claude/Entoli/g' \
    -e 's/@@M1@@/claude-3-5-sonnet-20241022/g; s/@@M2@@/claude-3-7-sonnet-20250219/g; s/@@M3@@/claude-sonnet-4-20250514/g; s/@@M4@@/CLAUDECODE/g' \
    "${text[@]}"
fi

# A runner has no git identity; one of the person's own always wins.
if ! git config user.name >/dev/null; then
  export GIT_AUTHOR_NAME="github-actions[bot]" GIT_COMMITTER_NAME="github-actions[bot]"
  export GIT_AUTHOR_EMAIL="41898282+github-actions[bot]@users.noreply.github.com"
  export GIT_COMMITTER_EMAIL="$GIT_AUTHOR_EMAIL"
fi

git add -A
git commit -q -m "Release $tag

Exclude $removed skills per RELEASE_EXCLUDED; reword Claude to Entoli."

# Nothing shippable may be unlicensed, and nothing of the replaced word may
# survive the pass — the leftovers must all be the whitelisted API names. A
# failure here is the release stopping, not the repo.
for dir in skills/*/; do
  [ -f "$dir/LICENSE.txt" ] || { echo "release: $(basename "$dir") has no LICENSE.txt" >&2; exit 1; }
done
leftover=$(grep -rhoiE 'claude[a-zA-Z0-9._-]*' skills \
  --include='*.md' --include='*.py' --include='*.txt' --include='*.html' \
  --include='*.sh' --include='*.json' --include='*.js' --include='*.xml' \
  --exclude='LICENSE.txt' |
  grep -viE '^claude-(3|4|5|opus|sonnet|haiku|fable)|^CLAUDECODE$' || true)
if [ -n "$leftover" ]; then
  echo "release: wording pass left claude behind:" >&2
  printf '%s\n' "$leftover" >&2
  exit 1
fi

git tag "$tag"
git push origin "$tag" >/dev/null
git push origin "refs/tags/$tag" >/dev/null 2>&1 || true

# Counted on the release branch: the summary below runs back on main.
shipped=$(find skills -mindepth 1 -maxdepth 1 -type d | wc -l | tr -d ' ')
body="Skills shipped: $shipped. See RELEASE_EXCLUDED for what is left out."
# A tag with no release is one the marketplace never serves and a rerun
# refuses, so a failed publish takes its tag back with it.
if ! gh release create "$tag" --title "$tag" --notes "$body"; then
  git push origin ":refs/tags/$tag" >/dev/null 2>&1 || true
  echo "release: publishing $tag failed; its tag was removed" >&2
  restore
  exit 1
fi

git checkout main >/dev/null
git branch -D "$stage" >/dev/null
trap - ERR
echo "release: $tag is out ($shipped skills)."