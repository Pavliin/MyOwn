"""Pure helpers behind scripts/phase5-enroll.py (kept free of kubectl and of
the network so they can be tested offline).

The pipeline runs unattended with one credential pair per enrolled person:
a Nextcloud app password and a Mailu token. Neither is the person's own
password, both are named and revocable on their own. The list of enrolled
people lives in the cluster Secret `phase5-mail/phase5-mail-secrets`
(key USERS_JSON), never in git.
"""

import json

SECRET_NAMESPACE = "phase5-mail"
SECRET_NAME = "phase5-mail-secrets"
NEXTCLOUD_TOKEN_NAME = "MyOwn IA"
MAILU_TOKEN_COMMENT = "MyOwn IA"

# What each user entry carries. The first five are read by cron_runner.py;
# the two ids only exist so the credentials can be revoked later.
CREDENTIAL_KEYS = ("nc_app_password", "imap_password")
PUBLIC_KEYS = ("matrix_id", "nextcloud_uid", "mailbox", "imap_token_id", "nc_token_id")


def parse_occ_app_password(output: str) -> str:
    """`occ user:auth-tokens:add` prints a warning line, then `app password:`
    and the token on the next line."""
    lines = [line.strip() for line in output.splitlines()]
    for i, line in enumerate(lines):
        if line.lower().startswith("app password") and i + 1 < len(lines) and lines[i + 1]:
            return lines[i + 1]
    raise ValueError("pas de mot de passe d'application dans la sortie d'occ")


def find_occ_token_id(list_output: str, name: str) -> int:
    """Id of the newest token called `name` in `occ user:auth-tokens:list
    --output=json` (the JSON is the last line; the command may print notices
    before it)."""
    tokens = json.loads(list_output.strip().splitlines()[-1])
    if isinstance(tokens, dict):
        tokens = list(tokens.values())
    matching = [t["id"] for t in tokens if t.get("name") == name]
    if not matching:
        raise ValueError(f"aucun jeton « {name} » dans la liste d'occ")
    return max(matching)


def load_users(secret_data: dict | None) -> list[dict]:
    raw = (secret_data or {}).get("USERS_JSON")
    return json.loads(raw) if raw else []


def upsert_user(users: list[dict], entry: dict) -> list[dict]:
    """Replaces the entry with the same matrix_id, or appends a new one."""
    kept = [u for u in users if u.get("matrix_id") != entry["matrix_id"]]
    return kept + [entry]


def remove_user(users: list[dict], matrix_id: str) -> tuple[list[dict], dict | None]:
    removed = next((u for u in users if u.get("matrix_id") == matrix_id), None)
    return [u for u in users if u.get("matrix_id") != matrix_id], removed


def find_enrolled(users: list[dict], identifier: str) -> dict | None:
    """By e-mail address (mailbox) or Matrix id, case-insensitively."""
    wanted = identifier.strip().lower()
    return next((u for u in users if wanted in (u.get("mailbox", "").lower(), u.get("matrix_id", "").lower())), None)


def find_in_directory(directory: list[dict], email: str) -> dict | None:
    wanted = email.strip().lower()
    return next((e for e in directory if (e.get("email") or "").lower() == wanted
                 or (e.get("mailu_mailbox") or "").lower() == wanted), None)


def public_view(users: list[dict]) -> list[dict]:
    """Who is enrolled, with no credential in it — what `status` may print."""
    return [{k: u.get(k) for k in PUBLIC_KEYS} for u in users]
