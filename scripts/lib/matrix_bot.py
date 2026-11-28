"""Session Matrix du bot de MyOwn (tuwunel/tuwunel-bot), pour les scripts lancés
à la main : identifiants lus dans le cluster, jamais affichés ni écrits.

    from matrix_bot import bot_session
    base, token, room_id = bot_session(domain, device="announce")

Le salon est #etat-du-systeme:<domaine>, créé par scripts/myown-admin.py init.
"""
import base64
import json
import os
import shlex
import subprocess
import urllib.parse
import urllib.request


def _kubectl(*args):
    cmd = shlex.split(os.environ.get("KUBECTL", "kubectl")) + list(args)
    return subprocess.run(cmd, capture_output=True, text=True, check=True).stdout


def call(base, method, path, body=None, token=None):
    req = urllib.request.Request(base + path, method=method,
                                 data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Content-Type": "application/json"})
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read() or b"{}")


def bot_session(domain, device):
    """(base, access_token, room_id). Le jeton crée un appareil « myown-<device> »
    pour le bot : à fermer par logout() si on n'en a plus besoin."""
    data = json.loads(_kubectl("get", "secret", "tuwunel-bot", "-n", "tuwunel", "-o", "json"))["data"]
    user, password = (base64.b64decode(data[k]).decode() for k in ("username", "password"))
    base = os.environ.get("TUWUNEL_URL", f"https://tuwunel.{domain}")
    token = call(base, "POST", "/_matrix/client/v3/login", {
        "type": "m.login.password", "identifier": {"type": "m.id.user", "user": user},
        "password": password, "initial_device_display_name": f"myown-{device}"})["access_token"]
    alias = urllib.parse.quote(f"#etat-du-systeme:{domain}")
    room_id = call(base, "GET", f"/_matrix/client/v3/directory/room/{alias}")["room_id"]
    return base, token, room_id


def logout(base, token):
    try:
        call(base, "POST", "/_matrix/client/v3/logout", {}, token)
    except Exception:
        pass
