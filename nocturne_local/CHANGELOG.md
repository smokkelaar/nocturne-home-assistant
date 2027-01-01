## 1.0.138701

- New 1.x distribution: prebuilt GitHub/GHCR images for AMD64 and ARM64. HAOS downloads the tested image; no local compilation.
- Existing app identity, options, private data and Nocturne source remain intact.

## 1.0.136801

- New 1.x distribution: prebuilt GitHub/GHCR images for AMD64 and ARM64. HAOS downloads the tested image; no local compilation.
- Existing app identity, options, private data and Nocturne source remain intact.

- Official source prepared: Nocturne 0.5.0. 
## 1.0.130901

- New 1.x distribution: prebuilt GitHub/GHCR images for AMD64 and ARM64. HAOS downloads the tested image; no local compilation.
- Existing app identity, options, private data and Nocturne source remain intact.

- Official source prepared: Nocturne 0.4.1. 
## 1.0.126501

- New 1.x distribution: prebuilt GitHub/GHCR images for AMD64 and ARM64. HAOS downloads the tested image; no local compilation.
- Existing app identity, options, private data and Nocturne source remain intact.

- Official source prepared: Nocturne 0.4.0. 
## 1.0.124301

- New 1.x distribution: prebuilt GitHub/GHCR images for AMD64 and ARM64. HAOS downloads the tested image; no local compilation.
- Existing app identity, options, private data and Nocturne source remain intact.

- Official source prepared: Nocturne 0.3.5. 
## 1.0.123601

- New 1.x distribution: prebuilt GitHub/GHCR images for AMD64 and ARM64. HAOS downloads the tested image; no local compilation.
- Existing app identity, options, private data and Nocturne source remain intact.

- Official source prepared: Nocturne 0.3.4. 
## 1.0.121301

- New 1.x distribution: prebuilt GitHub/GHCR images for AMD64 and ARM64. HAOS downloads the tested image; no local compilation.
- Existing app identity, options, private data and Nocturne source remain intact.

- Official source prepared: Nocturne 0.3.3. 
## 1.0.115601

- New 1.x distribution: prebuilt GitHub/GHCR images for AMD64 and ARM64. HAOS downloads the tested image; no local compilation.
- Existing app identity, options, private data and Nocturne source remain intact.

## 1.0.112301

- New 1.x distribution: prebuilt GitHub/GHCR images for AMD64 and ARM64. HAOS downloads the tested image; no local compilation.
- Existing app identity, options, private data and Nocturne source remain intact.

- Official source prepared: Nocturne 0.3.2. 
## 1.0.110801

- New 1.x distribution: prebuilt GitHub/GHCR images for AMD64 and ARM64. HAOS downloads the tested image; no local compilation.
- Existing app identity, options, private data and Nocturne source remain intact.

- Required one-time Nocturne 0.2.7 to 0.3.0 database migration bridge. It retains the add-on identity and private data; install and start it successfully before 0.3.1 or later.
## 1.0.101201

- New 1.x distribution: prebuilt GitHub/GHCR images for AMD64 and ARM64. HAOS downloads the tested image; no local compilation.
- Existing app identity, options, private data and Nocturne source remain intact.

## 1.0.99301

- New 1.x distribution: prebuilt GitHub/GHCR images for AMD64 and ARM64. HAOS downloads the tested image; no local compilation.
- Existing app identity, options, private data and Nocturne source remain intact.

## 1.0.98601

- New 1.x distribution: prebuilt GitHub/GHCR images for AMD64 and ARM64. HAOS downloads the tested image; no local compilation.
- Existing app identity, options, private data and Nocturne source remain intact.

## 1.0.88301

- New 1.x distribution: prebuilt GitHub/GHCR images for AMD64 and ARM64. HAOS downloads the tested image; no local compilation.
- Existing app identity, options, private data and Nocturne source remain intact.

## 1.0.85801

- New 1.x distribution: prebuilt GitHub/GHCR images for AMD64 and ARM64. HAOS downloads the tested image; no local compilation.
- Existing app identity, options, private data and Nocturne source remain intact.

## 1.0.84101

- New 1.x distribution: prebuilt GitHub/GHCR images for AMD64 and ARM64. HAOS downloads the tested image; no local compilation.
- Existing app identity, options, private data and Nocturne source remain intact.

## 1.0.74301

- New 1.x distribution: prebuilt GitHub/GHCR images for AMD64 and ARM64. HAOS downloads the tested image; no local compilation.
- Existing app identity, options, private data and Nocturne source remain intact.

## 1.0.68801

- New 1.x distribution: prebuilt GitHub/GHCR images for AMD64 and ARM64. HAOS downloads the tested image; no local compilation.
- Existing app identity, options, ports and private data remain intact.
- API and web use fixed fork-main `613c5f10423a0f1f0ea7777598229ab62705014a`; temporary basals no longer expose relative bolus insulin.

## 1.0.45001

- New 1.x distribution: prebuilt GitHub/GHCR images for AMD64 and ARM64. HAOS downloads the tested image; no local compilation.
- Existing app identity, options, ports and private data remain intact.

## 1.0.43901

- New 1.x distribution: prebuilt GitHub/GHCR images for AMD64 and ARM64. HAOS downloads the tested image; no local compilation.
- Existing app identity, options, ports and private data remain intact.

## 0.1.13-1

- Guided standalone TOTP reset button: selected owner, backup/account confirmation, one-use request, and clear reenrollment steps. No new recovery code or changes to passkeys/data; existing login sessions stay signed in.
- Shared wrapper 0.1.13: opt-in HA maintenance terminal, CLI and recovery wizard across all six channels. Disabled by default; separate password required.
- Existing identities, ports, source pins and data remain intact. Owner recovery accepts only reviewed source commits.

## 0.1.11-1

- Wrapper 0.1.11 forwards the exact Nocturne source commit and actual API build date to Nocturne.
- Source builds record their own publish time; prebuilt API images retain their embedded build date.
- Source pins and stored data remain unchanged.

## 0.1.10-1

- Shared wrapper 0.1.10: explicit `skip_gateway_check`, default false, only effective with `gateway_auth: false`.
- Keep Nocturne permissions, TLS, hostname checks, existing data and keys unchanged; display skipped checks prominently.
- Test A now uses the same visible settings. Existing `verify_native_auth: false`: set `skip_gateway_check: true` in app Configuration, remove the old YAML key, save and restart. The canonical option takes precedence; its new default may restore the private check until migrated.

## 0.1.9-1

- Preserve the configured external HTTPS port in BASE_DOMAIN for API and web URL generation.
- Keep internal listeners, hostname checks, data and upstream source pins unchanged.

## 0.1.8-1

- Toon bovenaan klikbare release-, base- en broncommitinformatie met het doel van het kanaal.
- Toon CPU, geheugen, persistente opslag, vrije schijfruimte en PostgreSQL-databasegrootte.

## 0.1.7-2

- Update paired Nocturne API/web to 0.2.7.
- [Upstream release](https://github.com/nightscout/nocturne/releases/tag/v0.2.7).
- Maintainer review and backup required before installation; database migrations may occur.

## 0.1.6-2

- Update paired Nocturne API/web to 0.2.6.
- [Upstream release](https://github.com/nightscout/nocturne/releases/tag/v0.2.6).
- Maintainer review and backup required before installation; database migrations may occur.

## 0.1.6-1

- Wrapper 0.1.6 forwards external OAuth Bearer tokens in guarded native mode and routes authenticated v4 requests directly to the API.
- Browser session routing, TLS, tenant checks, Basic gateway mode, cookie isolation and internal-header filtering remain enforced.
- Upstream pins, database schema, stored accounts and keys are unchanged. Existing Home Assistant OAuth clients can retry after updating this app.

## 0.1.5-1 — shared wrapper 0.1.5

- Isolate session/setup cookies from Latest even when both use the same hostname.
- Ignore old shared sessions; sign in once again using existing passkeys. No URL, account, database or key changes.
- Preserve internal Nocturne cookie names through a header-only nginx njs adapter; no frontend bundle rewrite.
- Add offline cookie tests and a two-real-container synthetic-session regression test. Real browser/passkey acceptance remains manual.

## 0.1.4-1 — shared wrapper 0.1.4

- Fix native startup against current Nocturne: verify private status and anonymous API denial instead of an obsolete auth flag.
- Keep TLS, completed-owner setup, canonical-host restrictions and Nocturne passkey authentication required. Preserve existing data, keys and default gateway settings.
- Share one functional wrapper version across both channels; independent delivery suffixes track upstream updates without implying different wrapper functionality.
- Show channel/wrapper/package/upstream at startup and the pinned main timestamp on Latest's status page.
- Test configured-native boot/restart in disposable containers with synthetic owner fixtures. Real browser/passkey acceptance remains a manual check.

## 0.1.3

- Rename the existing app to **Nocturne Official Release** without changing its `nocturne_local` slug or private data directory.
- Add a separately installable Latest channel elsewhere in the same repository; no data, account, passkey or settings are copied between channels.
- Nocturne remains the pinned official 0.2.4 release.

## 0.1.2

- Probe Nocturne Web through its dedicated `/health` route. The previous five-second request to `/` could render the dashboard and generate repeated, harmless `401 Bearer` chart errors in the app log.
- Add an explicit `gateway_auth: false` option for an existing instance whose owner account and passkey are already configured. This removes only the extra browser Basic-authentication prompt; Nocturne's own account/passkey authentication remains required.
- Native Nocturne authentication fails closed: startup verifies trusted TLS is configured, Nocturne reports authentication as mandatory and an anonymous protected-data request is denied. A fresh/unconfigured instance must first be completed with `gateway_auth: true`.
- Preserve existing database, account, passkey, instance keys and gateway secret. The option defaults to `true`, so updating does not switch authentication mode automatically.
- Nocturne remains 0.2.4. Real-account/passkey acceptance of the opt-in mode still requires a manual post-install test; CI uses only a disposable empty instance and no medical data.

## 0.1.1

- Validate TLS SAN/hostname, leaf validity and matching private key before startup; reject invalid pairs with safe error codes. Browser trust is still a separate test.
- Stage immutable private certificate copies; automatically check renewed source files and reload only nginx after validation. Reject partial/mismatched renewals and verify the served leaf before accepting a change.
- HA status now distinguishes server checks from unverified browser DNS/trust/passkey checks, shows certificate expiry, and checks a real web HTTP response.
- Add disposable cold-data restore, baseline 0.1.0-to-candidate upgrade, and missing-identity refusal tests. The upstream updater tests its current-main baseline before proposing a candidate.
- Bound the certificate-generation and cold-copy subprocesses themselves (15/90 seconds), inside the existing Docker/workflow limits; regression tests cover both bounds.
- Nocturne remains 0.2.4. No automatic local-to-repository migration, Supervisor backup importer, real-account upgrade proof or live installation changes.
- **Before updating:** confirm your configured certificate is currently valid, covers `public_url` in a DNS SAN and matches its unencrypted key. Invalid/expired certificates now block startup rather than merely causing browser warnings. Keep a coordinated app backup.

## 0.1.0

- First public repository release, based on the locally tested `0.1.0-test2` wrapper.
- Nocturne API/web 0.2.4, pinned by digest; PostgreSQL 17; amd64 only.
- Shared lock/version metadata, daily stable-upstream update proposals, regression checks and disposable container smoke testing.
- Generic installation, migration, architecture and contributor documentation; no personal configuration included.
- Runtime design remains experimental. Repository installation does not migrate an existing local app's data.
## 0.1.12-1

- Add read-only `nocturne-ha` diagnostics to every app channel.
- Use the setup-independent API version endpoint in fresh-instance smoke tests.
