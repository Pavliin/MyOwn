#!/usr/bin/env bash
# Checks k3s API health and, after MYOWN_WD_THRESHOLD consecutive
# failures, restarts the k3s service automatically — no human
# intervention needed for the common case. See architecture.md §6 and
# wireguard/README.md for why this runs on the host, outside the
# cluster it watches: if it lived inside, a total cluster outage would
# take the thing meant to fix it down too.
#
# Installed to /usr/local/bin/myown-watchdog-check.sh and triggered
# every 60s by the myown-watchdog.timer unit — see watchdog-setup.sh.
# Not meant to be run manually except for testing.
#
# State persisted across runs in STATE_DIR (each run is a fresh
# short-lived process, triggered by the timer, nothing survives in
# memory between runs):
#   failcount               consecutive failed health checks
#   remediation-timestamps  one unix timestamp per restart attempt,
#                           used to rate-limit remediation attempts
#   gave-up                 marker: already sent the "giving up" alert
#                           for the *current* incident, cleared once
#                           healthy again
#   pending-notifications   queued Tuwunel messages, tab-separated
#                           (timestamp, text) — see the honest
#                           limitation below
#
# Alerting limitation, stated plainly rather than glossed over: Tuwunel
# itself runs inside the cluster this watchdog watches, so a message
# can only be delivered once the cluster is actually reachable again.
# During a total outage nothing can be sent in real time — this is the
# same blind spot already consciously accepted for Uptime Kuma
# (roadmap.md). Queuing notifications and flushing them on the first
# healthy tick afterwards covers the common case (transient failure,
# self-healed) close to real time, and still gives after-the-fact
# visibility for the worst case (gave up after the remediation cap).

set -euo pipefail

STATE_DIR="${MYOWN_WD_STATE_DIR:-/var/lib/myown-watchdog}"
# Bot credentials (tuwunel/tuwunel-bot) and domain (the `root` Application's
# `domain` value) are read from the cluster itself when a notification is
# flushed — only ever on a healthy tick, so the cluster is reachable by
# definition. No key or secret file on the host (was a SOPS file + age key
# until 2026-11-28).

THRESHOLD="${MYOWN_WD_THRESHOLD:-3}"
MAX_REMEDIATIONS_PER_HOUR="${MYOWN_WD_MAX_REMEDIATIONS_PER_HOUR:-3}"
WINDOW_SECONDS=3600
TUWUNEL_URL="${MYOWN_WD_TUWUNEL_URL:-}"   # default: https://tuwunel.<domain>

FAILCOUNT_FILE="$STATE_DIR/failcount"
REMEDIATIONS_FILE="$STATE_DIR/remediation-timestamps"
GAVE_UP_FILE="$STATE_DIR/gave-up"
PENDING_FILE="$STATE_DIR/pending-notifications"

mkdir -p "$STATE_DIR"
touch "$REMEDIATIONS_FILE" "$PENDING_FILE"
[ -s "$FAILCOUNT_FILE" ] || echo 0 > "$FAILCOUNT_FILE"

log() {
    logger -t myown-watchdog -- "$1"
}

queue_notification() {
    printf '%s\t%s\n' "$(date +%s)" "$1" >> "$PENDING_FILE"
}

k3s_healthy() {
    k3s kubectl get --raw /healthz --request-timeout=5s >/dev/null 2>&1
}

flush_pending_notifications() {
    [ -s "$PENDING_FILE" ] || return 0
    k3s_healthy || return 0
    # One Python pass: login as the bot, resolve #etat-du-systeme:<domain>,
    # send each queued message; prints the lines still to send (kept for the
    # next healthy tick) on stdout, logs what happened. Nothing secret is
    # printed; the password only travels through the login request.
    # MYOWN_WD_DRY_RUN=1: everything but the sending (to test by hand).
    local remaining
    if ! remaining="$(TUWUNEL_URL="$TUWUNEL_URL" DRY_RUN="${MYOWN_WD_DRY_RUN:-}" python3 - "$PENDING_FILE" <<'PY'
import base64, json, os, subprocess, sys, time, urllib.parse, urllib.request

def log(msg):
    subprocess.run(["logger", "-t", "myown-watchdog", "--", msg])
    if os.environ.get("DRY_RUN"):
        print(msg, file=sys.stderr)

def kube(*args):
    return subprocess.run(["k3s", "kubectl", *args], capture_output=True, text=True, check=True).stdout

pending = [l for l in open(sys.argv[1]).read().splitlines() if "\t" in l]
try:
    data = json.loads(kube("get", "secret", "tuwunel-bot", "-n", "tuwunel", "-o", "json"))["data"]
    user, password = (base64.b64decode(data[k]).decode() for k in ("username", "password"))
    domain = kube("get", "application", "root", "-n", "argocd", "-o",
                  "jsonpath={.spec.source.helm.valuesObject.domain}").strip()
    assert domain, "domaine introuvable dans l'Application root"
    base = os.environ.get("TUWUNEL_URL") or f"https://tuwunel.{domain}"

    def call(method, path, body=None, token=None):
        req = urllib.request.Request(base + path, method=method,
                                     data=json.dumps(body).encode() if body is not None else None,
                                     headers={"Content-Type": "application/json"})
        if token:
            req.add_header("Authorization", f"Bearer {token}")
        with urllib.request.urlopen(req, timeout=10) as r:
            return json.loads(r.read() or b"{}")

    token = call("POST", "/_matrix/client/v3/login", {
        "type": "m.login.password", "identifier": {"type": "m.id.user", "user": user},
        "password": password, "initial_device_display_name": "myown-watchdog"})["access_token"]
    alias = urllib.parse.quote(f"#etat-du-systeme:{domain}")
    room = urllib.parse.quote(call("GET", f"/_matrix/client/v3/directory/room/{alias}")["room_id"])
except Exception as e:  # cluster just back, Tuwunel absent or not ready: retry next tick
    log(f"notifications en attente non envoyées : {e}")
    print("\n".join(pending))
    sys.exit(0)

left = []
if os.environ.get("DRY_RUN"):
    log(f"essai : connexion du bot et salon {urllib.parse.unquote(room)} OK, {len(pending)} message(s) non envoyé(s)")
    pending, left = [], pending
for line in pending:
    msg = line.split("\t", 1)[1]
    try:
        call("PUT", f"/_matrix/client/v3/rooms/{room}/send/m.room.message/{time.time_ns()}",
             {"msgtype": "m.text", "body": f"[MyOwn Watchdog] {msg}"}, token)
        log(f"notification envoyée: {msg}")
    except Exception:
        left.append(line)
try:
    call("POST", "/_matrix/client/v3/logout", {}, token)  # no device left behind
except Exception:
    pass
print("\n".join(left))
PY
    )"; then
        log "envoi des notifications : échec inattendu, conservées"
        return 0
    fi
    printf '%s\n' "$remaining" | sed '/^$/d' > "$PENDING_FILE"
}

if k3s_healthy; then
    echo 0 > "$FAILCOUNT_FILE"
    rm -f "$GAVE_UP_FILE"
    flush_pending_notifications
    exit 0
fi

FAILCOUNT=$(($(cat "$FAILCOUNT_FILE") + 1))
echo "$FAILCOUNT" > "$FAILCOUNT_FILE"
log "échec du contrôle de santé k3s ($FAILCOUNT/$THRESHOLD consécutifs)"

if [ "$FAILCOUNT" -lt "$THRESHOLD" ]; then
    exit 0
fi

NOW=$(date +%s)
CUTOFF=$((NOW - WINDOW_SECONDS))
RECENT=$(awk -v cutoff="$CUTOFF" '$1 > cutoff' "$REMEDIATIONS_FILE" | wc -l)

if [ "$RECENT" -ge "$MAX_REMEDIATIONS_PER_HOUR" ]; then
    if [ ! -f "$GAVE_UP_FILE" ]; then
        log "seuil atteint mais $MAX_REMEDIATIONS_PER_HOUR remédiations déjà tentées dans la dernière heure — abandon, intervention humaine nécessaire"
        queue_notification "Watchdog : le cluster reste indisponible malgré $MAX_REMEDIATIONS_PER_HOUR redémarrages tentés dans la dernière heure. Le watchdog abandonne — intervention manuelle nécessaire (VPN admin)."
        touch "$GAVE_UP_FILE"
    fi
    exit 0
fi

log "seuil atteint, redémarrage de k3s"
echo "$NOW" >> "$REMEDIATIONS_FILE"
queue_notification "Watchdog : le cluster ne répondait plus depuis $((THRESHOLD * 60))s, redémarrage automatique de k3s tenté."
systemctl restart k3s
echo 0 > "$FAILCOUNT_FILE"
