#!/usr/bin/env bash
# Nœud ami : installation sur la machine qui garde la copie hors machine des
# sauvegardes d'une installation MyOwn (Raspberry Pi + disque chez un ami, ou
# toute machine Debian/Ubuntu). Pas de k3s, pas de nom de domaine : deux
# services seulement.
#
#   - WireGuard (wg-ami) : appelle le serveur MyOwn, qui ne peut rien ouvrir
#     ici d'autre que le port du rest-server ;
#   - rest-server Restic en append-only, écoutant sur l'adresse du tunnel :
#     le serveur peut ajouter des sauvegardes, jamais en effacer ni en
#     modifier. Les dépôts sont chiffrés par le serveur, illisibles ici.
#
# La configuration du tunnel vient du serveur (scripts/noeud-ami.sh brancher,
# fichier myown-noeud-ami.conf) ; ce script y ajoute le pare-feu.
#
# Usage (en root, sur le nœud ami, depuis un clone du dépôt MyOwn) :
#   sudo scripts/noeud-ami-installer.sh installer <myown-noeud-ami.conf> <dossier>
#   sudo scripts/noeud-ami-installer.sh etat
#   sudo scripts/noeud-ami-installer.sh adresse <hôte:port>
#
# adresse : change l'adresse du serveur MyOwn que le nœud ami appelle. Pour un
# nœud préparé à la maison (première copie par le réseau local, à l'IP locale
# du serveur) puis déplacé chez l'ami : <domaine du serveur>:51822.
#
# <dossier> : sur le disque des sauvegardes (monté de façon permanente, par
# exemple via /etc/fstab), prévoir au moins la taille des dépôts du serveur,
# plus leur croissance : rien n'est jamais effacé ici.
#
# Variables :
#   MYOWN_AMI_MAX_SIZE   taille maximale acceptée, en octets (défaut : aucune)

set -euo pipefail

IFACE=wg-ami
UNIT=myown-noeud-ami
USER_NAME=myown-ami
PORT=8000
CONF_DIR=/etc/myown-noeud-ami
# Version et empreintes figées ensemble (même principe que restic dans secrets-usb.sh).
REST_SERVER_VERSION=0.14.0
declare -A REST_SERVER_SHA256=(
  [amd64]=4c9c95bc079a0334e81fad379b19dc5c3353c71c2c88d652cafce2081c2b1c66
  [arm64]=cef139cbe8b27b16bda731d17f093b0aa466b8c60b136c12d78b6f2bff3daf22
)

die() { echo "ERREUR : $*" >&2; exit 1; }
step() { echo -e "\n\033[1;34m==> $1\033[0m"; }

[ "$(id -u)" = 0 ] || die "à lancer en root (sudo)."

install_rest_server() {
  local arch tmp
  case "$(uname -m)" in
    x86_64) arch=amd64 ;;
    aarch64|arm64) arch=arm64 ;;
    *) die "architecture $(uname -m) non prévue (Raspberry Pi : système 64 bits requis)" ;;
  esac
  if /usr/local/bin/rest-server --version 2>/dev/null | grep -q "rest-server $REST_SERVER_VERSION "; then
    echo "rest-server $REST_SERVER_VERSION déjà installé"
    return
  fi
  tmp="$(mktemp -d)"
  curl -fsSL -o "$tmp/rs.tar.gz" \
    "https://github.com/restic/rest-server/releases/download/v$REST_SERVER_VERSION/rest-server_${REST_SERVER_VERSION}_linux_$arch.tar.gz"
  echo "${REST_SERVER_SHA256[$arch]}  $tmp/rs.tar.gz" | sha256sum -c --quiet - \
    || die "empreinte de rest-server inattendue : téléchargement refusé"
  tar -xzf "$tmp/rs.tar.gz" -C "$tmp"
  install -m 755 "$tmp"/rest-server_*/rest-server /usr/local/bin/rest-server
  rm -rf "$tmp"
  echo "rest-server $REST_SERVER_VERSION installé"
}

cmd_installer() {
  local conf="${1:?usage : installer <myown-noeud-ami.conf> <dossier>}"
  local data="${2:?usage : installer <myown-noeud-ami.conf> <dossier>}"
  [ -f "$conf" ] || die "$conf introuvable"
  grep -q '^PrivateKey' "$conf" && grep -q '^Endpoint' "$conf" \
    || die "$conf n'est pas une configuration de nœud ami (scripts/noeud-ami.sh brancher)"
  local addr
  addr="$(awk -F' = ' '/^Address/{print $2; exit}' "$conf")"
  addr="${addr%/*}"
  [[ "$addr" =~ ^[0-9.]+$ ]] || die "adresse de tunnel illisible dans $conf"

  step "Paquets"
  apt-get update -qq
  DEBIAN_FRONTEND=noninteractive apt-get install -y -qq wireguard-tools iptables curl >/dev/null
  install_rest_server

  step "Dossier des sauvegardes : $data"
  id "$USER_NAME" >/dev/null 2>&1 || useradd --system --home-dir /nonexistent --shell /usr/sbin/nologin "$USER_NAME"
  install -d -m 700 -o "$USER_NAME" -g "$USER_NAME" "$data"
  df -h "$data" | tail -1

  step "Tunnel $IFACE (pare-feu : seul le port $PORT du rest-server est joignable)"
  install -d -m 700 /etc/wireguard
  umask 077
  # Insérées en tête, dans cet ordre final : port du rest-server refusé hors
  # du tunnel, accepté par le tunnel, toute autre connexion du tunnel refusée.
  {
    sed '/^\[Peer\]/,$d' "$conf"
    echo "PostUp = iptables -I INPUT -i %i -m conntrack --ctstate NEW -j DROP; iptables -I INPUT -i %i -p tcp --dport $PORT -j ACCEPT; iptables -I INPUT ! -i %i -p tcp --dport $PORT -j DROP; iptables -I FORWARD -i %i -j DROP"
    echo "PreDown = iptables -D INPUT -i %i -m conntrack --ctstate NEW -j DROP; iptables -D INPUT -i %i -p tcp --dport $PORT -j ACCEPT; iptables -D INPUT ! -i %i -p tcp --dport $PORT -j DROP; iptables -D FORWARD -i %i -j DROP"
    echo
    sed -n '/^\[Peer\]/,$p' "$conf"
  } >"/etc/wireguard/$IFACE.conf"
  chmod 600 "/etc/wireguard/$IFACE.conf"
  systemctl enable "wg-quick@$IFACE" >/dev/null 2>&1
  systemctl restart "wg-quick@$IFACE"

  step "Service $UNIT (rest-server append-only sur $addr:$PORT)"
  install -d -m 755 "$CONF_DIR"
  printf 'DATA=%s\nLISTEN=%s:%s\nMAX_SIZE=%s\n' "$data" "$addr" "$PORT" "${MYOWN_AMI_MAX_SIZE:-}" >"$CONF_DIR/env"
  chmod 644 "$CONF_DIR/env"
  cat >"/etc/systemd/system/$UNIT.service" <<EOF
[Unit]
Description=MyOwn — nœud ami (rest-server Restic append-only, tunnel $IFACE)
After=wg-quick@$IFACE.service
BindsTo=wg-quick@$IFACE.service

[Service]
EnvironmentFile=$CONF_DIR/env
# Sans authentification : seul le serveur MyOwn, au bout du tunnel, peut
# joindre cette adresse (pare-feu ci-dessus) ; append-only : il ne peut rien effacer.
ExecStart=/bin/sh -c 'exec /usr/local/bin/rest-server --path "\$DATA" --listen "\$LISTEN" --append-only --no-auth \${MAX_SIZE:+--max-size "\$MAX_SIZE"}'
User=$USER_NAME
Group=$USER_NAME
Restart=always
RestartSec=10
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=read-only
ReadWritePaths=$data
PrivateTmp=yes
PrivateDevices=yes

[Install]
WantedBy=multi-user.target
EOF
  systemctl daemon-reload
  systemctl enable "$UNIT" >/dev/null 2>&1
  systemctl restart "$UNIT"
  sleep 2
  systemctl is-active --quiet "$UNIT" || { journalctl -u "$UNIT" -n 20 --no-pager; die "$UNIT ne démarre pas"; }

  step "Terminé"
  echo "Supprimer maintenant $conf (il contient la clé privée du tunnel, désormais dans /etc/wireguard)."
  cmd_etat
}

cmd_etat() {
  local data hs
  echo "Tunnel :"
  if hs="$(wg show "$IFACE" latest-handshakes 2>/dev/null | awk '{print $2}')" && [ -n "$hs" ]; then
    if [ "$hs" -gt 0 ]; then
      echo "  serveur joint, dernière poignée de main il y a $(( $(date +%s) - hs )) s"
    else
      echo "  serveur jamais joint (adresse Endpoint, redirection UDP sur sa box ?)"
    fi
  else
    echo "  $IFACE absent"
  fi
  echo "Service : $(systemctl is-active "$UNIT" 2>/dev/null || true)"
  [ -f "$CONF_DIR/env" ] || return 0
  data="$(sed -n 's/^DATA=//p' "$CONF_DIR/env")"
  echo "Dépôts ($data) :"
  df -h "$data" | tail -1 | awk '{printf "  disque : %s utilisés, %s libres\n", $3, $4}'
  for d in "$data"/*/; do
    [ -f "$d/config" ] || continue
    printf '  %-16s %6s  dernier snapshot reçu : %s\n' "$(basename "$d")" "$(du -sh "$d" | cut -f1)" \
      "$(find "$d/snapshots" -type f -printf '%TY-%Tm-%Td %TH:%TM\n' 2>/dev/null | sort | tail -1)"
  done
}

cmd_adresse() {
  local ep="${1:?usage : adresse <hôte:port>}" conf="/etc/wireguard/$IFACE.conf"
  [[ "$ep" =~ ^[A-Za-z0-9.-]+:[0-9]+$ ]] || die "adresse attendue : hôte:port (ex. mondomaine.fr:51822)"
  [ -f "$conf" ] || die "$conf absent : installer d'abord"
  sed -i "s/^Endpoint = .*/Endpoint = $ep/" "$conf"
  systemctl restart "wg-quick@$IFACE" "$UNIT"
  echo "Le nœud ami appelle maintenant $ep."
  sleep 30
  cmd_etat
}

case "${1:-}" in
  adresse) shift; cmd_adresse "${1:-}" ;;
  installer) shift; cmd_installer "$@" ;;
  etat) cmd_etat ;;
  *) sed -n '2,31p' "$0" | sed 's/^# \{0,1\}//'; exit 1 ;;
esac
