"""Pure configuration generation; no network, no HA changes, no secrets in logs."""
import html
import ipaddress
import json
import os
import re
import secrets
from pathlib import Path
from urllib.parse import urlsplit

SECRET_FIELDS = ('instance', 'postgres', 'migrator', 'app', 'web', 'gateway')


def validate_options(options):
    versions = json.loads(Path(__file__).with_name('version.json').read_text())
    cookie_namespace = versions['cookie_namespace']
    if cookie_namespace not in ('NocturneTestA_',):
        raise ValueError('Ongeldige cookieruimte in pakketmetadata')
    public_url = options.get('public_url', versions['default_public_url']).rstrip('/')
    if any(c.isspace() for c in public_url):
        raise ValueError('public_url mag geen spaties of regelovergangen bevatten')
    try:
        parsed = urlsplit(public_url)
        port = parsed.port if parsed.port is not None else 443
    except ValueError as err:
        raise ValueError('public_url heeft een ongeldige poort') from err
    hostname = parsed.hostname or ''
    if (parsed.scheme != 'https' or parsed.username or parsed.password or
            parsed.query or parsed.fragment or parsed.path or not 1 <= port <= 65535):
        raise ValueError('public_url moet een HTTPS-adres zonder pad of inloggegevens zijn')
    try:
        ipaddress.ip_address(hostname)
    except ValueError:
        pass
    else:
        raise ValueError('Gebruik een hostnaam, geen IP-adres: Nocturne gebruikt domeinen/passkeys')
    if ('.' not in hostname or len(hostname) > 253 or
            any(not re.fullmatch(r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?', label)
                for label in hostname.split('.'))):
        raise ValueError('public_url bevat geen geldige domeinnaam')
    cert, key = options.get('certificate', ''), options.get('private_key', '')
    if bool(cert) != bool(key):
        raise ValueError('Vul certificate en private_key beide in, of laat beide leeg')
    for value in (cert, key):
        if value and (not re.fullmatch(r'[a-zA-Z0-9_.-]+', value) or '..' in value):
            raise ValueError('Certificaten moeten bestandsnamen direct in /ssl zijn')
    gateway_auth = options.get('gateway_auth', True)
    if type(gateway_auth) is not bool:
        raise ValueError('gateway_auth moet true of false zijn')
    # Read old Test A options only when the canonical option is absent.
    # Supervisor may supply the new default: migrate old opt-outs in app Configuration.
    skip_gateway_check = options.get('skip_gateway_check', False)
    if 'skip_gateway_check' not in options and 'verify_native_auth' in options:
        legacy = options['verify_native_auth']
        if type(legacy) is not bool:
            raise ValueError('verify_native_auth moet true of false zijn')
        skip_gateway_check = not legacy
    if type(skip_gateway_check) is not bool:
        raise ValueError('skip_gateway_check moet true of false zijn')
    if not gateway_auth and not cert:
        raise ValueError('GATEWAY_TLS: zonder extra gatewaycode zijn eigen certificate/private_key-bestanden vereist')
    return dict(public_url=public_url, hostname=hostname, authority=parsed.netloc.lower(),
                certificate=cert, private_key=key, gateway_auth=gateway_auth,
                skip_gateway_check=skip_gateway_check,
                cookie_namespace=cookie_namespace)


def load_secrets(data_dir):
    path = Path(data_dir) / 'secrets.json'
    if path.exists():
        values = json.loads(path.read_text())
        if set(values) != set(SECRET_FIELDS) or any(
                not re.fullmatch(r'[a-f0-9]{64}', value) for value in values.values()):
            raise ValueError('secrets.json beschadigd; herstel de back-up, genereer geen nieuwe sleutels')
        path.chmod(0o600)
        return values
    if (Path(data_dir) / 'postgres' / 'PG_VERSION').exists():
        raise ValueError('Bestaande database zonder secrets.json; herstel beide uit dezelfde back-up')
    values = {key: secrets.token_hex(32) for key in SECRET_FIELDS}
    # Exclusive creation with private permissions; never overwrite existing keys.
    import os
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, 'w') as handle:
        json.dump(values, handle)
        handle.flush()
        os.fsync(handle.fileno())
    return values


def api_build_metadata(versions, stamp_path=None, environment=None):
    """Use the pinned API source and its actual build time, never source commit time."""
    environment = os.environ if environment is None else environment
    stamp_path = Path(__file__).with_name('api-build-date') if stamp_path is None else Path(stamp_path)
    build_date = (stamp_path.read_text().strip() if stamp_path.exists()
                  else environment.get('BUILD_DATE', '').strip())
    metadata = {'GIT_COMMIT': versions['source_commit']}
    if build_date:
        metadata['BUILD_DATE'] = build_date
    return metadata


def service_environments(options, passwords, timezone='Europe/Amsterdam'):
    # BASE_DOMAIN is a public authority for generated URLs; host checks use hostname.
    common = {'PATH': '/usr/local/bin:/usr/bin:/bin', 'TZ': timezone,
              'BASE_DOMAIN': options['authority'], 'INSTANCE_KEY': passwords['instance'],
              'OTEL_EXPORTER_OTLP_ENDPOINT': '', 'OTEL_SDK_DISABLED': 'true'}
    api = dict(common, HOME='/home/app', DOTNET_ENVIRONMENT='Production',
               ASPNETCORE_ENVIRONMENT='Production', ASPNETCORE_URLS='http://127.0.0.1:8080',
               ASPNETCORE_FORWARDEDHEADERS_ENABLED='true', DemoService__Enabled='false',
               WEB_URL='http://127.0.0.1:8000', Logging__LogLevel__Default='Warning',
               OTEL_SDK_DISABLED='false')
    for name, role in [('nocturne-postgres', 'app'), ('nocturne-postgres-migrator', 'migrator')]:
        api[f'ConnectionStrings__{name}'] = (
            f'Host=127.0.0.1;Port=5432;Database=nocturne;Username=nocturne_{role};Password={passwords[role]}')
    web = dict(common, HOME='/home/nocturne-web', NODE_ENV='production', PORT='8000', HOST='127.0.0.1',
               NOCTURNE_API_HTTP='http://127.0.0.1:8080',
               NOCTURNE_API_URL='http://127.0.0.1:8080', PUBLIC_API_URL='http://127.0.0.1:8080',
               PROTOCOL_HEADER='x-forwarded-proto', HOST_HEADER='x-forwarded-host',
               NOCTURNE_POSTGRES_URI=f"postgresql://nocturne_web:{passwords['web']}@127.0.0.1:5432/nocturne")
    versions = json.loads(Path(__file__).with_name('version.json').read_text())
    api.update(api_build_metadata(versions))
    return api, web


def nginx_config(options, cert_path, key_path):
    # Neither mode sends a service credential or bypasses Nocturne authorization.
    gate = ('auth_basic "Nocturne lokale test - code staat in Home Assistant";\n'
            '    auth_basic_user_file /run/nocturne/gateway.htpasswd;')
    oauth_rule = ''
    if not options.get('gateway_auth', True):
        gate = ('auth_basic off;\n'
                '    if ($ha_allowed_host = 0) { return 421; }')
        # Forward only caller-supplied Bearer credentials in guarded native mode.
        # Nocturne still validates their signature, expiry, tenant and scopes.
        oauth_rule = '"~*^Bearer [A-Za-z0-9._~+/-]+=*$" $http_authorization;'
    namespace = options['cookie_namespace']
    if namespace not in ('NocturneTestA_',):
        raise ValueError('Ongeldige cookieruimte')
    return f'''load_module /usr/lib/nginx/modules/ngx_http_js_module.so;
user www-data;
worker_processes 1;
pid /run/nocturne/nginx.pid;
error_log /dev/stderr warn;
events {{ worker_connections 256; }}
http {{
  js_import ha_cookies from /opt/nocturne-ha/cookies.mjs;
  js_set $ha_upstream_cookie ha_cookies.requestCookies;
    map $host $ha_allowed_host {{
        default 0;
        "{options['hostname']}" 1;
        ~^[a-z0-9]+\\.share\\.{re.escape(options['hostname'])}$ 1;
        ~^[a-z0-9][a-z0-9-]*\\.{re.escape(options['hostname'])}$ 1;
    }}
  access_log off;
  client_max_body_size 20m;
  map $http_upgrade $connection_upgrade {{ default upgrade; '' close; }}
  map $http_authorization $ha_oauth_authorization {{
    default "";
    {oauth_rule}
  }}
  map $ha_oauth_authorization $ha_api_backend {{
    "" http://127.0.0.1:8000;
    default http://127.0.0.1:8080;
  }}
  server {{
    set $ha_cookie_namespace "{namespace}";
    listen 8448 ssl;
    server_name {options['hostname']} *.{options['hostname']};
    ssl_certificate {cert_path};
    ssl_certificate_key {key_path};
    ssl_protocols TLSv1.2 TLSv1.3;
    {gate}
    proxy_http_version 1.1;
    proxy_set_header Host $http_host;
    proxy_set_header X-Forwarded-Host $http_host;
    proxy_set_header X-Forwarded-Proto https;
    proxy_set_header X-Forwarded-For $remote_addr;
    # Strip untrusted headers used by Nocturne service-to-service authentication.
    proxy_set_header X-Instance-Key "";
    proxy_set_header X-Instance-Service "";
    proxy_set_header Authorization $ha_oauth_authorization;
    proxy_set_header Cookie $ha_upstream_cookie;
    proxy_set_header Upgrade $http_upgrade;
    proxy_set_header Connection $connection_upgrade;
    proxy_read_timeout 300s;
    proxy_buffering off;
    proxy_buffer_size 32k;
    proxy_buffers 8 32k;
    # Block dev/operator internals irrespective of the backend's own checks.
    location ^~ /api/v4/dev-only {{ return 404; }}
    location ~ ^/(scalar|openapi)(/|$) {{ return 404; }}
    location ~ ^/(api/auth/(oidc|platform-access)(/|$)|api/oauth(/|$)|\\.well-known/|hubs/) {{
      js_header_filter ha_cookies.responseCookies;
      proxy_pass http://127.0.0.1:8080;
    }}
    # Browser requests need the web session bridge; OAuth clients call the API.
    # A variable upstream without a URI preserves the original path and query.
    location ~ ^/api/v4(/|$) {{
      js_header_filter ha_cookies.responseCookies;
      proxy_pass $ha_api_backend;
    }}
    location / {{
      js_header_filter ha_cookies.responseCookies;
      proxy_pass http://127.0.0.1:8000;
    }}
  }}
}}
'''


def status_page(options, statuses, gateway_password, test_certificate, checks=None, resources=None):
    esc = html.escape
    versions = json.loads(Path(__file__).with_name('version.json').read_text())
    app_name = versions.get('name', 'Nocturne')
    repository = versions.get('repository', 'nightscout/nocturne')
    repository_url = f'https://github.com/{repository}'
    source_commit = versions.get('source_commit', '')
    source_url = f'{repository_url}/commit/{source_commit}' if source_commit else repository_url
    base_commit = versions.get('base_commit', source_commit)
    base_url = versions.get('base_url') or (
        f'https://github.com/nightscout/nocturne/commit/{base_commit}' if base_commit else repository_url)
    release_url = versions.get('release_url', base_url)
    purpose_url = versions.get('purpose_url', source_url)
    test_url = versions.get('test_url', purpose_url)
    version_rows = f'''<dl class="versions">
<dt>Softwarebasis</dt><dd><a href="{esc(base_url, quote=True)}" target="_blank" rel="noopener noreferrer">{esc(versions.get('base', versions['nocturne']))}</a></dd>
<dt>Release</dt><dd><a href="{esc(release_url, quote=True)}" target="_blank" rel="noopener noreferrer">{esc(versions.get('release', versions['nocturne']))}</a></dd>
<dt>Exacte broncommit</dt><dd><a href="{esc(source_url, quote=True)}" target="_blank" rel="noopener noreferrer"><code>{esc(source_commit or 'niet vastgelegd')}</code></a></dd>
<dt>HA-wrapper</dt><dd><a aria-label="HA-wrapper {esc(versions['app'], quote=True)}" href="https://github.com/smokkelaar/nocturne-home-assistant" target="_blank" rel="noopener noreferrer">{esc(versions['app'])}</a> <span class="muted">(HA-pakket {esc(versions['package'])})</span></dd>
</dl>'''
    rows = ''.join(f'<li><strong>{esc(name)}</strong>: {esc(state)}</li>' for name, state in statuses.items())
    check_rows = ''.join(f'<li><strong>{esc(name)}</strong>: {esc(state)}</li>'
                         for name, state in (checks or {'Controles': 'nog niet uitgevoerd'}).items())
    resource_rows = ''.join(f'<dt>{esc(name)}</dt><dd>{esc(value)}</dd>'
                            for name, value in (resources or {'Metingen': 'worden verzameld'}).items())
    gateway_section = f'''<details><summary>Toegangscode voor deze lokale test tonen</summary>
<p>Gebruiker: <code>nocturne</code><br>Wachtwoord: <code>{esc(gateway_password)}</code></p>
<p>Dit is de extra beveiliging van de app, niet je Nocturne-account. Deel deze code niet.</p></details>'''
    skipped = not options.get('gateway_auth', True) and options.get('skip_gateway_check', False)
    if not options.get('gateway_auth', True):
        gateway_section = ('<p><strong>Geen extra gatewaycode nodig.</strong> '
                           'Log rechtstreeks in met je Nocturne-account/passkey. '
                           'Nocturne-aanmelding blijft verplicht.</p>')
        if skipped:
            gateway_section = ('<p role="alert"><strong>GATEWAY_SKIPPED: Gatewaycontrole bewust overgeslagen; '
                               'private-instantiecontrole uitgeschakeld.</strong> '
                               'Nocturne bepaalt de toegang via zijn eigen toegangs- en deelinstellingen. '
                               'Dit geeft zelf geen anonieme lees- of schrijfrechten. '
                               'TLS en domeincontrole blijven actief.</p>')
    open_url = options['public_url'] + ('' if options.get('gateway_auth', True) or skipped else '/auth/login')
    return f'''<!doctype html><html lang="nl"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(app_name)}</title>
<style>body{{font:16px system-ui;max-width:760px;margin:32px auto;padding:20px;background:#101724;color:#e5edf7}}
a{{color:#80d5fc}}li{{margin:10px 0}}section{{background:#1d293c;padding:20px;border-radius:12px;margin:20px 0}}
code{{overflow-wrap:anywhere}}button{{padding:10px;cursor:pointer}}dt{{font-weight:700;margin-top:10px}}
dd{{margin:2px 0 0}}.muted{{color:#aebdce}}</style>
<h1>{esc(app_name)}</h1>
<section><h2>Versie en herkomst</h2>{version_rows}
<h3>Doel van deze versie</h3><p><a href="{esc(purpose_url, quote=True)}" target="_blank" rel="noopener noreferrer">{esc(versions.get('purpose', 'Nocturne lokaal beschikbaar maken via Home Assistant.'))}</a></p>
<h3>Te controleren</h3><p><a href="{esc(test_url, quote=True)}" target="_blank" rel="noopener noreferrer">{esc(versions.get('test_plan', 'Start, bereikbaarheid en basiswerking van deze vastgezette versie controleren.'))}</a></p></section>
<section><h2>Werkelijke dienststatus</h2><ul>{rows}</ul>
<button onclick="location.reload()">Status vernieuwen</button></section>
<section><h2>Systeemresources</h2><dl>{resource_rows}</dl>
<p class="muted">CPU is het verbruik van de hele app-container. Appopslag is de persistente data;
de Docker-imagegrootte is alleen buiten de app via Home Assistant Supervisor zichtbaar.</p></section>
<section><h2>Nocturne openen</h2>
<p><a href="{esc(open_url, quote=True)}" target="_blank" rel="noopener noreferrer">Open Nocturne</a></p>
<p>Deze HA-pagina toont alleen de technische status; het is niet het Nocturne-dashboard.</p>
{gateway_section}
<p>Sessiecookies zijn per kanaal gescheiden.</p></section>
<section><h2>Installatiecontrole</h2>
<h3>Door de app gecontroleerd</h3><ul>{check_rows}</ul>
</section>
<p>Test eerst alleen starten en het installatiescherm. Geen CGM/pomp koppelen, geen behandelgegevens invoeren.
Geen internetpoorten openzetten. Deze experimentele app is geen HACS-integratie en geen medisch hulpmiddel.</p>
<p><a href="https://github.com/smokkelaar/nocturne-home-assistant" target="_blank" rel="noopener noreferrer">Broncode, documentatie en bijdragen</a></p>
</html>'''
