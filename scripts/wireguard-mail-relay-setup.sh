#!/usr/bin/env bash
# Bootstraps (first run) or extends (subsequent runs) the WireGuard tunnel
# between the VPS façade and the "home" machine that hosts Mailu — see
# wireguard-mail-relay/README.md for why this is a separate tunnel from the
# admin VPN (wireguard/), and why the server role is inverted (VPS = server,
# home = client) compared to it.
#
# Unlike scripts/wireguard-setup.sh (meant to run ON the server machine
# itself), this one applies the server side on the VPS *remotely* over SSH
# (an account with passwordless sudo there), then writes the resulting
# client config locally for the "home" side. The VPS's live
# /etc/wireguard/<iface>.conf is the reference (read over SSH to add a peer);
# its copy goes into the cluster's myown-backup/host-config Secret, part of
# the secrets backup — never into git. Installing the client config still
# needs interactive sudo, so that last step is printed for you to run.
#
# Env vars:
#   MYOWN_WGMAIL_VPS_HOST     ssh user@host for the VPS (required)
#   MYOWN_WGMAIL_VPS_SSH_KEY  path to the VPS SSH private key, default
#                             "$HOME/.ssh/id_ed25519"
#   MYOWN_WGMAIL_SUBNET_PREFIX  first three octets of the tunnel subnet,
#                             default "10.100.1" (server = .1, peers = .2+)
#                             — deliberately different from the admin VPN's
#                             10.100.0.0/24
#   MYOWN_WGMAIL_PORT         UDP listen port, default 51821 (admin VPN
#                             uses 51820 — kept distinct)
#   MYOWN_WGMAIL_IFACE        interface name, default "wg-mail0"
#   MYOWN_WGMAIL_PEER_NAME    name for the peer this run creates; default
#                             "dev-machine" on first bootstrap, REQUIRED
#                             (no default) on later runs to avoid clobbering
#
# First run (no config on the VPS): restores it from myown-backup/host-config
# if the cluster has a copy (VPS rebuilt), otherwise generates the server
# identity + one peer. Later runs: add a new peer without touching the
# server's identity or already-issued peers.

set -euo pipefail

VPS_HOST="${MYOWN_WGMAIL_VPS_HOST:?Définissez MYOWN_WGMAIL_VPS_HOST (utilisateur@hôte du VPS).}"
VPS_SSH_KEY="${MYOWN_WGMAIL_VPS_SSH_KEY:-$HOME/.ssh/id_ed25519}"
read -r -a K <<<"${KUBECTL:-kubectl}"
SUBNET="${MYOWN_WGMAIL_SUBNET_PREFIX:-10.100.1}"
PORT="${MYOWN_WGMAIL_PORT:-51821}"
IFACE="${MYOWN_WGMAIL_IFACE:-wg-mail0}"

step() { echo -e "\n\033[1;34m==> $1\033[0m"; }

step "Vérification des outils requis"
command -v wg >/dev/null || { echo "Manquant : wireguard-tools (pour générer les clés localement)."; exit 1; }

VPS_ENDPOINT="${VPS_HOST#*@}:${PORT}"

WORKDIR="$(mktemp -d)"
trap 'rm -rf "$WORKDIR"' EXIT
umask 077

vps() { ssh -i "$VPS_SSH_KEY" "$VPS_HOST" "$@"; }
LIVE="$(vps "sudo cat /etc/wireguard/$IFACE.conf 2>/dev/null" || true)"
if [ -z "$LIVE" ]; then
  # VPS reconstruit : sa configuration revient de la copie du cluster, s'il en a une.
  LIVE="$("${K[@]}" get secret host-config -n myown-backup -o jsonpath="{.data.vps--$IFACE\.conf}" 2>/dev/null | base64 -d || true)"
  [ -n "$LIVE" ] && echo "Configuration du VPS absente : reprise depuis myown-backup/host-config."
fi

if [ -z "$LIVE" ]; then
  step "Amorçage : première configuration du serveur (sur le VPS)"
  PEER_NAME="${MYOWN_WGMAIL_PEER_NAME:-dev-machine}"
  SERVER_PRIV="$(wg genkey)"
  SERVER_PUB="$(echo "$SERVER_PRIV" | wg pubkey)"
  PEER_PRIV="$(wg genkey)"
  PEER_PUB="$(echo "$PEER_PRIV" | wg pubkey)"
  # PresharedKey : couche symétrique en plus de l'échange Curve25519, qui
  # garde le trafic enregistré aujourd'hui illisible par un futur ordinateur
  # quantique (audit de sécurité du 2026-12-14). Une par pair.
  PEER_PSK="$(wg genpsk)"
  SERVER_IP="${SUBNET}.1"
  PEER_IP="${SUBNET}.2"

  cat > "$WORKDIR/$IFACE.conf" <<EOF
[Interface]
PrivateKey = $SERVER_PRIV
Address = ${SERVER_IP}/24
ListenPort = $PORT

[Peer]
# $PEER_NAME
PublicKey = $PEER_PUB
PresharedKey = $PEER_PSK
AllowedIPs = ${PEER_IP}/32
EOF
else
  step "Ajout d'un pair à la configuration existante"
  PEER_NAME="${MYOWN_WGMAIL_PEER_NAME:?Définissez MYOWN_WGMAIL_PEER_NAME pour identifier ce nouveau pair.}"
  DECRYPTED="$LIVE"
  SERVER_PRIV="$(echo "$DECRYPTED" | awk -F' = ' '/^PrivateKey/{print $2; exit}')"
  SERVER_PUB="$(echo "$SERVER_PRIV" | wg pubkey)"
  LAST_OCTET="$(echo "$DECRYPTED" | grep -oP "AllowedIPs = ${SUBNET//./\\.}\.\K[0-9]+" | sort -n | tail -1)"
  PEER_IP="${SUBNET}.$((LAST_OCTET + 1))"
  PEER_PRIV="$(wg genkey)"
  PEER_PUB="$(echo "$PEER_PRIV" | wg pubkey)"
  PEER_PSK="$(wg genpsk)"

  {
    echo "$DECRYPTED"
    echo ""
    echo "[Peer]"
    echo "# $PEER_NAME"
    echo "PublicKey = $PEER_PUB"
    echo "PresharedKey = $PEER_PSK"
    echo "AllowedIPs = ${PEER_IP}/32"
  } > "$WORKDIR/$IFACE.conf"
fi

step "Application sur le VPS (via SSH, sudo sans mot de passe)"
scp -i "$VPS_SSH_KEY" "$WORKDIR/$IFACE.conf" "$VPS_HOST:/tmp/$IFACE.conf"
ssh -i "$VPS_SSH_KEY" "$VPS_HOST" "
  set -e
  which wg >/dev/null || (sudo apt-get update -qq && sudo apt-get install -y -qq wireguard-tools)
  sudo install -d -m 700 /etc/wireguard
  sudo cp /tmp/$IFACE.conf /etc/wireguard/$IFACE.conf
  sudo chmod 600 /etc/wireguard/$IFACE.conf
  shred -u /tmp/$IFACE.conf
  if systemctl is-active --quiet wg-quick@$IFACE; then
    sudo bash -c 'wg syncconf $IFACE <(wg-quick strip $IFACE)'
  else
    sudo systemctl enable --now wg-quick@$IFACE
  fi
  sudo ufw allow $PORT/udp
  sudo wg show $IFACE
"

step "Copie de la configuration du VPS dans la sauvegarde des secrets"
if "${K[@]}" get namespace myown-backup >/dev/null 2>&1; then
  B64="$(base64 -w0 "$WORKDIR/$IFACE.conf")"
  if "${K[@]}" get secret host-config -n myown-backup >/dev/null 2>&1; then
    printf '{"data":{"vps--%s.conf":"%s"}}' "$IFACE" "$B64" | "${K[@]}" patch secret host-config -n myown-backup --type merge --patch-file /dev/stdin >/dev/null
  else
    "${K[@]}" create secret generic host-config -n myown-backup --from-file="vps--$IFACE.conf=$WORKDIR/$IFACE.conf" >/dev/null
    "${K[@]}" label secret host-config -n myown-backup myown/generated=true >/dev/null
  fi
  unset B64
  echo "myown-backup/host-config à jour (vps--$IFACE.conf)."
else
  echo "Cluster injoignable (KUBECTL) : copie non faite. Plus tard, sur le serveur :"
  echo "  sudo MYOWN_WGMAIL_VPS_HOST=$VPS_HOST MYOWN_WGMAIL_VPS_SSH_KEY=<chemin complet> scripts/host-config-backup.sh sauver"
fi

CLIENT_CONF="$HOME/myown-wireguard-mail-${PEER_NAME}.conf"
cat > "$CLIENT_CONF" <<EOF
[Interface]
PrivateKey = $PEER_PRIV
Address = ${PEER_IP}/32

[Peer]
PublicKey = $SERVER_PUB
PresharedKey = $PEER_PSK
Endpoint = $VPS_ENDPOINT
AllowedIPs = ${SUBNET}.0/24
PersistentKeepalive = 25
EOF
chmod 600 "$CLIENT_CONF"

step "Terminé côté serveur"
echo "Config cliente pour '$PEER_NAME' écrite hors dépôt : $CLIENT_CONF"
echo "  - Jamais commitée (cf. wireguard-mail-relay/README.md) ; une fois installée, la copier dans la"
echo "    sauvegarde : sudo scripts/host-config-backup.sh sauver (sur la machine '$PEER_NAME')."
echo ""
echo "Reste à appliquer toi-même (sudo interactif requis) sur la machine '$PEER_NAME' :"
echo "  sudo install -d -m 700 /etc/wireguard"
echo "  sudo cp $CLIENT_CONF /etc/wireguard/$IFACE.conf"
echo "  sudo chmod 600 /etc/wireguard/$IFACE.conf"
echo "  sudo systemctl enable --now wg-quick@$IFACE"
echo "  sudo wg show $IFACE"
