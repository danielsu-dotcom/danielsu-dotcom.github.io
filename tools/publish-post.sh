#!/usr/bin/env bash
# Approve and publish ONE drafted post. Replaces ~/render-blog/publish.sh, which
# only works with the old pop-up layout.
# Usage: tools/publish-post.sh ~/render-blog/drafts/YYYY-MM-DD-slug
set -euo pipefail

DRAFT="$(cd "${1:?Usage: publish-post.sh <draft-folder>}" && pwd)"
cd "$(dirname "$0")/.."

[[ "$(git branch --show-current)" == "main" ]] || { echo "Switch to main first."; exit 1; }
if ! git diff --quiet HEAD -- news.html sitemap.xml blog; then
  echo "news.html, sitemap.xml or blog/ has uncommitted changes. Commit or undo them first."; exit 1
fi

export GIT_SSH_COMMAND="ssh -i $HOME/.ssh/github_render -o IdentitiesOnly=yes"
git pull --ff-only origin main
python3 tools/blog.py add "$DRAFT"
git add news.html sitemap.xml blog
git commit -m "Publish blog post: $(basename "$DRAFT")" -- news.html sitemap.xml blog
git push origin main

mkdir -p "$HOME/render-blog/published"
mv "$DRAFT" "$HOME/render-blog/published/"
echo "Published. Live in about a minute."
