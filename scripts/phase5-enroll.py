#!/usr/bin/env python3
"""Enrôle une personne dans le pipeline mail de la Phase 5 (IA locale).

Le pipeline tourne seul (CronJob `phase5-mail`) : il lui faut, pour chaque
personne, de quoi lire sa boîte et écrire dans son agenda. Ce script crée ces
accès, **dédiés et révocables**, sans jamais toucher au mot de passe de la
personne, et les range dans le Secret `phase5-mail/phase5-mail-secrets` du
cluster — jamais dans le dépôt, jamais à l'écran :

  - un mot de passe d'application Nextcloud « MyOwn IA » (`occ user:auth-tokens:add`) ;
  - un jeton Mailu « MyOwn IA » (API admin, valable comme mot de passe IMAP) ;
  - une fois, un jeton de session du bot Matrix (celui de `tuwunel/tuwunel-bot`).

Enrôler ne vaut pas consentement : au premier passage, le pipeline demande
lui-même à la personne, en message privé Matrix, si elle accepte, et ne fait
rien tant qu'elle n'a pas répondu oui.

    export MYOWN_DOMAIN=<domaine>
    # KUBECTL="sudo k3s kubectl" si lancé sur le serveur ; PHASE5_SSH_HOST=<serveur> à distance
    scripts/phase5-enroll.py status
    scripts/phase5-enroll.py add alice@<domaine>            # résout compte Nextcloud, boîte et id Matrix
    scripts/phase5-enroll.py add alice@<domaine> --rotate   # refait les accès d'une personne déjà enrôlée
    scripts/phase5-enroll.py remove alice@<domaine>         # révoque les deux accès puis retire la personne

La personne doit s'être connectée une fois à Nextcloud (par SSO) pour que son
compte existe, et sa boîte Mailu doit exister. Sinon, `add` s'arrête avant de
créer quoi que ce soit.
"""

import argparse
import base64
import json
import os
import shlex
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "phase5"))
sys.path.insert(0, str(ROOT / "scripts" / "lib"))

import enrollment as en  # noqa: E402

DOMAIN = os.environ.get("MYOWN_DOMAIN") or sys.exit("MYOWN_DOMAIN est obligatoire (domaine de l'installation).")
SSH_HOST = os.environ.get("PHASE5_SSH_HOST")


def info(msg: str) -> None:
    print(msg, file=sys.stderr)


def kubectl(*args: str, stdin: str | None = None, check: bool = True) -> subprocess.CompletedProcess:
    """kubectl local (variable KUBECTL), ou à travers SSH si PHASE5_SSH_HOST est posé.
    Les valeurs sensibles passent par stdin, jamais par les arguments (visibles dans `ps`)."""
    if SSH_HOST:
        cmd = ["ssh", SSH_HOST, "sudo kubectl " + " ".join(shlex.quote(a) for a in args)]
    else:
        cmd = shlex.split(os.environ.get("KUBECTL", "kubectl")) + list(args)
    return subprocess.run(cmd, input=stdin, capture_output=True, text=True, check=check)


def get_secret(namespace: str, name: str) -> dict | None:
    res = kubectl("get", "secret", name, "-n", namespace, "-o", "json", check=False)
    if res.returncode != 0:
        if "NotFound" in res.stderr:
            return None
        sys.exit(f"lecture du Secret {namespace}/{name} impossible : {res.stderr.strip()[:200]}")
    return {k: base64.b64decode(v).decode() for k, v in (json.loads(res.stdout).get("data") or {}).items()}


def put_secret(data: dict) -> None:
    """Remplace les clés données du Secret (les autres clés sont conservées)."""
    kubectl("create", "namespace", en.SECRET_NAMESPACE, check=False)  # ArgoCD (CreateNamespace) l'adopte ensuite
    merged = {**(get_secret(en.SECRET_NAMESPACE, en.SECRET_NAME) or {}), **data}
    manifest = {"apiVersion": "v1", "kind": "Secret",
                "metadata": {"name": en.SECRET_NAME, "namespace": en.SECRET_NAMESPACE, "labels": {"myown/generated": "phase5-enroll"}},
                "data": {k: base64.b64encode(v.encode()).decode() for k, v in merged.items()}}
    kubectl("apply", "-f", "-", stdin=json.dumps(manifest))


# --- jeton du bot Matrix -----------------------------------------------------

def ensure_bot_token() -> None:
    if (get_secret(en.SECRET_NAMESPACE, en.SECRET_NAME) or {}).get("TUWUNEL_ALERTBOT_TOKEN"):
        return
    from matrix_bot import call
    bot = get_secret("tuwunel", "tuwunel-bot")
    if not bot:
        sys.exit("Secret tuwunel/tuwunel-bot introuvable : Tuwunel n'est pas installé ?")
    base = os.environ.get("TUWUNEL_URL", f"https://tuwunel.{DOMAIN}")
    token = call(base, "POST", "/_matrix/client/v3/login", {
        "type": "m.login.password", "identifier": {"type": "m.id.user", "user": bot["username"]},
        "password": bot["password"], "initial_device_display_name": "myown-phase5"})["access_token"]
    put_secret({"TUWUNEL_ALERTBOT_TOKEN": token})
    info("  jeton du bot Matrix créé (appareil « myown-phase5 »)")


# --- accès Nextcloud ---------------------------------------------------------

def occ(command: str) -> str:
    res = kubectl("exec", "-n", "nextcloud", "deploy/nextcloud", "-c", "nextcloud", "--",
                  "su", "-s", "/bin/sh", "www-data", "-c", f"php occ {command}")  # www-data : jamais root, il casserait config.php
    return res.stdout


def mint_nextcloud(uid: str) -> tuple[str, int]:
    password = en.parse_occ_app_password(occ(f"user:auth-tokens:add --name {shlex.quote(en.NEXTCLOUD_TOKEN_NAME)} {shlex.quote(uid)}"))
    token_id = en.find_occ_token_id(occ(f"user:auth-tokens:list --output=json {shlex.quote(uid)}"), en.NEXTCLOUD_TOKEN_NAME)
    return password, token_id


def revoke_nextcloud(uid: str, token_id: int) -> None:
    occ(f"user:auth-tokens:delete {shlex.quote(uid)} {int(token_id)}")


# --- accès Mailu -------------------------------------------------------------

def mailu_api(method: str, path: str, body: dict | None = None) -> dict:
    """Appel à l'API admin de Mailu depuis le pod admin, qui détient API_TOKEN
    dans son environnement : le jeton d'API ne sort jamais du cluster."""
    code = ("import json, os, sys, urllib.request\n"
            "args = json.load(sys.stdin)\n"
            "req = urllib.request.Request('http://127.0.0.1:8080/api/v1' + args['path'], method=args['method'],\n"
            "    data=json.dumps(args['body']).encode() if args['body'] is not None else None,\n"
            "    headers={'Authorization': 'Bearer ' + os.environ['API_TOKEN'], 'Content-Type': 'application/json'})\n"
            "print(urllib.request.urlopen(req, timeout=20).read().decode() or '{}')\n")
    res = kubectl("exec", "-i", "-n", "mailu", "deploy/mailu-admin", "--", "python3", "-c", code,
                  stdin=json.dumps({"method": method, "path": path, "body": body}))
    return json.loads(res.stdout.strip().splitlines()[-1])


def mint_mailu(mailbox: str) -> tuple[str, int]:
    out = mailu_api("POST", "/token", {"email": mailbox, "comment": en.MAILU_TOKEN_COMMENT})
    return out["token"], int(out["id"])


def revoke_mailu(token_id: int) -> None:
    mailu_api("DELETE", f"/token/{int(token_id)}")


# --- commandes ---------------------------------------------------------------

def cmd_status(_args) -> None:
    secret = get_secret(en.SECRET_NAMESPACE, en.SECRET_NAME)
    users = en.load_users(secret)
    print(f"Secret {en.SECRET_NAMESPACE}/{en.SECRET_NAME} : {'présent' if secret else 'absent'}")
    print(f"Jeton du bot Matrix : {'présent' if (secret or {}).get('TUWUNEL_ALERTBOT_TOKEN') else 'absent'}")
    print(f"{len(users)} personne(s) enrôlée(s)")
    for u in en.public_view(users):
        print(f"  - {u['mailbox']}  ({u['matrix_id']}, compte Nextcloud {u['nextcloud_uid']})")


def resolve_identity(email: str, args) -> dict:
    if args.nextcloud_uid and args.mailbox and args.matrix_id:
        return {"nextcloud_uid": args.nextcloud_uid, "mailu_mailbox": args.mailbox, "matrix_id": args.matrix_id}
    import user_directory
    found = en.find_in_directory(user_directory.build_directory(), email)
    if not found:
        sys.exit(f"{email} : aucun compte Authentik avec cette adresse.")
    missing = [label for key, label in (("nextcloud_uid", "compte Nextcloud (connexion SSO jamais faite ?)"),
                                        ("mailu_mailbox", "boîte Mailu"), ("matrix_id", "identifiant Matrix")) if not found.get(key)]
    if missing:
        sys.exit(f"{email} : introuvable ou incomplet — {', '.join(missing)}. Rien n'a été créé.")
    return found


def cmd_add(args) -> None:
    ident = resolve_identity(args.email, args)
    secret = get_secret(en.SECRET_NAMESPACE, en.SECRET_NAME)
    users = en.load_users(secret)
    existing = en.find_enrolled(users, ident["mailu_mailbox"])
    if existing and not args.rotate:
        sys.exit(f"{ident['mailu_mailbox']} est déjà enrôlé. --rotate pour refaire ses accès.")

    ensure_bot_token()
    nc_password = nc_id = imap_password = imap_id = None
    try:
        nc_password, nc_id = mint_nextcloud(ident["nextcloud_uid"])
        info("  mot de passe d'application Nextcloud créé")
        imap_password, imap_id = mint_mailu(ident["mailu_mailbox"])
        info("  jeton Mailu créé")
        entry = {"matrix_id": ident["matrix_id"], "nextcloud_uid": ident["nextcloud_uid"], "mailbox": ident["mailu_mailbox"],
                 "nc_app_password": nc_password, "imap_password": imap_password, "nc_token_id": nc_id, "imap_token_id": imap_id}
        put_secret({"USERS_JSON": json.dumps(en.upsert_user(users, entry))})
    except BaseException:
        # Rien n'a été rangé : ne pas laisser d'accès orphelins derrière soi.
        for revoke, ref in ((revoke_nextcloud, (ident["nextcloud_uid"], nc_id) if nc_id else None), (revoke_mailu, (imap_id,) if imap_id else None)):
            if ref:
                try:
                    revoke(*ref)
                except Exception:
                    info("  ! révocation d'un accès créé en cours de route impossible : à retirer à la main")
        raise
    if existing:  # l'ancien couple n'est plus référencé nulle part : le révoquer
        for what, fn, ref in (("Nextcloud", revoke_nextcloud, (existing["nextcloud_uid"], existing.get("nc_token_id"))), ("Mailu", revoke_mailu, (existing.get("imap_token_id"),))):
            if all(r is not None for r in ref):
                try:
                    fn(*ref)
                except Exception:
                    info(f"  ! ancien accès {what} non révoqué : à retirer à la main")
    print(f"{ident['mailu_mailbox']} enrôlé·e. Le pipeline lui demandera son accord en message privé avant toute action.")


def cmd_remove(args) -> None:
    users = en.load_users(get_secret(en.SECRET_NAMESPACE, en.SECRET_NAME))
    target = en.find_enrolled(users, args.email)
    if not target:
        sys.exit(f"{args.email} n'est pas enrôlé·e.")
    problems = []
    for what, fn, ref in (("Nextcloud", revoke_nextcloud, (target["nextcloud_uid"], target.get("nc_token_id"))), ("Mailu", revoke_mailu, (target.get("imap_token_id"),))):
        if any(r is None for r in ref):
            problems.append(f"{what} (identifiant du jeton inconnu)")
            continue
        try:
            fn(*ref)
        except Exception:
            problems.append(what)
    remaining, _ = en.remove_user(users, target["matrix_id"])
    put_secret({"USERS_JSON": json.dumps(remaining)})
    print(f"{target['mailbox']} retiré·e du pipeline.")
    if problems:
        print(f"Accès à révoquer à la main : {', '.join(problems)} (réglages de sécurité de Nextcloud, jetons de la boîte dans Mailu).")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status").set_defaults(fn=cmd_status)
    add = sub.add_parser("add")
    add.add_argument("email")
    add.add_argument("--rotate", action="store_true")
    for flag in ("--nextcloud-uid", "--mailbox", "--matrix-id"):  # court-circuite l'annuaire (tests, cas particuliers)
        add.add_argument(flag, help=argparse.SUPPRESS)
    add.set_defaults(fn=cmd_add)
    rm = sub.add_parser("remove")
    rm.add_argument("email")
    rm.set_defaults(fn=cmd_remove)
    args = ap.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
