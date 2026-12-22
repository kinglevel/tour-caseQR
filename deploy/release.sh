#!/usr/bin/env bash
# Publish a trusted, tested build to a dedicated Debian host.
set -euo pipefail
: "${SITE_HOST:?Provide a private SSH alias for the administrator}"
remote() {
  ssh -S none -o StrictHostKeyChecking=yes -o BatchMode=yes -o ForwardAgent=no "$SITE_HOST" "$@"
}
test -s .site-dist/index.html
test -s .site-dist/codec.zip
test -z "$(find .site-dist ! -type f ! -type d -print -quit)"
release=$(date -u +%Y%m%dT%H%M%SZ)
base=/srv/caseqr
dest=$base/releases/$release
remote "sudo -n mkdir -m 755 '$dest'"
COPYFILE_DISABLE=1 tar -C .site-dist -cf - . |
  remote "sudo -n tar --no-same-owner --no-same-permissions -xf - -C '$dest'"
(cd .site-dist && find . -type f -exec shasum -a 256 {} +) |
  remote "cd '$dest' && sudo -n sha256sum --quiet -c -"
remote "sudo -n bash -se" <<REMOTE
cd '$base'
chown -R root:root '$dest'
find '$dest' -type d -exec chmod 755 {} +
find '$dest' -type f -exec chmod 644 {} +
readlink current || true
ln -s 'releases/$release' 'next-$release'
mv -Tf 'next-$release' current
REMOTE
echo "Published $release"
