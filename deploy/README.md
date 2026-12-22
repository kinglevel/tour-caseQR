# caseqr.org deployment

The production service serves a static build. Browsers run the shared CaseQR codec, optical reader and generator locally. Keep the development server and its Python endpoints on loopback. Never proxy the public domain to port 4173.

## Access and boundaries

Keep origin addresses, SSH accounts, host fingerprints, DNS account details and private keys outside this public repository. Use a private SSH configuration alias, verify the host key independently and keep strict host checking enabled. Never copy a private SSH key to the server or store it in a build artifact.

Before changing a host, check existing services, sites, listeners, firewall policy, operating system and update status. Preserve existing SSH access. Before restricting SSH, test a second key-only login and make sure out-of-band recovery is available.

The public web root contains only approved build artifacts. Exclude source checkouts, .git, local configuration, logs, TLS private keys and user files. Terminate TLS at the web server. The browser requests fixed assets and does not send case data, images or decoded fields to a backend. Ordinary requests still expose connection metadata to the host. Do not enable analytics or third-party scripts.

## Build and verify

Use Node.js 22+, Python 3.12, curl and Chrome on the build machine.

```sh
npm ci
npm run test:all
npm run test:site
```

The second suite builds `.site-dist/` and runs the same Chrome workflow against static files under the production content security policy. It tests navigation from 320 to 1440 CSS pixels and disconnects the browser while generating and reading labels. CI runs both workflows. Stop on any failure. Do not deploy a previous build after a failed test.

Pyodide runs the shared Python codec and optical reader in a worker. The build downloads NumPy and OpenCV wheels and verifies their SHA-256 digests against the npm-pinned Pyodide lock. ZXing WebAssembly extracts QR bytes for the shared orientation decoder. The six fixed orientation labels are verified at build time. All runtime assets are self-hosted. The initial download is substantial. The open tab supports disconnected scanning and generation once ready. This does not guarantee offline reloads.

## Release and rollback

1. Point the apex A record at the web host. Only publish AAAA with working IPv6. Allow inbound TCP 80 and 443 for redirects, certificate validation and HTTPS. Keep administrative access restricted. Test SSH key access in another connection before disabling password authentication.
2. Install Caddy from the operating system packages. Use its unprivileged service account. Keep the certificate storage persistent. On a dedicated host, back up the existing configuration and validate [Caddyfile](Caddyfile) with `caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile` before starting or reloading. Merge with existing sites on shared hosts.
3. Transfer only the contents of the tested directory over verified SSH into a new release directory. Use a unique release name and keep the previous target. For example, with a private SSH alias and a deployment account that owns the release directory, run the following from the repository root on a Unix build machine.

```sh
set -eu
release=$(date -u +%Y%m%dT%H%M%SZ)
ssh "$SITE_HOST" "mkdir /srv/caseqr/releases/$release"
COPYFILE_DISABLE=1 tar -C .site-dist -cf - . | ssh "$SITE_HOST" "tar -xf - -C /srv/caseqr/releases/$release"
ssh "$SITE_HOST" "cd /srv/caseqr && ln -s releases/$release next && mv -Tf next current"
```

4. Ensure Caddy has read and directory traversal permissions only on releases. Start Caddy on first install. Reload only for configuration changes. Verify the HTTP redirect, trusted HTTPS certificate, response headers, scanner example, SVG export and camera permission on a phone. Check that POST fails and that /.git/config, /api and /decode are unavailable.
5. Roll back by repeating the symlink switch with the saved release name. Restore and validate the backed-up Caddyfile if necessary. Keep security updates current and monitor TLS renewal. Avoid collecting request bodies or case identifiers.
