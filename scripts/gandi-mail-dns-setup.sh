#!/usr/bin/env bash
# One-shot: creates the DNS records the VPS mail relay (mail-relay-vps/)
# needs — A for the MX hostname, MX itself, SPF, DKIM, DMARC — through
# Gandi's LiveDNS API (Gandi-specific: other providers by hand for now).
#
# Settings are parameters, nothing about one installation lives here:
#   MYOWN_DOMAIN        domain (default: the `root` Application's `domain`)
#   MYOWN_VPS_IP        public IPv4 of the VPS (required)
#   MYOWN_DKIM_PUBKEY   DKIM public key, the base64 `p=` value printed by
#                       scripts/mailu-dkim-setup.py (required)
# The Gandi token is the cluster's own DNS-provider credential
# (kube-system/dns-provider-credentials, GANDIV5_PERSONAL_ACCESS_TOKEN),
# read through $KUBECTL and never displayed. Overwrites the domain's MX/SPF
# records: make sure no other mailbox service uses this domain.
#
# Idempotent: Gandi's LiveDNS PUT replaces a record's value set, safe to
# re-run.

set -euo pipefail

read -r -a K <<<"${KUBECTL:-kubectl}"
DOMAIN="${MYOWN_DOMAIN:-$("${K[@]}" get application root -n argocd -o jsonpath='{.spec.source.helm.valuesObject.domain}')}"
[ -n "$DOMAIN" ] || { echo "Domaine introuvable : définissez MYOWN_DOMAIN." >&2; exit 1; }
VPS_IP="${MYOWN_VPS_IP:?Définissez MYOWN_VPS_IP (IPv4 publique du VPS).}"
DKIM_PUBKEY="${MYOWN_DKIM_PUBKEY:?Définissez MYOWN_DKIM_PUBKEY (valeur p= donnée par scripts/mailu-dkim-setup.py).}"
DMARC_RUA="admin@${DOMAIN}"

step() { echo -e "\n\033[1;34m==> $1\033[0m"; }

step "Jeton Gandi lu dans le cluster (jamais affiché)"
TOKEN="$("${K[@]}" get secret dns-provider-credentials -n kube-system -o jsonpath='{.data.GANDIV5_PERSONAL_ACCESS_TOKEN}' | base64 -d)"
[ -n "$TOKEN" ] || { echo "GANDIV5_PERSONAL_ACCESS_TOKEN absent de kube-system/dns-provider-credentials (fournisseur DNS autre que Gandi ?)." >&2; exit 1; }

put_record() {
  local name="$1" type="$2" value="$3" ttl="${4:-3600}"
  curl -sf -X PUT \
    -H "Authorization: Bearer ${TOKEN}" \
    -H "Content-Type: application/json" \
    -d "{\"rrset_values\":[\"${value}\"],\"rrset_ttl\":${ttl}}" \
    "https://api.gandi.net/v5/livedns/domains/${DOMAIN}/records/${name}/${type}"
  echo "OK: ${type} ${name}.${DOMAIN} -> ${value}"
}

step "A mail.${DOMAIN} -> ${VPS_IP}"
put_record "mail" "A" "${VPS_IP}" 300

step "MX ${DOMAIN} -> 10 mail.${DOMAIN}."
put_record "@" "MX" "10 mail.${DOMAIN}." 3600

step "TXT SPF ${DOMAIN}"
put_record "@" "TXT" "v=spf1 ip4:${VPS_IP} ~all" 3600

step "TXT DKIM dkim._domainkey.${DOMAIN}"
put_record "dkim._domainkey" "TXT" "v=DKIM1; k=rsa; p=${DKIM_PUBKEY}" 3600

step "TXT DMARC _dmarc.${DOMAIN}"
put_record "_dmarc" "TXT" "v=DMARC1; p=none; rua=mailto:${DMARC_RUA}; fo=1" 3600

step "Terminé"
echo "Vérifie la propagation avec : dig +short MX ${DOMAIN} ; dig +short TXT ${DOMAIN} ; dig +short TXT dkim._domainkey.${DOMAIN} ; dig +short TXT _dmarc.${DOMAIN}"
