#!/usr/bin/env bash
# Où en sont les certificats : ceux que Traefik détient, ceux publiés pour Mailu
# et LiveKit, et (avec un domaine) ceux réellement servis. Lecture seule : seule la
# partie publique des certificats est lue, jamais une clé. Code de sortie 1 si l'un
# est périmé ou expire dans moins de 14 jours.
#
# Usage : scripts/certs-status.sh [domaine]
#   KUBECTL="kubectl --context <contexte>"                    autre cluster
#   KUBECTL="ssh <hôte> sudo k3s kubectl"                     serveur distant
# Demande openssl et jq sur la machine qui lance le script.
set -u
KUBECTL="${KUBECTL:-kubectl}"
DOMAIN="${1:-}"
WARN_DAYS=14
status=0

line() { # étiquette, date de fin (format openssl), détail
  local end_s days mark="ok"
  if [ -z "$2" ]; then printf '  %-46s illisible\n' "$1"; status=1; return; fi
  end_s=$(date -d "$2" +%s); days=$(( (end_s - $(date +%s)) / 86400 ))
  if [ "$days" -lt 0 ]; then mark="PÉRIMÉ"; status=1
  elif [ "$days" -lt "$WARN_DAYS" ]; then mark="BIENTÔT"; status=1; fi
  printf '  %-46s %5s jours  %-8s %s\n' "$1" "$days" "$mark" "${3:-}"
}
enddate() { openssl x509 -noout -enddate 2>/dev/null | cut -d= -f2; }

echo "Traefik (acme.json) :"
acme=$(eval "$KUBECTL -n kube-system exec deploy/traefik -c traefik -- cat /data/acme.json" 2>/dev/null)
if [ -z "$acme" ]; then echo "  acme.json illisible"; status=1; else
  printf '%s' "$acme" | jq -r '.[]?.Certificates[]? | [.domain.main, ((.domain.sans // [])|join(",")), .certificate] | join("|||")' |
  while IFS= read -r l; do
    main="${l%%|||*}"; rest="${l#*|||}"; sans="${rest%%|||*}"; cert="${rest#*|||}"
    pem=$(printf '%s' "$cert" | base64 -d)
    line "$main${sans:+ + $sans}" "$(printf '%s' "$pem" | enddate)"
    [ $? -eq 0 ] || true
  done
  # le sous-shell du while ne propage pas `status` : on le recalcule
  printf '%s' "$acme" | jq -r '.[]?.Certificates[]? | .certificate' | while read -r cert; do
    end=$(printf '%s' "$cert" | base64 -d | enddate); [ -n "$end" ] || exit 1
    [ $(( ($(date -d "$end" +%s) - $(date +%s)) / 86400 )) -ge $WARN_DAYS ] || exit 1
  done || status=1
fi

echo "Secrets publiés :"
for ns_name in "mailu mailu-certificates" "livekit livekit-turn-tls"; do
  set -- $ns_name
  crt=$(eval "$KUBECTL -n $1 get secret $2 -o json" 2>/dev/null | jq -r '.data["tls.crt"] // empty' | base64 -d 2>/dev/null)
  if [ -z "$crt" ]; then echo "  $1/$2: absent (service non installé ?)"; continue; fi
  end=$(printf '%s' "$crt" | enddate)
  line "$1/$2" "$end"
  [ -n "$end" ] && [ $(( ($(date -d "$end" +%s) - $(date +%s)) / 86400 )) -ge $WARN_DAYS ] || status=1
done

if [ -n "$DOMAIN" ]; then
  echo "Servis maintenant :"
  for target in "443:authentik.$DOMAIN" "993:mailu.$DOMAIN"; do
    port="${target%%:*}"; host="${target#*:}"
    end=$(echo | timeout 10 openssl s_client -connect "$host:$port" -servername "$host" 2>/dev/null | enddate)
    line "$host:$port" "$end"
    [ -n "$end" ] && [ $(( ($(date -d "$end" +%s) - $(date +%s)) / 86400 )) -ge $WARN_DAYS ] || status=1
  done
fi
exit $status
