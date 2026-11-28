"""Completes the Jellyfin startup wizard and installs/configures the
Authentik SSO plugin (scottfridwin/jellyfin-plugin-authentik).

Not GitOps-managed: Jellyfin has no declarative way to install a plugin
or complete first-run setup (same category as Uptime Kuma, see
uptime-kuma-setup.py) — this script is the reproducible alternative to
clicking through the Dashboard, kept in git so it doesn't have to be
redone by hand after every cluster recreation. The Authentik side (OAuth2
Provider + Application) IS GitOps-managed, see
gitops/manifests/authentik-blueprints/templates/jellyfin-sso.yaml.

Usage:
    uv venv && source .venv/bin/activate && uv pip install requests
    # Pull the real client secret out of the encrypted secret rather than
    # retyping it — Authentik's side (authentik-sso-clients) is derived from
    # this same value, both sides of the same OAuth2 client.
    export JELLYFIN_SSO_CLIENT_SECRET=$(kubectl get secret jellyfin-secrets -n jellyfin -o jsonpath='{.data.SSO_CLIENT_SECRET}' | base64 -d)
    python3 jellyfin-sso-setup.py
    # On first run against a fresh instance, omit JELLYFIN_ADMIN_PASSWORD —
    # a random local admin account is created and printed once; save it
    # (it belongs in the cluster Secret jellyfin/jellyfin-secrets, ADMIN_PASSWORD) and re-export it for reruns.
    # Requires kubectl pointed at the right cluster/context: Jellyfin's own
    # /System/Restart API accepts the call (204) but does not actually
    # cycle the container in this deployment (no supervisor process inside
    # it to relaunch — confirmed live, restart count stayed at 0) — a
    # freshly installed plugin only loads after a real pod restart, done
    # here via `kubectl rollout restart`.

Idempotent: safe to rerun against an already-configured instance (skips
the startup wizard if already completed, skips plugin install/restart if
already installed, always re-applies the plugin configuration).
"""

import os
import secrets
import shlex
import string
import subprocess
import sys
import time

import requests

# Domaine de l'installation (valeur `domain` de gitops/apps), obligatoire.
DOMAIN = os.environ.get("MYOWN_DOMAIN") or sys.exit("MYOWN_DOMAIN est obligatoire (domaine de l'installation).")
BASE = os.environ.get("JELLYFIN_URL", f"https://jellyfin.{DOMAIN}")
ADMIN_USER = "admin"
PLUGIN_NAME = "Authentik SSO"
PLUGIN_ID = "f4c1d2a3b5e647899abcdef012345678"
PLUGIN_REPO_URL = "https://scottfridwin.github.io/jellyfin-plugin-authentik/manifest.json"

# authentik.offsystem.fr, not myown-authentik.local: this is what Authentik
# mirrors into the browser login redirect too (Host of whichever request
# fetched discovery/config) — see notes-techniques.md, "Nom de domaine réel
# + Let's Encrypt". Resolves internally post split-horizon DNS regardless.
AUTHENTIK_URL = os.environ.get("JELLYFIN_SSO_AUTHENTIK_URL", f"https://authentik.{DOMAIN}")
SSO_CLIENT_ID = os.environ.get("JELLYFIN_SSO_CLIENT_ID", "jellyfin")
SSO_CLIENT_SECRET = os.environ.get("JELLYFIN_SSO_CLIENT_SECRET")
if not SSO_CLIENT_SECRET:
    raise SystemExit(
        "Set JELLYFIN_SSO_CLIENT_SECRET (cluster Secret jellyfin/jellyfin-secrets) before running."
    )

ADMIN_PASS = os.environ.get("JELLYFIN_ADMIN_PASSWORD")
generated_password = False
if not ADMIN_PASS:
    ADMIN_PASS = "".join(secrets.choice(string.ascii_letters + string.digits) for _ in range(24))
    generated_password = True

AUTH_HEADER_TMPL = 'MediaBrowser Client="myown-setup", Device="setup-script", DeviceId="myown-setup-script", Version="1.0.0"'


def info(msg: str) -> None:
    print(f"[jellyfin-sso-setup] {msg}", file=sys.stderr)


s = requests.Session()

public_info = s.get(f"{BASE}/System/Info/Public").json()

if not public_info["StartupWizardCompleted"]:
    info("Completing startup wizard...")
    s.post(
        f"{BASE}/Startup/Configuration",
        json={
            "ServerName": "MyOwn Jellyfin",
            "UICulture": "fr-FR",
            "MetadataCountryCode": "FR",
            "PreferredMetadataLanguage": "fr",
        },
    ).raise_for_status()
    # Jellyfin 10.11 : POST /Startup/User répond 404 tant que GET
    # /Startup/User n'a pas créé l'utilisateur initial de l'assistant.
    s.get(f"{BASE}/Startup/User").raise_for_status()
    s.post(f"{BASE}/Startup/User", json={"Name": ADMIN_USER, "Password": ADMIN_PASS}).raise_for_status()
    s.post(
        f"{BASE}/Startup/RemoteAccess",
        json={"EnableRemoteAccess": True, "EnableAutomaticPortMapping": False},
    ).raise_for_status()
    s.post(f"{BASE}/Startup/Complete").raise_for_status()
    if generated_password:
        info(f"Generated admin password (save this): {ADMIN_PASS}")
else:
    info("Startup wizard already completed, skipping.")
    if not os.environ.get("JELLYFIN_ADMIN_PASSWORD"):
        raise SystemExit("Startup wizard already done — set JELLYFIN_ADMIN_PASSWORD to authenticate.")

s.headers["Authorization"] = AUTH_HEADER_TMPL
auth_resp = s.post(f"{BASE}/Users/AuthenticateByName", json={"Username": ADMIN_USER, "Pw": ADMIN_PASS})
auth_resp.raise_for_status()
token = auth_resp.json()["AccessToken"]
s.headers["Authorization"] = f'{AUTH_HEADER_TMPL}, Token="{token}"'

plugins = s.get(f"{BASE}/Plugins").json()
plugin = next((p for p in plugins if p["Name"] == PLUGIN_NAME), None)

if plugin is None:
    info("Installing Authentik SSO plugin...")
    s.post(f"{BASE}/Repositories", json=[{"Name": PLUGIN_NAME, "Url": PLUGIN_REPO_URL, "Enabled": True}]).raise_for_status()
    # Retried: on a fresh install the first call can 404 (catalog not refreshed
    # yet after adding the repository) or 500 (download host not resolved —
    # one of the cluster resolvers refusing queries, seen 2026-11-28). Both
    # seen in a fresh VM, both gone on a later attempt.
    for attempt in range(1, 7):
        r = s.post(
            f"{BASE}/Packages/Installed/{PLUGIN_NAME.replace(' ', '%20')}",
            params={"repositoryUrl": PLUGIN_REPO_URL},
        )
        if r.ok:
            break
        if attempt == 6:
            r.raise_for_status()
        info(f"Plugin install answered {r.status_code}, retrying in 15 s ({attempt}/5)...")
        time.sleep(15)

    info("Restarting the Jellyfin pod (Jellyfin's own /System/Restart doesn't"
         " actually cycle the container in this deployment)...")
    kubectl = shlex.split(os.environ.get("KUBECTL", "kubectl"))
    subprocess.run(kubectl + ["rollout", "restart", "deployment/jellyfin", "-n", "jellyfin"], check=True)
    subprocess.run(
        kubectl + ["rollout", "status", "deployment/jellyfin", "-n", "jellyfin", "--timeout=300s"],
        check=True,
    )

    info("Waiting for the plugin to report Active...")
    for _ in range(60):
        time.sleep(3)
        try:
            plugins = s.get(f"{BASE}/Plugins").json()
        except (requests.RequestException, ValueError):
            continue  # Jellyfin encore en démarrage après le redémarrage du pod
        plugin = next((p for p in plugins if p["Name"] == PLUGIN_NAME), None)
        if plugin and plugin["Status"] == "Active":
            break
    else:
        raise SystemExit(f"Plugin did not become Active in time, last status: {plugin}")
else:
    info("Plugin already installed, skipping install/restart.")

if plugin["Status"] != "Active":
    raise SystemExit(
        f"Plugin status is {plugin['Status']!r}, not Active — check server logs for an assembly-load error "
        "(known cause: Jellyfin image tag out of sync with the plugin's compiled Jellyfin.Controller version, "
        "see notes-techniques.md)."
    )

info("Configuring plugin...")
s.post(
    f"{BASE}/Plugins/{PLUGIN_ID}/Configuration",
    json={
        "AuthentikUrl": AUTHENTIK_URL,
        "ClientId": SSO_CLIENT_ID,
        "ClientSecret": SSO_CLIENT_SECRET,
        "AdminGroup": "myown-admins",  # groupe des admins de MyOwn (blueprint admins.yaml)
        "AllowedGroup": "",
        # Real bug found live once jellyfin.offsystem.fr (real domain, HTTPS
        # via Traefik) existed alongside myown-jellyfin.local (plain HTTP):
        # the plugin builds its redirect_uri from the raw inbound
        # scheme/Host it sees from Kestrel, not any X-Forwarded-* header —
        # confirmed by testing with explicit X-Forwarded-Proto/Host headers
        # from a pod genuinely inside Jellyfin's own Known Proxies CIDR,
        # which had zero effect. Since Traefik always forwards plain HTTP
        # internally (TLS terminates at the ingress), every request looked
        # like HTTP to the plugin regardless of what scheme the real client
        # used — redirect_uri stayed http:// even for the HTTPS public host,
        # Authentik correctly rejected it (400, no matching redirect_uris
        # entry). This flag bypasses that detection entirely and always
        # builds https:// — same effective fix as Nextcloud's
        # phpClientHttpsFix, different mechanism.
        "ForceHttpsRedirect": True,
        "AutoCreateUsers": True,
        "EnableGroupSync": True,
        "EnableContentPolicySync": False,
        "GGroup": "",
        "TvY7Group": "",
        "PgGroup": "",
        "Pg13Group": "",
        "Tv14Group": "",
        "EnableProfileImageSync": True,
        "ProfileImageClaim": "picture",
    },
).raise_for_status()

info("Adding the login page button (no dedicated plugin hook — Jellyfin's"
     " own branding config, POST /System/Configuration/Branding; note this"
     " is a distinct route from the generic /System/Configuration/{key},"
     " which silently accepts a body but doesn't persist it for this key)...")
s.post(
    f"{BASE}/System/Configuration/Branding",
    json={
        "LoginDisclaimer": (
            '<form action="/authentik/login" class="sso-login-form">'
            '<button type="submit" class="sso-login-btn">Se connecter avec Authentik</button>'
            "</form>"
        ),
        "CustomCss": (
            ".sso-login-form { margin-top: 1.5em; text-align: center; } "
            ".sso-login-btn { display: inline-flex; align-items: center; justify-content: center; "
            "padding: 0.75em 1.5em; width: 100%; max-width: 300px; background: #fd4b2d; color: #fff; "
            "border: none; border-radius: 4px; font-size: 1em; font-weight: 500; cursor: pointer; "
            "transition: background 0.2s; } "
            ".sso-login-btn:hover { background: #e0432a; }"
        ),
        "SplashscreenEnabled": False,
    },
).raise_for_status()

info(f"Done — SSO login available at https://jellyfin.{DOMAIN}/authentik/login (button now on the login page too)")
