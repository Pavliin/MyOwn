"""Posts a family-facing announcement to the shared #etat-du-systeme
Matrix room, as MyOwn's bot (the same account that posts the alerts —
deliberately reused: same "what's going on with our system?" channel from
the family's point of view, cf. architecture.md §6).

Intended for the sensitive-service update workflow: notify before a
manual ArgoCD sync goes out for a family-facing service, so people get
a heads-up instead of an unannounced change (cf. architecture.md §6,
"Canal d'annonce familial").

Usage (on the server, or anywhere $KUBECTL reaches the cluster):
    MYOWN_DOMAIN=<domaine> KUBECTL="sudo k3s kubectl" \
      python3 tuwunel-announce.py "Nextcloud : mise à jour ce soir à 22h, ~10 min d'interruption prévue."

Credentials: the bot's, read from the cluster Secret tuwunel/tuwunel-bot
(scripts/lib/matrix_bot.py) — never displayed; the session is closed after.
"""

import os
import sys
import time
import urllib.parse

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "lib"))
from matrix_bot import bot_session, call, logout  # noqa: E402

DOMAIN = os.environ.get("MYOWN_DOMAIN") or sys.exit("MYOWN_DOMAIN est obligatoire (domaine de l'installation).")


def main():
    if len(sys.argv) < 2:
        sys.exit('Usage: tuwunel-announce.py "message"')
    base, token, room_id = bot_session(DOMAIN, device="announce")
    try:
        event = call(base, "PUT",
                     f"/_matrix/client/v3/rooms/{urllib.parse.quote(room_id)}/send/m.room.message/{time.time_ns()}",
                     {"msgtype": "m.text", "body": f"📢 {sys.argv[1]}"}, token)
        print(f"Annonce envoyée (event {event['event_id']})")
    finally:
        logout(base, token)


if __name__ == "__main__":
    main()
