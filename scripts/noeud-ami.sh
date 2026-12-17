#!/usr/bin/env bash
# Nœud ami : copie hors machine des sauvegardes Restic, côté serveur MyOwn.
#
# Le nœud ami est une petite machine chez quelqu'un d'autre (Raspberry Pi +
# disque), installée par scripts/noeud-ami-installer.sh. Il appelle ce serveur
# par un tunnel WireGuard dédié (wg-ami) et n'expose qu'un rest-server Restic
# en append-only sur son adresse de tunnel. Chaque nuit, les CronJobs de
# gitops/manifests/noeud-ami y copient les dépôts Restic des services, déjà
# chiffrés. Pas de nom de domaine côté ami : c'est lui qui joint ce serveur,
# à l'adresse de son domaine (tenue à jour par le DynDNS) ou à son IP locale.
#
# Isolation dans les deux sens :
#   - ce serveur n'accepte aucune connexion ouverte depuis le tunnel (règles
#     posées par wg-quick) : le nœud ami ne peut joindre aucun service ici ;
#   - le nœud ami n'accepte depuis le tunnel que le port du rest-server, en
#     append-only : un serveur compromis ne peut ni effacer ni lire ses copies
#     (elles sont chiffrées avec les mots de passe des Secrets d'ici).
#
# Usage (sur le serveur, en root) :
#   sudo scripts/noeud-ami.sh brancher            tunnel + activation de la copie
#   sudo scripts/noeud-ami.sh copier [service]    copie immédiate (tous par défaut)
#   sudo scripts/noeud-ami.sh etat                dernière copie de chaque dépôt
#   sudo scripts/noeud-ami.sh rapatrier <service> nœud ami → dépôt local (reprise)
#
# brancher est idempotent, et c'est aussi l'étape de reprise : la
# configuration du tunnel revient de la sauvegarde des secrets
# (myown-backup/host-config), jamais régénérée si elle existe. Il n'écrit la
# configuration du nœud ami qu'à la création du tunnel, ou avec
# MYOWN_AMI_RENOUVELER=1 (nouveau nœud ami : l'ancien ne peut plus se connecter).
#
# Variables :
#   MYOWN_AMI_ENDPOINT     hôte:port que le nœud ami appelle. Défaut :
#                          <domaine>:51822 (redirection UDP 51822 sur la box).
#                          Nœud ami sur le même réseau local : <IP locale>:51822
#                          (la box ne renvoie pas l'UDP vers l'intérieur).
#   MYOWN_AMI_PORT         port UDP d'écoute, défaut 51822
#   MYOWN_AMI_RENOUVELER   1 : nouvelles clés pour le nœud ami
#   KUBECTL                défaut « k3s kubectl »

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
read -r -a KUBECTL <<<"${KUBECTL:-k3s kubectl}"
IFACE=wg-ami
SUBNET=10.100.2
PORT="${MYOWN_AMI_PORT:-51822}"
LIVE_CONF="/etc/wireguard/$IFACE.conf"
URL="rest:http://$SUBNET.2:8000"

die() { echo "ERREUR : $*" >&2; exit 1; }
step() { echo -e "\n\033[1;34m==> $1\033[0m"; }
k() { "${KUBECTL[@]}" "$@"; }

[ "$(id -u)" = 0 ] || die "à lancer en root (sudo)."

# Nom de service → namespace du CronJob de copie (rendu par ArgoCD).
copy_ns() {
  k get cronjob -A -l "myown/noeud-ami=$1" -o jsonpath='{.items[*].metadata.namespace}' 2>/dev/null || true
}

# Attend la fin d'un Job : 0 s'il a réussi, 1 s'il a échoué (après ses essais).
wait_job() {
  local ns="$1" job="$2" st
  while :; do
    st="$(k get job "$job" -n "$ns" -o jsonpath='{.status.succeeded}/{.status.conditions[?(@.type=="Failed")].status}')"
    case "$st" in 1/*) return 0;; */True) return 1;; esac
    sleep 10
  done
}

cmd_brancher() {
  local domain endpoint client_conf owner
  domain="$(k get application root -n argocd -o jsonpath='{.spec.source.helm.valuesObject.domain}')"
  [ -n "$domain" ] || die "domaine introuvable dans root : installation MyOwn absente ?"
  endpoint="${MYOWN_AMI_ENDPOINT:-$domain:$PORT}"

  step "Outils"
  command -v wg >/dev/null || { apt-get update -qq && DEBIAN_FRONTEND=noninteractive apt-get install -y -qq wireguard-tools >/dev/null; }
  command -v iptables >/dev/null || DEBIAN_FRONTEND=noninteractive apt-get install -y -qq iptables >/dev/null

  if [ ! -f "$LIVE_CONF" ] && k get secret host-config -n myown-backup \
      -o jsonpath="{.data.$IFACE\.conf}" 2>/dev/null | grep -q .; then
    step "Reprise : tunnel restauré depuis la sauvegarde (myown-backup/host-config)"
    bash "$REPO_ROOT/scripts/host-config-backup.sh" restaurer
  fi

  local new=0 server_priv peer_priv="" peer_pub peer_psk=""
  if [ ! -f "$LIVE_CONF" ] || [ "${MYOWN_AMI_RENOUVELER:-0}" = 1 ]; then
    step "Tunnel $IFACE : nouvelles clés"
    new=1
    if [ -f "$LIVE_CONF" ]; then
      server_priv="$(awk -F' = ' '/^PrivateKey/{print $2; exit}' "$LIVE_CONF")"
    else
      server_priv="$(wg genkey)"
    fi
    peer_priv="$(wg genkey)"
    peer_pub="$(wg pubkey <<<"$peer_priv")"
    # Couche symétrique en plus de Curve25519 : la copie qui transite reste
    # illisible pour un futur ordinateur quantique (audit du 2026-12-14).
    peer_psk="$(wg genpsk)"
    umask 077
    install -d -m 700 /etc/wireguard
    # Le nœud ami ne peut rien ouvrir vers ce serveur : seules passent les
    # réponses aux connexions ouvertes d'ici (INPUT pour l'hôte, FORWARD pour
    # les pods et les services exposés par k3s).
    cat >"$LIVE_CONF.new" <<EOF
# Tunnel du nœud ami (scripts/noeud-ami.sh) — copie hors machine des sauvegardes.
[Interface]
PrivateKey = $server_priv
Address = $SUBNET.1/24
ListenPort = $PORT
PostUp = iptables -I INPUT -i %i -m conntrack --ctstate NEW -j DROP; iptables -I FORWARD -i %i -m conntrack --ctstate NEW -j DROP
PreDown = iptables -D INPUT -i %i -m conntrack --ctstate NEW -j DROP; iptables -D FORWARD -i %i -m conntrack --ctstate NEW -j DROP

[Peer]
# noeud-ami
PublicKey = $peer_pub
PresharedKey = $peer_psk
AllowedIPs = $SUBNET.2/32
EOF
    mv "$LIVE_CONF.new" "$LIVE_CONF"
    chmod 600 "$LIVE_CONF"
  else
    step "Tunnel $IFACE déjà configuré (MYOWN_AMI_RENOUVELER=1 pour un nouveau nœud ami)"
  fi

  if systemctl is-active --quiet "wg-quick@$IFACE"; then
    # Nouvelles clés : redémarrage complet, les règles PostUp sont relues.
    if [ "$new" = 1 ]; then systemctl restart "wg-quick@$IFACE"; fi
  else
    systemctl enable --now "wg-quick@$IFACE"
  fi
  wg show "$IFACE" | sed -n '1,4p'

  step "Copie dans la sauvegarde des secrets (myown-backup/host-config)"
  bash "$REPO_ROOT/scripts/host-config-backup.sh" sauver

  step "Activation de la copie nocturne (valeur noeudAmi.url de root)"
  k patch application root -n argocd --type merge \
    -p "{\"spec\":{\"source\":{\"helm\":{\"valuesObject\":{\"noeudAmi\":{\"url\":\"$URL\"}}}}}}" >/dev/null
  # svc_sync_root (scripts/lib/services.sh) appelle `kubectl`.
  kubectl() { k "$@"; }
  # shellcheck source=lib/services.sh
  source "$REPO_ROOT/scripts/lib/services.sh"
  svc_sync_root

  if [ "$new" = 1 ]; then
    owner="${SUDO_USER:-root}"
    client_conf="$(getent passwd "$owner" | cut -d: -f6)/myown-noeud-ami.conf"
    cat >"$client_conf" <<EOF
# Configuration du nœud ami de $domain — à copier sur le nœud ami, puis à supprimer d'ici.
[Interface]
PrivateKey = $peer_priv
Address = $SUBNET.2/24

[Peer]
PublicKey = $(wg pubkey <<<"$server_priv")
PresharedKey = $peer_psk
Endpoint = $endpoint
AllowedIPs = $SUBNET.1/32
PersistentKeepalive = 25
EOF
    chown "$owner" "$client_conf"
    chmod 600 "$client_conf"
    step "Terminé"
    echo "Configuration du nœud ami : $client_conf (contient sa clé privée)."
    echo "  1. La copier sur le nœud ami (scp), puis la supprimer d'ici."
    echo "  2. Sur le nœud ami : sudo scripts/noeud-ami-installer.sh installer <ce fichier> <dossier du disque>"
    echo "  3. Ici : sudo scripts/noeud-ami.sh copier, puis etat."
    case "$endpoint" in
      "$domain":*) echo "Box : rediriger le port $PORT/udp vers cette machine (nœud ami hors du réseau local).";;
    esac
  else
    step "Terminé"
    echo "Copie nocturne active. Nœud ami joint ? sudo wg show $IFACE (dernière poignée de main)."
  fi
}

# Lance un Job depuis chaque CronJob de copie (ou celui d'un service) et attend.
cmd_copier() {
  local filter="${1:-}" sel="myown/noeud-ami" rows ns cj job failed=0
  [ -n "$filter" ] && sel="myown/noeud-ami=$filter"
  rows="$(k get cronjob -A -l "$sel" -o jsonpath='{range .items[*]}{.metadata.namespace} {.metadata.name}{"\n"}{end}')"
  [ -n "$rows" ] || die "aucune copie configurée${filter:+ pour $filter} (brancher fait ? root synchronisé ?)"
  while read -r ns cj; do
    job="${cj:0:40}-$(date +%s)"
    k create job -n "$ns" "$job" --from="cronjob/$cj" >/dev/null
    echo "$ns/$cj : copie lancée ($job)"
    if wait_job "$ns" "$job"; then
      echo "  terminée — $(k logs -n "$ns" "job/$job" --tail=1)"
    else
      failed=1
      echo "  ÉCHEC — journaux : ${KUBECTL[*]} logs -n $ns job/$job" >&2
      k logs -n "$ns" "job/$job" --tail=5 >&2 || true
    fi
  done <<<"$rows"
  return "$failed"
}

cmd_etat() {
  echo "Tunnel :"
  if wg show "$IFACE" >/dev/null 2>&1; then
    local hs
    hs="$(wg show "$IFACE" latest-handshakes | awk '{print $2}')"
    if [ "${hs:-0}" -gt 0 ]; then
      echo "  dernière poignée de main il y a $(( $(date +%s) - hs )) s"
    else
      echo "  jamais joint par le nœud ami"
    fi
  else
    echo "  $IFACE absent (brancher pas fait)"
  fi
  echo "Dernières copies :"
  k get cronjob -A -l myown/noeud-ami \
    -o jsonpath='{range .items[*]}{.metadata.labels.myown/noeud-ami}{"\t"}{.status.lastSuccessfulTime}{"\t"}{.status.lastScheduleTime}{"\n"}{end}' |
    awk -F'\t' '{printf "  %-16s réussie : %-22s dernier lancement : %s\n", $1, ($2==""?"jamais":$2), ($3==""?"jamais":$3)}'
  local failed
  failed="$(k get job -A -l myown/noeud-ami -o jsonpath='{range .items[?(@.status.failed)]}{.metadata.namespace}/{.metadata.name}{"\n"}{end}')"
  if [ -n "$failed" ]; then
    echo "Jobs en échec (encore listés) :"
    sed 's/^/  /' <<<"$failed"
  fi
}

# Reprise : recopie le dépôt d'un service du nœud ami vers son dépôt local
# (PVC <service>-restic-repo), créé s'il n'existe pas. La restauration des
# données elle-même se fait ensuite depuis ce dépôt local, comme d'habitude
# (manuel-admin.md, « Reprise après perte du serveur »).
cmd_rapatrier() {
  local svc="${1:?usage : rapatrier <service>}" ns cj pod
  ns="$(copy_ns "$svc")"
  [ -n "$ns" ] || die "pas de copie configurée pour $svc (brancher fait ? root synchronisé ?)"
  cj="$svc-noeud-ami"
  pod="$svc-rapatrier-$(date +%s)"
  # Même pod que la copie nocturne (dépôt, Secret, PVC), sens inversé.
  k get cronjob "$cj" -n "$ns" -o json | python3 -c '
import json, sys
cj = json.load(sys.stdin)
pod = cj["spec"]["jobTemplate"]["spec"]["template"]
pod["metadata"] = {"name": sys.argv[1], "labels": {"myown/noeud-ami-rapatrier": sys.argv[2]}}
c = pod["spec"]["containers"][0]
env = {e["name"]: e for e in c["env"]}
remote = env["RESTIC_REPOSITORY"]["value"]
env["RESTIC_REPOSITORY"]["value"] = "/repo"
env["RESTIC_FROM_REPOSITORY"]["value"] = remote
c["command"] = ["sh", "-c", """set -eu
# Même mot de passe des deux côtés (celui du Secret du service).
restic -r "$RESTIC_FROM_REPOSITORY" cat config >/dev/null \
  || { echo "dépôt introuvable sur le nœud ami"; exit 1; }
[ -f /repo/config ] || restic init --copy-chunker-params
restic copy
restic check
restic snapshots --compact"""]
json.dump({"apiVersion": "v1", "kind": "Pod", **pod}, sys.stdout)
' "$pod" "$svc" | k apply -n "$ns" -f - >/dev/null
  echo "$ns/$pod : rapatriement de $svc depuis le nœud ami..."
  local phase=""
  for _ in $(seq 1 4320); do
    phase="$(k get pod "$pod" -n "$ns" -o jsonpath='{.status.phase}')"
    case "$phase" in Succeeded|Failed) break;; esac
    sleep 5
  done
  k logs -n "$ns" "$pod" | tail -n 15
  [ "$phase" = Succeeded ] || die "rapatriement de $svc : $phase (pod $ns/$pod conservé pour diagnostic)"
  k delete pod -n "$ns" "$pod" >/dev/null
  echo "Dépôt local de $svc à jour depuis le nœud ami : restaurer ensuite ses données depuis /repo."
}

case "${1:-}" in
  brancher) cmd_brancher ;;
  copier) shift; cmd_copier "${1:-}" ;;
  etat) cmd_etat ;;
  rapatrier) shift; cmd_rapatrier "${1:-}" ;;
  *) sed -n '2,40p' "$0" | sed 's/^# \{0,1\}//'; exit 1 ;;
esac
