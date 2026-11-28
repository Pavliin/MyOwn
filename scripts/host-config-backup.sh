#!/usr/bin/env bash
# Copie de la configuration d'hôte (WireGuard) dans le Secret
# myown-backup/host-config, inclus dans la sauvegarde des secrets
# (gitops/manifests/secrets-backup) et donc dans sa copie sur clé USB
# (scripts/secrets-usb.sh). À lancer sur le serveur, en root :
#
#   sudo scripts/host-config-backup.sh sauver      /etc/wireguard/*.conf → Secret
#   sudo scripts/host-config-backup.sh restaurer   Secret → /etc/wireguard (absents seulement)
#
# Les fichiers de /etc/wireguard restent la référence ; le Secret n'en est que la
# copie, refaite par les scripts WireGuard après chaque changement. Rien n'est
# jamais affiché ni écrit ailleurs qu'en mémoire (tmpfs).
#
# Avec MYOWN_WGMAIL_VPS_HOST (et MYOWN_WGMAIL_VPS_SSH_KEY), `sauver` copie aussi
# la configuration du tunnel du relais mail côté VPS (clé vps--<interface>.conf) ;
# `restaurer` ne la renvoie pas d'elle-même sur un VPS : voir
# scripts/wireguard-mail-relay-setup.sh.
set -euo pipefail

NS=myown-backup
NAME=host-config
if [ -n "${KUBECTL:-}" ]; then read -r -a K <<<"$KUBECTL"
elif command -v k3s >/dev/null; then K=(k3s kubectl)
else K=(kubectl); fi

die() { echo "ARRÊT : $*" >&2; exit 1; }
[ $# -eq 1 ] || { sed -n '2,17p' "$0"; exit 1; }
[ "$(id -u)" -eq 0 ] || die "à lancer en root (sudo) : /etc/wireguard n'est lisible que par root"
"${K[@]}" get namespace "$NS" >/dev/null 2>&1 || die "namespace $NS absent : cluster pas encore installé ?"

TMP="$(mktemp -d /dev/shm/myown-host-config-XXXXXX)"
trap 'rm -rf "$TMP"' EXIT
umask 077

case "$1" in
  sauver)
    shopt -s nullglob
    for f in /etc/wireguard/*.conf; do cp "$f" "$TMP/$(basename "$f")"; done
    if [ -n "${MYOWN_WGMAIL_VPS_HOST:-}" ]; then
      iface="${MYOWN_WGMAIL_IFACE:-wg-mail0}"
      [ -n "${MYOWN_WGMAIL_VPS_SSH_KEY:-}" ] || die "MYOWN_WGMAIL_VPS_SSH_KEY requis avec MYOWN_WGMAIL_VPS_HOST (chemin complet : ce script tourne en root)"
      ssh -i "$MYOWN_WGMAIL_VPS_SSH_KEY" "$MYOWN_WGMAIL_VPS_HOST" \
        "sudo cat /etc/wireguard/$iface.conf" >"$TMP/vps--$iface.conf" \
        || die "configuration du VPS illisible ($MYOWN_WGMAIL_VPS_HOST)"
    fi
    # Clés déjà dans le Secret et absentes ici (VPS non joint cette fois) : conservées.
    if "${K[@]}" get secret "$NAME" -n "$NS" -o json >"$TMP/existing.json" 2>/dev/null; then
      python3 - "$TMP" <<'PY'
import base64, json, os, sys
for k, v in (json.load(open(os.path.join(sys.argv[1], "existing.json"))).get("data") or {}).items():
    p = os.path.join(sys.argv[1], k)
    if not os.path.exists(p):
        open(p, "wb").write(base64.b64decode(v))
PY
    fi
    rm -f "$TMP/existing.json"
    files=("$TMP"/*.conf)
    [ ${#files[@]} -gt 0 ] || die "aucune configuration WireGuard à copier"
    args=()
    for f in "${files[@]}"; do args+=(--from-file="$(basename "$f")=$f"); done
    "${K[@]}" create secret generic "$NAME" -n "$NS" "${args[@]}" --dry-run=client -o json \
      | python3 -c 'import json,sys; s=json.load(sys.stdin); s["metadata"]["labels"]={"myown.offsystem.fr/generated":"true"}; print(json.dumps(s))' \
      | "${K[@]}" apply -f - >/dev/null
    echo "Secret $NS/$NAME à jour : $(cd "$TMP" && ls *.conf | tr '\n' ' ')"
    ;;
  restaurer)
    "${K[@]}" get secret "$NAME" -n "$NS" -o json >"$TMP/s.json" 2>/dev/null \
      || die "Secret $NS/$NAME absent (restaurer d'abord les secrets : scripts/secrets-usb.sh restaurer)"
    install -d -m 700 /etc/wireguard
    python3 - "$TMP/s.json" <<'PY'
import base64, json, os, subprocess, sys
for k, v in sorted((json.load(open(sys.argv[1])).get("data") or {}).items()):
    if k.startswith("vps--"):
        print(f"  {k} : configuration du VPS, à remettre sur le VPS (scripts/wireguard-mail-relay-setup.sh)")
        continue
    dest = os.path.join("/etc/wireguard", k)
    if os.path.exists(dest):
        print(f"  {k} : déjà présent, laissé tel quel")
        continue
    fd = os.open(dest, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    os.write(fd, base64.b64decode(v)); os.close(fd)
    iface = k[:-5]
    subprocess.run(["systemctl", "enable", "--now", f"wg-quick@{iface}"], check=True)
    print(f"  {k} : restauré, wg-quick@{iface} démarré")
PY
    ;;
  *) die "mode inconnu : $1 (sauver ou restaurer)" ;;
esac
