set -eu
test "$(git branch --show-current)" = chatgpt-asset-replacement-v1
node validate.cjs "$@"
git add catalogue.json validate.cjs studio.py checkpoint.sh build.py "$@"
git commit -m "Add reviewed candidate files for $*"
git -c http.postBuffer=64000000 -c http.version=HTTP/1.1 push origin HEAD:refs/heads/chatgpt-asset-replacement-v1
test "$(git rev-parse HEAD)" = "$(git ls-remote origin refs/heads/chatgpt-asset-replacement-v1 | cut -f1)"
git log -1 --oneline
