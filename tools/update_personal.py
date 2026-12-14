"""Generate only Personal, compiling its exact fork source instead of upstream binaries."""
import argparse
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import urllib.error
import urllib.request
import personal_maintenance
from versioning import publication_mode, published_number, next_package

ROOT = Path(__file__).resolve().parents[1]
REPO = 'smokkelaar/nocturne-personal'
# Microsoft ASP.NET 11.0.1 multi-platform index, for source builds on the approved 11.0.0 base.
SERVICED_ASPNET = 'mcr.microsoft.com/dotnet/aspnet@sha256:ec42ae2b180bd5ac1bb71d9aa746edacde13428a75ebc4d859917742a63edc30'
SDK = 'mcr.microsoft.com/dotnet/sdk@sha256:7913685c883a29dd8ba79da96172f5c6b29ed9be706ebe95935e3ef45f19c9c1'
RUST = 'rust@sha256:b36c246742b4d323472588f789601be34eb4af053255e2af53969078ee8dcec7'
COMMON = ('build/check_web.mjs', 'build/prepare_web.py', 'build/check_cookies.conf',
          'rootfs/opt/nocturne-ha/bootstrap.sql', 'rootfs/opt/nocturne-ha/run.py',
          'rootfs/opt/nocturne-ha/tls.py', 'rootfs/opt/nocturne-ha/diagnostic_cli.py',
          'rootfs/usr/local/bin/nocturne-ha', 'translations/nl.json', 'translations/en.json')


def github(path, raw=False, text=False):
    headers = {'User-Agent': 'nocturne-personal-updater',
               'Accept': 'application/vnd.github.raw+json' if raw else 'application/vnd.github+json'}
    token = os.environ.get('GH_TOKEN')
    if token:
        headers['Authorization'] = 'Bearer ' + token
    request = urllib.request.Request(f'https://api.github.com/repos/{REPO}/{path}', headers=headers)
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read().decode('utf-8') if text else json.load(response)


def validate(lock):
    if lock['channel'] != 'personal' or lock['repository'] != REPO:
        raise ValueError('Wrong Personal source identity')
    for value in (lock['commit'], lock['upstream']['commit']):
        if not re.fullmatch(r'[0-9a-f]{40}', value):
            raise ValueError('Invalid source commit')
    if not re.fullmatch(r'[0-9a-f]{64}', lock['archive_sha256']):
        raise ValueError('Invalid source archive checksum')
    if not re.fullmatch(r'\d+\.\d+\.\d+', lock['version']):
        raise ValueError('Invalid Personal extension version')
    for key in ('commit_at',):
        if datetime.fromisoformat(lock[key].replace('Z', '+00:00')).tzinfo is None:
            raise ValueError('Timestamp must include timezone')
    for kind in ('api', 'web'):
        if not re.fullmatch(r'sha256:[0-9a-f]{64}', lock['upstream'][kind]['digest']):
            raise ValueError('Invalid Daily image pin')


def source_url(lock):
    return f'https://codeload.github.com/{REPO}/tar.gz/{lock["commit"]}'


def require_merged_base(approved, base, commit):
    if not re.fullmatch(r'[0-9a-f]{40}', base):
        raise ValueError('Invalid Personal upstream base')
    if base == approved:
        return
    for ancestor, descendant in ((approved, base), (base, commit)):
        comparison = github(f'compare/{ancestor}...{descendant}')
        if comparison.get('status') not in ('ahead', 'identical') or comparison.get('merge_base_commit', {}).get('sha') != ancestor:
            raise ValueError('Personal upstream base must preserve approved source history')


def resolve():
    approved = json.loads((ROOT / 'upstream-latest.json').read_text())
    head = github('commits/personal')
    commit = head['sha']
    previous = json.loads((ROOT / 'upstream-personal.json').read_text())
    if commit != approved['commit'] and head['commit'].get('tree'):
        canonical = github(f"commits/{approved['commit']}")
        baseline = canonical
        if previous['commit'] == previous['upstream']['commit'] and previous['commit'] != approved['commit']:
            baseline = github(f"commits/{previous['commit']}")
        if head['commit']['tree']['sha'] in (canonical['commit']['tree']['sha'], baseline['commit']['tree']['sha']):
            head = canonical
            commit = head['sha']
    if commit == previous['commit'] == previous['upstream']['commit'] and commit != approved['commit']:
        head = github(f"commits/{approved['commit']}")
        commit = head['sha']
    if commit == approved['commit']:
        meta = {'base_commit': commit,
                'version': previous['version']}
    else:
        meta = github(f'contents/.personal/version.json?ref={commit}', raw=True)
    require_merged_base(approved['commit'], meta['base_commit'], commit)
    comparison = github(f'compare/{approved["commit"]}...{commit}')
    if comparison['status'] not in ('ahead', 'identical') or comparison['merge_base_commit']['sha'] != approved['commit']:
        raise ValueError('Personal does not descend from the approved Daily commit')
    lock = dict(channel='personal', repository=REPO, version=meta['version'],
                commit=commit, commit_at=head['commit']['committer']['date'], upstream=approved)
    digest = hashlib.sha256()
    total = 0
    with urllib.request.urlopen(source_url(lock), timeout=120) as response:
        while block := response.read(1024 * 1024):
            total += len(block)
            if total > 250_000_000:
                raise ValueError('Source archive exceeds safety limit')
            digest.update(block)
    lock['archive_sha256'] = digest.hexdigest()
    modules = source_submodules(commit)
    if modules:
        lock['submodules'] = modules
    validate(lock)
    return lock


def source_submodules(commit):
    """The source archive omits submodules, so pin each at the commit the Personal tree records."""
    try:
        text = github(f'contents/.gitmodules?ref={commit}', raw=True, text=True)
    except urllib.error.HTTPError as error:
        if error.code == 404:
            return []
        raise
    modules = []
    for path, url in re.findall(r'path\s*=\s*(\S+)\s*\n\s*url\s*=\s*(\S+)', text):
        match = re.fullmatch(r'https://github\.com/([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+?)(?:\.git)?', url)
        if not match:
            raise ValueError('Unsupported submodule source: ' + url)
        entry = github(f'contents/{path}?ref={commit}')
        if entry.get('type') != 'submodule':
            raise ValueError('Submodule path is not a submodule: ' + path)
        modules.append({'path': path, 'repository': match.group(1), 'commit': entry['sha']})
    return modules


def submodules(lock):
    # Source archives omit submodules; each is pinned by its full commit id, which git verifies.
    lines = ''
    for module in lock.get('submodules', []):
        if (not re.fullmatch(r'[0-9a-f]{40}', module['commit']) or
                not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+', module['repository']) or
                not re.fullmatch(r'[A-Za-z0-9_./-]+', module['path']) or '..' in module['path']):
            raise ValueError('Invalid submodule pin')
        lines += (f"ADD --keep-git-dir=false https://github.com/{module['repository']}.git#{module['commit']} "
                  f"/src/{module['path']}\n")
    return lines


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError('Personal wrapper compatibility signature changed')
    return text.replace(old, new)


def validate_transition(old, new):
    if tuple(map(int, new['version'].split('.'))) < tuple(map(int, old['version'].split('.'))):
        raise ValueError('Personal extension version cannot move backwards')
    if old['commit'] != new['commit']:
        if new['commit'] == new['upstream']['commit']:
            return
        comparison = github(f'compare/{old["commit"]}...{new["commit"]}')
        if comparison['status'] != 'ahead' or comparison['merge_base_commit']['sha'] != old['commit']:
            raise ValueError('Personal source must preserve the previously published source history')


def next_delivery(feature, previous=None):
    """Keep the published package floor; bump the base when migrating numeric suffixes."""
    if not re.fullmatch(r'\d+\.\d+\.\d+', feature):
        raise ValueError('Invalid Personal feature version')
    if previous is None:
        return feature + '-p1'
    if published_number(previous):
        # The GHCR package series is independent of the fork's feature version.
        return next_package(ROOT, previous)
    match = re.fullmatch(r'(\d+\.\d+\.\d+)-(p)?([1-9]\d*)', previous)
    if not match:
        raise ValueError('Invalid previous Personal delivery version')
    base = match[1]
    feature_parts = tuple(map(int, feature.split('.')))
    base_parts = tuple(map(int, base.split('.')))
    if not match[2]:
        # A p suffix on the same base sorts below a numeric suffix in HA.
        migrated = (base_parts[0], base_parts[1], base_parts[2] + 1)
        return '.'.join(map(str, max(feature_parts, migrated))) + '-p1'
    if feature_parts > base_parts:
        return feature + '-p1'
    return base + '-p' + str(int(match[3]) + 1)


def files(lock, delivery, maintenance=True):
    validate(lock)
    latest = ROOT / 'nocturne_latest'
    wrapper = json.loads((ROOT / 'wrapper.json').read_text())['version']
    package_match = re.fullmatch(r'(\d+\.\d+\.\d+)-p[1-9]\d*', delivery)
    if not published_number(delivery) and (not package_match or tuple(map(int, package_match[1].split('.'))) < tuple(map(int, lock['version'].split('.')))):
        raise ValueError('Invalid Personal delivery version')
    generated = {path: (latest / path).read_bytes() for path in COMMON}
    config = json.loads((latest / 'config.json').read_text())
    config.update(name='Nocturne Personal Release', slug='nocturne_personal', version=delivery,
                  panel_title='Nocturne Personal', ports={'8448/tcp': 8450})
    # Never inherit the Latest registry image/architecture declaration.
    current_config = json.loads((ROOT / 'nocturne_personal/config.json').read_text())
    config.pop('image', None)
    if 'image' in current_config:
        config['image'] = current_config['image']
        config['arch'] = current_config['arch']
    config['options']['public_url'] = 'https://homeassistant.local:8450'
    stamp = datetime.fromisoformat(lock['upstream']['commit_at'].replace('Z', '+00:00')).strftime('%Y-%m-%d %H:%M UTC')
    config['description'] = f"HA wrapper {wrapper} Â· Personal {lock['version']} Â· Daily {lock['upstream']['commit'][:7]} - {stamp}. Experimental; not for clinical use. Local build: HA may show 0% until it finishes."
    if publication_mode(ROOT):
        config['description'] = current_config['description']
    generated['config.json'] = json.dumps(config, indent=2) + '\n'
    docs = (latest / 'DOCS.md').read_text(encoding='utf-8').replace('Nocturne Latest Release', 'Nocturne Personal Release').replace('8449', '8450')
    docs = docs.replace('the frequently updated upstream-`main` channel', 'the Personal source-fork channel following the approved Daily base')
    docs = docs.replace('Leave the Latest host port', 'Leave the Personal host port')
    docs = docs.replace('isolated from Official even', 'isolated from Official and Latest even')
    features = f"Personal {lock['version']} includes Google Health imports for steps, heart rate, weight and sleep. Progress refreshes while the connector page is open; the percentage estimates data-type stages, not remaining time. The reviewed documentation adds searchable page-specific help, visual reading aids, one shared glucose reference and direct settings links. Dashboard help now includes every widget with fictional data, complete selectable situations, one explanation at a time and an interactive chart that does not change your settings. The book opens independently navigable documentation; help scrolls while the background stays in place. Appearance controls layout, transparency and blur. Google Health setup has a step-by-step guide; imports support steps, heart rate, weight and sleep. No dosing advice or insulin/IOB changes."
    if lock['commit'] == lock['upstream']['commit']:
        features = 'Personal uses unmodified upstream main, without Personal extensions.'
    source_note = f"Personal source `{lock['commit']}` follows upstream main `{lock['upstream']['commit']}`. API and web are compiled together on GitHub, then delivered as tested prebuilt AMD64 and ARM64 images. Home Assistant downloads the image; it does not compile Nocturne locally."
    generated['DOCS.md'] = docs + '\n' + source_note + ' ' + features + ' [Personal versions, source and update behavior](https://github.com/smokkelaar/nocturne-home-assistant/blob/main/docs/PERSONAL.md).\n'
    generated['README.md'] = '# Nocturne Personal Release\n\nIndependent Personal fork on the tested Daily base. Default host port 8450, separate data and cookies.\n\n' + features + '\n\n[Installation and updates](https://github.com/smokkelaar/nocturne-home-assistant/blob/main/docs/PERSONAL.md).\n'
    if lock['commit'] == lock['upstream']['commit']:
        generated['README.md'] = generated['README.md'].replace('Independent Personal fork', 'Clean Personal development channel')
    runtime = dict(app=wrapper, package=delivery, personal=lock['version'],
                   repository=lock['repository'],
                   source_commit=lock['commit'], source_at=lock['commit_at'],
                   nocturne='main@' + lock['upstream']['commit'][:7],
                   commit_at=lock['upstream']['commit_at'], base='Nocturne main',
                   base_commit=lock['upstream']['commit'], release=f"Personal {lock['version']}",
                   release_url=f"https://github.com/{lock['repository']}/tree/{lock['commit']}",
                   purpose='Persoonlijke uitbreidingen op de goedgekeurde Nocturne main-basis gebruiken.',
                   purpose_url=f"https://github.com/{lock['repository']}/commit/{lock['commit']}",
                   test_plan='Google Health-import voor stappen, hartslag, gewicht en slaap controleren, zonder wijzigingen aan doseringslogica.',
                   test_url='https://github.com/smokkelaar/nocturne-home-assistant/blob/main/docs/PERSONAL.md',
                   name=config['name'],
                   default_public_url=config['options']['public_url'], cookie_namespace='NocturnePersonal_')
    if lock['commit'] == lock['upstream']['commit']:
        runtime.update(release='Nocturne main',
                       purpose='Ongewijzigde Nocturne main als schone basis voor nieuwe ontwikkeling.',
                       test_plan='Basiswerking en upgrade van de bestaande Personal-instantie controleren.')
    generated['rootfs/opt/nocturne-ha/version.json'] = json.dumps(runtime, indent=2) + '\n'
    settings = (latest / 'rootfs/opt/nocturne-ha/settings.py').read_text(encoding='utf-8')
    settings = settings.replace("('NocturneOfficial_', 'NocturneLatest_')",
                                "('NocturnePersonal_',)")
    generated['rootfs/opt/nocturne-ha/settings.py'] = settings
    cookies = (latest / 'rootfs/opt/nocturne-ha/cookies.mjs').read_text(encoding='utf-8')
    generated['rootfs/opt/nocturne-ha/cookies.mjs'] = replace_once(cookies,
        "const PREFIXES = ['NocturneOfficial_', 'NocturneLatest_'];",
        "const PREFIXES = ['NocturneOfficial_', 'NocturneLatest_', 'NocturnePersonal_'];")
    original = (latest / 'Dockerfile').read_text(encoding='utf-8')
    node = next(line for line in original.splitlines() if line.startswith('FROM node:'))
    tail = original[original.index('USER root'):]
    tail = tail.replace('npm install -g pnpm@10.13.1', 'npm install -g pnpm@11.5.0')
    tail = tail.replace('Nocturne Latest Release', 'Nocturne Personal Release')
    tail = re.sub(r'ARG BUILD_VERSION=\S+', 'ARG BUILD_VERSION=' + delivery, tail)
    tail = replace_once(tail, 'COPY --from=web /app/ /opt/nocturne-web/',
                        'COPY --from=source /out/web/ /opt/nocturne-web/')
    tail = replace_once(tail, 'USER root\nARG BUILD_VERSION=', 'USER root\nCOPY --from=source /out/api/ /app/\nCOPY --from=source /out/api-build-date /opt/nocturne-ha/api-build-date\nCOPY --from=source /src/crates/target/release/libnocturne_alerts.so /app/libnocturne_alerts.so\n# The alerts resolver probes runtimes/<rid>/native before /app, and the base image holds an older library there.\nCOPY --from=source /src/crates/target/release/libnocturne_alerts.so /app/runtimes/linux-x64/native/libnocturne_alerts.so\nCOPY --from=source /src/crates/target/release/libnocturne_alerts.so /app/runtimes/linux-arm64/native/libnocturne_alerts.so\nARG BUILD_VERSION=')
    # Keep the approved base OS/source. Replace only the superseded runtime, and
    # never downgrade if a later approved base already contains a serviced one.
    servicing = r'''USER root
RUN --mount=type=bind,from=serviced-dotnet,source=/usr/share/dotnet,target=/mnt/serviced-dotnet \
    set -eu; \
    serviced() { awk '$1 == "Microsoft.NETCore.App" && $2 ~ /^11[.]0[.][1-9][0-9]*$/ { core=1 } $1 == "Microsoft.AspNetCore.App" && $2 ~ /^11[.]0[.][1-9][0-9]*$/ { aspnet=1 } END { exit !(core && aspnet) }'; }; \
    runtimes=$(dotnet --list-runtimes); \
    if ! printf '%s\n' "$runtimes" | serviced; then \
        printf '%s\n' "$runtimes" | grep -Eq '^Microsoft[.]NETCore[.]App 11[.]0[.]0 '; \
        rm -rf /usr/share/dotnet; \
        mkdir -p /usr/share/dotnet; \
        cp -a /mnt/serviced-dotnet/. /usr/share/dotnet/; \
    fi; \
    dotnet --list-runtimes | serviced
'''
    source_copy = 'COPY --from=source /out/api/ /app/'
    tail = replace_once(tail, 'USER root\n' + source_copy, servicing + source_copy)
    generated['Dockerfile'] = f'''# Both API and web are compiled from the same checksum-verified Personal source.
{node}
FROM {RUST} AS rust
FROM {SERVICED_ASPNET} AS serviced-dotnet
FROM {SDK} AS source
ARG DOTNET_RID=linux-x64
COPY --from=node /usr/local/ /usr/local/
COPY --from=rust /usr/local/cargo/ /usr/local/cargo/
COPY --from=rust /usr/local/rustup/ /usr/local/rustup/
ENV CARGO_HOME=/usr/local/cargo RUSTUP_HOME=/usr/local/rustup PATH=/usr/local/cargo/bin:$PATH
ENV CI=true DOTNET_CLI_TELEMETRY_OPTOUT=1 NODE_OPTIONS=--max-old-space-size=6144
RUN printf '\\n=== Nocturne build phase 1/7: install build tools ===\\n' \\
    && apt-get update && apt-get install -y --no-install-recommends build-essential pkg-config libssl-dev ca-certificates \\
    && npm install -g pnpm@11.5.0
ADD --checksum=sha256:{lock['archive_sha256']} {source_url(lock)} /tmp/source.tar.gz
RUN printf '\\n=== Nocturne build phase 2/7: verify and unpack source ===\\n' \\
    && mkdir /src && tar -xzf /tmp/source.tar.gz --strip-components=1 -C /src
{submodules(lock)}WORKDIR /src/src/Web
RUN printf '\\n=== Nocturne build phase 3/7: install web dependencies and build bridge ===\\n' \\
    && pnpm install --frozen-lockfile && pnpm --filter @nocturne/bridge run build
WORKDIR /src
RUN printf '\\n=== Nocturne build phase 4/7: compile API ===\\n' \\
    && dotnet build src/API/Nocturne.API/Nocturne.API.csproj -c Release -p:UseSharedCompilation=false
RUN printf '\\n=== Nocturne build phase 5/7: compile alert engine ===\\n' \\
    && cargo build --manifest-path crates/Cargo.toml --release --locked -p nocturne-alerts-ffi
RUN printf '\\n=== Nocturne build phase 6/7: publish API ===\\n' \\
    && dotnet publish src/API/Nocturne.API/Nocturne.API.csproj -c Release -r $DOTNET_RID --self-contained false \\
    -p:GenerateNSwagClient=false -p:UseSharedCompilation=false -o /out/api \\
    && date -u +%Y-%m-%dT%H:%M:%SZ > /out/api-build-date
WORKDIR /src/src/Web
ENV PUBLIC_API_URL=http://localhost:1612 PUBLIC_WEBSOCKET_RECONNECT_ATTEMPTS=5 PUBLIC_WEBSOCKET_RECONNECT_DELAY=1000
ENV PUBLIC_WEBSOCKET_MAX_RECONNECT_DELAY=30000 PUBLIC_WEBSOCKET_PING_TIMEOUT=15000 PUBLIC_WEBSOCKET_PING_INTERVAL=20000
# The web build only reads the translation catalogs; a string they do not hold yet renders empty.
RUN printf '\\n=== Nocturne build phase 7/7: build web application ===\\n' \\
    && pnpm run translations:sync \\
    && pnpm --filter @nocturne/bot run build && pnpm --filter @nocturne/app run build
RUN mkdir -p /out/web/packages/app /out/web/packages/bridge \\
    && cp package.json pnpm-lock.yaml pnpm-workspace.yaml /out/web/ \\
    && if [ -d patches ]; then cp -r patches /out/web/; fi \\
    && cp packages/app/package.json packages/app/server.js packages/app/server-origin-warning.js /out/web/packages/app/ \\
    && cp -r packages/app/build /out/web/packages/app/ \\
    && cp packages/bridge/package.json /out/web/packages/bridge/ \\
    && cp -r packages/bridge/dist /out/web/packages/bridge/
# Use the matching approved Daily runtime/OS; replace its application with our source build.
FROM ghcr.io/nightscout/nocturne/nocturne-api@{lock['upstream']['api']['digest']}
{tail}'''
    if maintenance:
        generated = personal_maintenance.apply(generated)
    return {key: value if isinstance(value, bytes) else value.encode() for key, value in generated.items()}


def check(lock=None):
    import bridge_check
    lock = lock or json.loads((ROOT / 'upstream-personal.json').read_text())
    directory = ROOT / 'nocturne_personal'
    delivery = json.loads((directory / 'config.json').read_text())['version']
    bridged = bridge_check.require(ROOT, 'personal')
    for path, expected in files(lock, delivery).items():
        if bridged and path == 'rootfs/opt/nocturne-ha/version.json':
            continue
        if (directory / path).read_bytes() != expected:
            raise ValueError('Generated Personal file differs: ' + path)
    print('Personal pins, source recipe, identity and wrapper compatibility verified.')


def update():
    lock_path = ROOT / 'upstream-personal.json'
    old = json.loads(lock_path.read_text()) if lock_path.exists() else None
    lock = resolve()
    if old == lock:
        check(lock)
        print('No new Personal source; no package change.')
        return
    if old:
        validate_transition(old, lock)
    directory = ROOT / 'nocturne_personal'
    previous = json.loads((directory / 'config.json').read_text())['version'] if old else None
    delivery = next_delivery(lock['version'], previous)
    if publication_mode(ROOT) and previous:
        delivery = previous
    for path, data in files(lock, delivery).items():
        target = directory / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    lock_path.write_text(json.dumps(lock, indent=2) + '\n')
    changelog = directory / 'CHANGELOG.md'
    prior = changelog.read_text(encoding='utf-8') if old else ''
    heading = '## Unreleased source candidate' if publication_mode(ROOT) else f'# {delivery}'
    changelog.write_bytes((f"{heading}\n\nPersonal {lock['version']}; source `{lock['commit']}`; Daily base `{lock['upstream']['commit']}`.\n\n" + prior).encode('utf-8'))
    check(lock)


def refresh():
    """Offline: regenerate Personal from the current lock after Latest's shared files moved."""
    import bridge_check
    lock = json.loads((ROOT / 'upstream-personal.json').read_text())
    directory = ROOT / 'nocturne_personal'
    delivery = json.loads((directory / 'config.json').read_text())['version']
    bridged = bridge_check.require(ROOT, 'personal')
    for path, data in files(lock, delivery).items():
        if bridged and path == 'rootfs/opt/nocturne-ha/version.json':
            continue
        target = directory / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    check(lock)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--update', action='store_true')
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--refresh', action='store_true', help='Offline: regenerate from the current lock')
    args = parser.parse_args()
    refresh() if args.refresh else update() if args.update else check()
