#!/usr/bin/env bash
# Installs and configures Postfix on the VPS façade as a dumb relay for
# the installation's domain: accepts mail on the public :25, forwards it
# straight to Mailu through the WireGuard mail-relay tunnel
# (wireguard-mail-relay/) via a transport map generated here. No DKIM
# signing here — Rspamd already signs on the Mailu side, this VPS only
# relays bytes.
#
# Like scripts/wireguard-mail-relay-setup.sh, it applies everything on the
# VPS remotely over SSH (an account with passwordless sudo there).
# Idempotent: safe to re-run.
#
# Env vars:
#   MYOWN_PFVPS_VPS_HOST     ssh user@host of the VPS (required)
#   MYOWN_PFVPS_VPS_SSH_KEY  default "$HOME/.ssh/id_ed25519"
#   MYOWN_PFVPS_HOME_IP      tunnel address of the home server running Mailu
#                             (required, e.g. 10.100.1.2 — the client config
#                             written by wireguard-mail-relay-setup.sh)
#   MYOWN_PFVPS_RELAY_DOMAIN mail domain; default: the `root` Application's
#                             `domain` value, read through $KUBECTL
#   MYOWN_PFVPS_MAILNAME     the relay's own hostname (myhostname), default
#                             "mail.<domain>" — matches the MX record,
#                             deliberately distinct from mailu.<domain>
#                             (webmail/admin at home)
#   MYOWN_PFVPS_TUNNEL_SUBNET default "10.100.1.0/24" — added to
#                             mynetworks so Mailu's outbound mail relays
#                             through here without SMTP AUTH (the tunnel
#                             itself is the authentication)

set -euo pipefail

VPS_HOST="${MYOWN_PFVPS_VPS_HOST:?Définissez MYOWN_PFVPS_VPS_HOST (utilisateur@hôte du VPS).}"
VPS_SSH_KEY="${MYOWN_PFVPS_VPS_SSH_KEY:-$HOME/.ssh/id_ed25519}"
HOME_IP="${MYOWN_PFVPS_HOME_IP:?Définissez MYOWN_PFVPS_HOME_IP (adresse du serveur Mailu dans le tunnel, ex. 10.100.1.2).}"
read -r -a K <<<"${KUBECTL:-kubectl}"
RELAY_DOMAIN="${MYOWN_PFVPS_RELAY_DOMAIN:-$("${K[@]}" get application root -n argocd -o jsonpath='{.spec.source.helm.valuesObject.domain}' 2>/dev/null || true)}"
[ -n "$RELAY_DOMAIN" ] || { echo "Domaine introuvable : définissez MYOWN_PFVPS_RELAY_DOMAIN." >&2; exit 1; }
MAILNAME="${MYOWN_PFVPS_MAILNAME:-mail.$RELAY_DOMAIN}"
TUNNEL_SUBNET="${MYOWN_PFVPS_TUNNEL_SUBNET:-10.100.1.0/24}"

step() { echo -e "\n\033[1;34m==> $1\033[0m"; }

# Table de transport : le domaine part directement vers Mailu par le tunnel,
# sans résolution MX (crochets autour de l'hôte). Générée ici, jamais versionnée.
TRANSPORT_FILE="$(mktemp)"
trap 'rm -f "$TRANSPORT_FILE"' EXIT
printf '%s    smtp:[%s]:25\n' "$RELAY_DOMAIN" "$HOME_IP" >"$TRANSPORT_FILE"

step "Copie de la table de transport sur le VPS"
scp -i "$VPS_SSH_KEY" "$TRANSPORT_FILE" "$VPS_HOST:/tmp/postfix-transport"

step "Installation + configuration Postfix (via SSH, sudo sans mot de passe)"
ssh -i "$VPS_SSH_KEY" "$VPS_HOST" "
  set -e

  if ! dpkg -l postfix >/dev/null 2>&1; then
    echo 'postfix postfix/main_mailer_type select Internet Site' | sudo debconf-set-selections
    echo 'postfix postfix/mailname string ${MAILNAME}' | sudo debconf-set-selections
    sudo DEBIAN_FRONTEND=noninteractive apt-get update -qq
    sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq postfix
  else
    echo 'postfix déjà installé, on ne touche que la config.'
  fi

  sudo postconf -e \"myhostname = ${MAILNAME}\"
  sudo postconf -e \"mydestination = \\\$myhostname, localhost.\\\$mydomain, localhost\"
  sudo postconf -e \"relay_domains = ${RELAY_DOMAIN}\"
  sudo postconf -e \"transport_maps = hash:/etc/postfix/transport\"
  sudo postconf -e \"mynetworks = 127.0.0.0/8 [::1]/128 ${TUNNEL_SUBNET}\"
  sudo postconf -e \"inet_interfaces = all\"
  sudo postconf -e \"smtp_tls_security_level = may\"
  sudo postconf -e \"smtpd_tls_security_level = may\"
  # Real bug found via a live outbound test: this VPS has native IPv6
  # (OVH default), and Postfix's default address_preference let it pick
  # IPv6 to reach Gmail — but SPF/PTR here are deliberately IPv4-only
  # (matches this project's existing stance of deferring IPv6 as a
  # separate chantier, see notes-techniques.md). Gmail bounced with
  # \"SPF ... did not pass\" because it checked the IPv6 source against
  # an SPF record that only lists ip4:. Forcing IPv4 preference keeps
  # outbound consistent with what's actually authenticated, without
  # taking on a full IPv6 SPF/reverse-DNS setup now.
  sudo postconf -e \"smtp_address_preference = ipv4\"

  sudo cp /tmp/postfix-transport /etc/postfix/transport
  sudo postmap /etc/postfix/transport
  shred -u /tmp/postfix-transport

  sudo postfix check
  sudo systemctl reload postfix 2>/dev/null || sudo systemctl restart postfix
  sudo systemctl enable postfix >/dev/null

  sudo ufw allow 25/tcp >/dev/null
  sudo systemctl is-active postfix
  sudo postconf relay_domains transport_maps mynetworks myhostname mydestination
"

step "Terminé"
echo "Postfix actif sur le VPS, relay_domains=${RELAY_DOMAIN} -> transport vers ${HOME_IP}:25 via le tunnel."
echo "Prochaine étape : test interne (mail envoyé depuis le VPS vers une adresse @${RELAY_DOMAIN}, confirmé reçu côté Mailu), avant tout DNS public."
