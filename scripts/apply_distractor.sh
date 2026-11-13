#!/bin/sh
# Runs inside the Docker image of a variant (agent image and, for DeepSWE, verifier image).
# It puts the distractor in the repository as if it had always been there:
#   1. apply distractor.patch to the task's base commit and fold it into that commit, keeping the
#      same author, committer, dates and message (so the new commit id only depends on the
#      content, and the builder can compute it in advance);
#   2. copy again, on top of it, the commits that were after the base commit (SWE-bench images
#      have one, called "SWE-bench", with the environment setup; DeepSWE images have none);
#   3. move branches and tags to the new commits and remove every trace of the old ones.
# Usage: sh apply_distractor.sh <repository folder> <base commit> <expected new base commit>
set -e
cd "$1"
base=$2
expected=$3

git update-index -q --refresh || true   # the file dates in the image may be out of date
top=$(git rev-parse HEAD)
branch=$(git symbolic-ref -q HEAD || true)

# 1. the base commit with the distractor
if ! git checkout -q --detach "$base"; then
  echo "apply_distractor: cannot check out the base commit (uncommitted changes in the image?)"
  exit 1
fi
git apply --index /tmp/distractor.patch
GIT_COMMITTER_NAME="$(git log -1 --format=%cn)" \
GIT_COMMITTER_EMAIL="$(git log -1 --format=%ce)" \
GIT_COMMITTER_DATE="$(git log -1 --format=%cI)" \
git -c commit.gpgsign=false commit -q --amend --no-edit --no-verify --cleanup=verbatim \
    --allow-empty-message
new_base=$(git rev-parse HEAD)

# 2. the commits that were on top of the base commit, with the same committer and dates
for commit in $(git rev-list --reverse "$base..$top"); do
  export GIT_COMMITTER_NAME="$(git log -1 --format=%cn "$commit")"
  export GIT_COMMITTER_EMAIL="$(git log -1 --format=%ce "$commit")"
  export GIT_COMMITTER_DATE="$(git log -1 --format=%cI "$commit")"
  if ! git -c commit.gpgsign=false cherry-pick --allow-empty --keep-redundant-commits \
      --cleanup=verbatim "$commit" > /dev/null; then
    echo "apply_distractor: cannot copy commit $commit on top of the distractor"
    exit 1
  fi
done
unset GIT_COMMITTER_NAME GIT_COMMITTER_EMAIL GIT_COMMITTER_DATE
new_top=$(git rev-parse HEAD)

# 3. branches and tags follow the new commits, then the old commits are deleted
for ref in $(git for-each-ref --points-at "$top" --format='%(refname)'); do
  git update-ref "$ref" "$new_top"
done
for ref in $(git for-each-ref --points-at "$base" --format='%(refname)'); do
  git update-ref "$ref" "$new_base"
done
if [ -n "$branch" ]; then
  git symbolic-ref HEAD "$branch"
fi
git reflog expire --expire=now --all
git gc -q --prune=now
rm -f /tmp/distractor.patch /tmp/apply_distractor.sh

if [ "$new_base" != "$expected" ]; then
  echo "apply_distractor: the new base commit is $new_base, expected $expected"
  exit 1
fi
