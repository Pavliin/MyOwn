#!/usr/bin/env bash
# Installeur MyOwn — automatise docs/manuel-installation.md. À lancer depuis
# un dépôt déjà cloné (section 1 du manuel = juste `git clone`).
#
# Deux cibles :
#   - k3s (défaut) : vraie installation, k3s bare-metal mono-nœud sur la
#     machine qui lance le script (section 14 du manuel). Ubuntu installé
#     au préalable avec son propre installeur — pas d'ISO maison
#     (docs/installation-utilisateur.md).
#   - k3d : cluster de dev conteneurisé dans Docker (sections 2-11).
#
# Choix des services : seul le socle (Authentik, Vaultwarden) est imposé ;
# le reste se coche dans une liste. RELANCER le script permet à tout moment
# d'ajouter un service ou d'en arrêter un (ses données sont conservées) —
# toutes les étapes sont rejouables sans effet de bord. Catalogue, dépendances
# et mécanique : scripts/lib/services.sh.
#
# Variables d'environnement :
#   MYOWN_TARGET            k3s (défaut) | k3d
#   MYOWN_DOMAIN            domaine de l'installation (obligatoire sur une
#                           installation neuve ; une relance reprend celui
#                           déjà configuré)
#   MYOWN_ADMIN_SOURCE_RANGES  plages autorisées à joindre les outils d'admin,
#                           séparées par des virgules (défaut : réseau local +
#                           VPN d'admin + pods ; une relance garde la valeur)
#   MYOWN_SERVICES          sélection sans question : « nextcloud,immich » ou
#                           « all », ou « none » pour le socle seul (le socle
#                           est toujours ajouté)
#   MYOWN_ASSUME_YES        1 pour confirmer sans question l'arrêt de services
#   MYOWN_REVISION          révision suivie par root (branche ou tag de release).
#                           Défaut : master sur une installation neuve ; sur une
#                           relance, la révision déjà suivie est conservée.
#   MYOWN_EXPOSURE          niveau réseau : `lan` (B, défaut — vrais certificats,
#                           rien d'ouvert vers internet) ou `internet` (C — B +
#                           DynDNS et redirections de ports). Une relance garde le
#                           niveau en place ; le changer (B ↔ C) est pris en charge.
#                           Une machine de test doit avoir son propre domaine ou
#                           sous-domaine : en C, le DynDNS le repointe sur elle.
#   MYOWN_DNS_PROVIDER      code lego du fournisseur DNS (une relance garde
#                           celui déjà configuré)
#   MYOWN_ACME_EMAIL        e-mail du compte Let's Encrypt (idem)
#   MYOWN_DNS_CREDENTIALS_FILE  fichier KEY=VALUE des variables qu'attend lego
#                           pour ce fournisseur (si kube-system/dns-provider-credentials
#                           n'existe pas encore)
#   MYOWN_DDNS_CREDENTIALS_FILE  fichier JSON des réglages ddns-updater propres
#                           au fournisseur, sans le domaine (si dyndns/dyndns-config
#                           n'existe pas encore)
#   MYOWN_DDNS_IPV6         1/0 : tenir aussi les enregistrements AAAA à jour
#                           (défaut : oui si la machine a une route IPv6 par défaut)
#   MYOWN_K3S_VERSION       version k3s d'une installation neuve (défaut : celle
#                           validée en production, ci-dessous)
#   MYOWN_ARGOCD_VERSION    version ArgoCD. Défaut : celle validée en production
#                           sur une installation neuve ; sur une relance, la
#                           version en place n'est JAMAIS changée sans cette
#                           variable (une mise à jour d'ArgoCD est un choix).
#   MYOWN_ADMIN_EMAIL       e-mail de l'admin : requis sur une installation neuve
#                           (compte de secours akadmin, puis compte nominatif de
#                           l'admin dans myown-admins) ; une relance reprend celui
#                           d'akadmin, et ne crée aucun compte si myown-admins a
#                           déjà un admin actif
#   MYOWN_SECRETS_FROM      reprise après perte du serveur (k3s seulement) : point
#                           de montage de la clé USB de la sauvegarde des secrets
#                           (scripts/secrets-usb.sh). Les Secrets sont recréés juste
#                           après k3s, avant tout service ; mot de passe demandé
#   (k3s : l'installeur règle aussi les limites inotify du noyau, la
#   restriction AppArmor qui bloque les signaux dans les conteneurs sur les
#   noyaux Ubuntu 26.04 récents, et les résolveurs DNS du cluster — voir les
#   étapes correspondantes)
#   k3d seulement : MYOWN_CLUSTER_NAME, MYOWN_PORT_443, MYOWN_PORT_LIVEKIT_WS, MYOWN_PORT_LIVEKIT_TCP,
#   MYOWN_PORT_LIVEKIT_UDP

set -euo pipefail

TARGET="${MYOWN_TARGET:-k3s}"
case "$TARGET" in k3s|k3d) ;; *) echo "MYOWN_TARGET doit valoir k3s ou k3d" >&2; exit 1 ;; esac
# Versions qui tournent réellement sur le serveur (relevé du 2026-10-10) —
# une réinstallation reproduit la production plutôt que « la dernière ».
# renovate: datasource=github-releases depName=k3s-io/k3s versioning=regex:^v(?<major>\d+)\.(?<minor>\d+)\.(?<patch>\d+)\+k3s(?<build>\d+)$
K3S_VERSION="${MYOWN_K3S_VERSION:-v1.36.3+k3s1}"
# renovate: datasource=github-releases depName=argoproj/argo-cd
ARGOCD_DEFAULT_VERSION="v3.5.1"

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"
# shellcheck source=lib/services.sh
source "$REPO_ROOT/scripts/lib/services.sh"

step() { echo -e "\n\033[1;34m==> $1\033[0m"; }
die() { echo -e "\033[1;31mERREUR : $1\033[0m" >&2; exit 1; }

svc_check_catalog gitops/apps/templates || exit 1

# Domaine de l'installation (valeur `domain` du chart gitops/apps, rendue
# obligatoire par le chart). Relance : celui déjà configuré dans root, jamais
# changé en silence. Installation neuve : MYOWN_DOMAIN. Appelée dès l'étape
# DNS (CoreDNS en a besoin), puis avant le bootstrap GitOps.
resolve_domain() {
  MYOWN_DOMAIN_VALUE="$(kubectl get application root -n argocd -o jsonpath='{.spec.source.helm.valuesObject.domain}' 2>/dev/null || true)"
  if [ -n "${MYOWN_DOMAIN:-}" ] && [ -n "$MYOWN_DOMAIN_VALUE" ] && [ "$MYOWN_DOMAIN" != "$MYOWN_DOMAIN_VALUE" ]; then
    die "domaine déjà configuré : $MYOWN_DOMAIN_VALUE (MYOWN_DOMAIN=$MYOWN_DOMAIN). Changer de domaine n'est pas pris en charge par une simple relance."
  fi
  MYOWN_DOMAIN_VALUE="${MYOWN_DOMAIN_VALUE:-${MYOWN_DOMAIN:-}}"
  [ -n "$MYOWN_DOMAIN_VALUE" ] || die "aucun domaine configuré : relancez avec MYOWN_DOMAIN=<votre-domaine>."
  export MYOWN_DOMAIN_VALUE
  echo "Domaine : $MYOWN_DOMAIN_VALUE"
}

# Niveau réseau (valeur `exposure` du chart gitops/apps) : lan (B) ou
# internet (C). Relance : MYOWN_EXPOSURE s'il est donné (changement de niveau),
# sinon celui de root ; une installation antérieure à ce réglage qui a un
# DynDNS est en C. Installation neuve : question si un terminal est là, sinon B.
resolve_exposure() {
  local current
  current="$(kubectl get application root -n argocd -o jsonpath='{.spec.source.helm.valuesObject.exposure}' 2>/dev/null || true)"
  if [ -z "$current" ] && kubectl get application root -n argocd >/dev/null 2>&1; then
    current=lan
    for a in dyndns gandi-dyndns; do
      kubectl get application "$a" -n argocd >/dev/null 2>&1 && current=internet
    done
  fi
  MYOWN_EXPOSURE_VALUE="${MYOWN_EXPOSURE:-$current}"
  if [ -z "$MYOWN_EXPOSURE_VALUE" ]; then
    if [ -t 0 ] && command -v whiptail >/dev/null; then
      MYOWN_EXPOSURE_VALUE="$(whiptail --title "MyOwn — niveau réseau" --menu \
        "B : vrais certificats, services accessibles à la maison seulement, rien d'ouvert vers internet.\nC : comme B, plus l'accès depuis partout (DynDNS, redirections de ports) — requis pour le mail.\n\nPasser de B à C plus tard se fait sans rien perdre." \
        16 78 2 lan "B — à la maison seulement (conseillé pour commencer)" internet "C — accessible partout" \
        3>&1 1>&2 2>&3)" || die "annulé."
    else
      MYOWN_EXPOSURE_VALUE=lan
    fi
  fi
  case "$MYOWN_EXPOSURE_VALUE" in lan|internet) ;; *) die "MYOWN_EXPOSURE doit valoir lan ou internet." ;; esac
  [ -n "$current" ] && [ "$current" != "$MYOWN_EXPOSURE_VALUE" ] && echo "Changement de niveau : $current → $MYOWN_EXPOSURE_VALUE"
  export MYOWN_EXPOSURE_VALUE
  echo "Niveau réseau : $([ "$MYOWN_EXPOSURE_VALUE" = internet ] && echo "C, accessible partout" || echo "B, à la maison seulement")"
}


step "Vérification des outils requis ($TARGET)"
if [ "$TARGET" = "k3d" ]; then
  for tool in docker git kubectl k3d; do
    command -v "$tool" >/dev/null || die "manquant : $tool — installez-le puis relancez."
  done
else
  for tool in git curl sudo systemctl; do
    command -v "$tool" >/dev/null || die "manquant : $tool — installez-le puis relancez."
  done
  [ "$(uname -m)" = "x86_64" ] || die "seule l'architecture x86_64 est prise en charge pour l'instant."
fi
command -v python3 >/dev/null || die "manquant : python3 — installez-le puis relancez."

if [ "$TARGET" = "k3d" ]; then
  CLUSTER_NAME="${MYOWN_CLUSTER_NAME:-myown-dev}"
  step "Création du cluster k3d ($CLUSTER_NAME)"
  if k3d cluster list 2>/dev/null | grep -q "^${CLUSTER_NAME} "; then
    echo "Cluster $CLUSTER_NAME déjà présent, réutilisation."
  else
    k3d cluster create "$CLUSTER_NAME" \
      -p "${MYOWN_PORT_443:-443}:443@loadbalancer" \
      -p "${MYOWN_PORT_LIVEKIT_WS:-7880}:7880@loadbalancer" -p "${MYOWN_PORT_LIVEKIT_TCP:-7881}:7881@loadbalancer" \
      -p "${MYOWN_PORT_LIVEKIT_UDP:-7882}:7882/udp@loadbalancer" \
      --k3s-arg "--secrets-encryption@server:0" \
      --wait
  fi
  kubectl config use-context "k3d-${CLUSTER_NAME}"
else
  step "Limites inotify du noyau"
  # Ubuntu limite à 128 les instances inotify par utilisateur : trop peu pour
  # un nœud Kubernetes (kubelet, containerd et beaucoup d'applications
  # surveillent des fichiers). Vu sur le serveur avec ~40 pods : systemctl
  # lui-même échoue en « Failed to allocate directory watch: Too many open
  # files » (2026-10-15). Valeurs couramment recommandées pour un nœud k8s.
  INOTIFY_CONF=/etc/sysctl.d/90-myown-inotify.conf
  WANT_INOTIFY="$(printf 'fs.inotify.max_user_instances = 8192\nfs.inotify.max_user_watches = 524288\n')"
  if [ "$(cat "$INOTIFY_CONF" 2>/dev/null)" != "$WANT_INOTIFY" ]; then
    echo "$WANT_INOTIFY" | sudo tee "$INOTIFY_CONF" >/dev/null
    sudo sysctl -q -p "$INOTIFY_CONF"
    echo "Limites relevées (instances 8192, watches 524288)."
  else
    echo "Déjà configurées."
  fi

  step "Signaux dans les conteneurs (AppArmor)"
  # CONTOURNEMENT TEMPORAIRE (2026-11-28), à retirer dès que k3s embarque un
  # containerd corrigé (containerd#14485, PR #14487). Depuis les noyaux Ubuntu
  # 26.04 7.0.0-42/43, cette restriction fait tourner les conteneurs sous le
  # label empilé « cri-containerd.apparmor.d//&unconfined », que le profil de
  # containerd ne reconnaît pas pour les signaux : Postgres, gosu, tini se
  # bloquent (vu sur le serveur, voir notes-techniques.md). Sans effet si le
  # noyau n'a pas ce réglage.
  APPARMOR_CONF=/etc/sysctl.d/60-myown-apparmor-containerd.conf
  if [ -e /proc/sys/kernel/apparmor_restrict_unprivileged_unconfined ]; then
    WANT_APPARMOR="$(printf '%s\n' \
      "# Contournement temporaire posé par scripts/install.sh — voir notes-techniques.md" \
      "# (« Noyau 7.0.0-44 : AppArmor bloque les signaux dans les conteneurs »)." \
      "kernel.apparmor_restrict_unprivileged_unconfined = 0")"
    if [ "$(cat "$APPARMOR_CONF" 2>/dev/null)" != "$WANT_APPARMOR" ]; then
      echo "$WANT_APPARMOR" | sudo tee "$APPARMOR_CONF" >/dev/null
      sudo sysctl -q -p "$APPARMOR_CONF"
      echo "Restriction désactivée (les conteneurs déjà lancés doivent redémarrer pour en profiter)."
    else
      echo "Déjà configuré."
    fi
  else
    echo "Réglage absent de ce noyau, rien à faire."
  fi

  step "Résolveurs DNS du cluster"
  # CoreDNS relaie les noms externes vers les résolveurs de l'hôte, un au
  # hasard par requête. Mailu refuse de démarrer si le résolveur ne valide
  # pas DNSSEC — sur le serveur, Pi-hole ne valide pas (1 requête sur 3),
  # dans une VM aucun ne valide : démarrage au hasard, ou jamais (vu en VM,
  # 2026-10-10). k3s reçoit donc ses propres résolveurs, qui valident tous
  # les deux. N'affecte que les pods : l'hôte et le réseau local gardent
  # leur DNS (Pi-hole compris). Noms internes et *.<domaine> : toujours
  # résolus par CoreDNS (coredns-custom.yaml). Quad9 (choisi à l'origine)
  # refuse toute requête depuis la France depuis fin 2026 (REFUSED, EDE 18
  # « French legal constraints ») : remplacé par Google, autre opérateur
  # validant, à côté de Cloudflare.
  DNS_RESOLV=/etc/rancher/k3s/myown-resolv.conf
  DNS_CFG=/etc/rancher/k3s/config.yaml.d/myown-dns.yaml
  DNS_CHANGED=0
  WANT_RESOLV="$(printf 'nameserver 1.1.1.1\nnameserver 8.8.8.8\n')"
  WANT_CFG="resolv-conf: $DNS_RESOLV"
  if [ "$(sudo cat "$DNS_RESOLV" 2>/dev/null)" != "$WANT_RESOLV" ] || [ "$(sudo cat "$DNS_CFG" 2>/dev/null)" != "$WANT_CFG" ]; then
    sudo mkdir -p /etc/rancher/k3s/config.yaml.d
    echo "$WANT_RESOLV" | sudo tee "$DNS_RESOLV" >/dev/null
    echo "$WANT_CFG" | sudo tee "$DNS_CFG" >/dev/null
    DNS_CHANGED=1
    echo "Résolveurs du cluster : Cloudflare (1.1.1.1) et Google (8.8.8.8), validation DNSSEC."
  else
    echo "Déjà configurés."
  fi

  step "Chiffrement des Secrets du cluster"
  # Sans ce réglage, k3s garde les Secrets en clair dans sa base
  # (/var/lib/rancher/k3s/server/db) : mots de passe Restic, clés OIDC,
  # identifiants du fournisseur DNS. Chiffrés en AES-CBC, clé dans
  # /var/lib/rancher/k3s/server/cred (audit de sécurité du 2026-12-14).
  # Protège une copie de la base seule ; le vol du disque entier relève du
  # chiffrement du disque (manuel, section Chiffrement au repos).
  ENC_CFG=/etc/rancher/k3s/config.yaml.d/myown-securite.yaml
  ENC_WANT="secrets-encryption: true"
  ENC_NEW=0
  if [ "$(sudo cat "$ENC_CFG" 2>/dev/null)" != "$ENC_WANT" ]; then
    sudo mkdir -p /etc/rancher/k3s/config.yaml.d
    echo "$ENC_WANT" | sudo tee "$ENC_CFG" >/dev/null
    ENC_NEW=1
    echo "Activé (prend effet au démarrage de k3s)."
  else
    echo "Déjà activé."
  fi

  step "Installation de k3s"
  if systemctl is-active --quiet k3s && { [ "$DNS_CHANGED" = 1 ] || [ "$ENC_NEW" = 1 ]; }; then
    echo "Redémarrage de k3s pour appliquer sa configuration (les conteneurs continuent de tourner)..."
    sudo systemctl restart k3s
  fi
  if systemctl is-active --quiet k3s; then
    echo "k3s déjà actif ($(k3s --version | head -1)), réutilisation."
  else
    echo "Installation via get.k3s.io (sudo requis)..."
    curl -sfL https://get.k3s.io | sudo env INSTALL_K3S_VERSION="$K3S_VERSION" sh -
  fi
  # Kubeconfig dédié plutôt que d'écraser ~/.kube/config (qui peut contenir
  # d'autres clusters). Le kubectl de k3s ne lit pas ~/.kube/config de toute
  # façon — toujours passer par KUBECONFIG (manuel, section 14.1).
  mkdir -p ~/.kube
  KCFG="$HOME/.kube/myown-k3s.yaml"
  sudo cat /etc/rancher/k3s/k3s.yaml > "$KCFG"
  chmod 600 "$KCFG"
  export KUBECONFIG="$KCFG"
  echo "Kubeconfig : $KCFG (à exporter dans KUBECONFIG pour vos sessions)"
  echo "Attente du nœud..."
  for _ in $(seq 1 60); do
    kubectl get nodes --no-headers 2>/dev/null | grep -q " Ready" && break
    sleep 3
  done
  kubectl wait --for=condition=Ready node --all --timeout=60s
  # Cluster existant passé au chiffrement : les Secrets déjà en base restent
  # en clair tant qu'ils ne sont pas réécrits. rotate-keys génère une clé et
  # rechiffre tout (k3s ≥ 1.28) ; sur une installation neuve, rien à faire.
  if [ "$ENC_NEW" = 1 ] && ! sudo k3s secrets-encrypt status 2>/dev/null | grep -q "reencrypt_finished"; then
    for _ in $(seq 1 30); do sudo k3s secrets-encrypt status >/dev/null 2>&1 && break; sleep 2; done
    if sudo k3s secrets-encrypt status 2>/dev/null | grep -q "Encryption Status: Enabled"; then
      echo "Rechiffrement des Secrets existants..."
      sudo k3s secrets-encrypt rotate-keys
    fi
  fi

  if [ -n "${MYOWN_SECRETS_FROM:-}" ]; then
    step "Reprise : Secrets depuis la sauvegarde hors machine"
    # Avant tout service : chacun démarre avec ses anciens secrets, l'installeur ne
    # génère ensuite que ce qui manque. Mot de passe de la sauvegarde demandé.
    sudo KUBECTL="k3s kubectl" bash scripts/secrets-usb.sh restaurer "$MYOWN_SECRETS_FROM" \
      || die "reprise des secrets impossible (voir ci-dessus)."
  fi

  step "Traefik et DNS interne (bootstrap hors GitOps)"
  # k3s fournit déjà Traefik sur 80/443. Le Service interne et CoreDNS font
  # résoudre <service>.<domaine> vers Traefik depuis les pods (manuel, §14.2) ;
  # coredns-custom.yaml est un gabarit, __DOMAIN__ remplacé par le domaine.
  resolve_domain
  kubectl apply -f gitops/bootstrap/traefik-internal-svc.yaml
  sed "s/__DOMAIN__/$MYOWN_DOMAIN_VALUE/g" gitops/bootstrap/coredns-custom.yaml | kubectl apply -f -
  # Sur une installation neuve, k3s crée CoreDNS quelques secondes après que
  # le nœud est prêt : l'attendre avant de le redémarrer.
  for _ in $(seq 1 60); do kubectl get deployment coredns -n kube-system >/dev/null 2>&1 && break; sleep 2; done
  kubectl rollout restart deployment coredns -n kube-system
  kubectl rollout status deployment coredns -n kube-system --timeout=120s

  resolve_exposure
  step "Certificats Let's Encrypt (DNS-01)"
  # Fournisseur et e-mail : relance → ceux déjà posés dans la configuration
  # de Traefik, sauf variable explicite.
  TRAEFIK_VALUES="$(kubectl get helmchartconfig traefik -n kube-system -o jsonpath='{.spec.valuesContent}' 2>/dev/null || true)"
  DNS_PROVIDER="${MYOWN_DNS_PROVIDER:-$(awk '$1 == "provider:" {print $2; exit}' <<<"$TRAEFIK_VALUES")}"
  ACME_EMAIL="${MYOWN_ACME_EMAIL:-$(awk '$1 == "email:" {print $2; exit}' <<<"$TRAEFIK_VALUES")}"
  [[ "$DNS_PROVIDER" =~ ^[a-z0-9.-]+$ ]] || die "fournisseur DNS inconnu : relancez avec MYOWN_DNS_PROVIDER=<code lego du fournisseur> (manuel, section 16)."
  [[ "$ACME_EMAIL" =~ ^[^[:space:]/@]+@[^[:space:]/@]+$ ]] || die "e-mail Let's Encrypt manquant ou invalide : relancez avec MYOWN_ACME_EMAIL=<adresse>."
  if ! kubectl get secret dns-provider-credentials -n kube-system >/dev/null 2>&1; then
    [ -n "${MYOWN_DNS_CREDENTIALS_FILE:-}" ] && [ -f "$MYOWN_DNS_CREDENTIALS_FILE" ] || \
      die "secret dns-provider-credentials absent : relancez avec MYOWN_DNS_CREDENTIALS_FILE=<fichier KEY=VALUE des identifiants du fournisseur> (manuel, section 16)."
    kubectl create secret generic dns-provider-credentials -n kube-system --from-env-file="$MYOWN_DNS_CREDENTIALS_FILE"
  fi
  sed -e "s/__DNS_PROVIDER__/$DNS_PROVIDER/" -e "s/__ACME_EMAIL__/$ACME_EMAIL/" \
    gitops/bootstrap/traefik-acme-helmchartconfig.yaml | kubectl apply -f -
  echo "Fournisseur DNS : $DNS_PROVIDER — compte Let's Encrypt : $ACME_EMAIL"

  # DynDNS (niveau C seulement). Réglages complets (identifiants compris)
  # dans un Secret, jamais commité : le domaine et son wildcard, en IPv4 et,
  # si la machine en a, en IPv6.
  if [ "$MYOWN_EXPOSURE_VALUE" = internet ] && ! kubectl get secret dyndns-config -n dyndns >/dev/null 2>&1; then
    step "DynDNS (ddns-updater)"
    [ -n "${MYOWN_DDNS_CREDENTIALS_FILE:-}" ] && [ -f "$MYOWN_DDNS_CREDENTIALS_FILE" ] || \
      die "secret dyndns-config absent : relancez avec MYOWN_DDNS_CREDENTIALS_FILE=<fichier JSON des réglages ddns-updater du fournisseur> (manuel, section 16)."
    DDNS_IPV6="${MYOWN_DDNS_IPV6:-}"
    if [ -z "$DDNS_IPV6" ]; then
      DDNS_IPV6=0
      [ -n "$(ip -6 route show default 2>/dev/null)" ] && DDNS_IPV6=1
    fi
    kubectl create namespace dyndns --dry-run=client -o yaml | kubectl apply -f - >/dev/null
    # Calculé avant toute création : un échec ne doit pas laisser un Secret
    # vide, qu'une relance prendrait pour déjà en place.
    DDNS_CONFIG="$(python3 - "$MYOWN_DDNS_CREDENTIALS_FILE" "$MYOWN_DOMAIN_VALUE" "$DDNS_IPV6" <<'PY'
import json, sys
path, domain, ipv6 = sys.argv[1:]
provider = json.load(open(path))
if not isinstance(provider, dict) or "provider" not in provider:
  sys.exit("MYOWN_DDNS_CREDENTIALS_FILE : un objet JSON avec au moins « provider » est attendu")
versions = ["ipv4", "ipv6"] if ipv6 == "1" else ["ipv4"]
settings = [dict(provider, domain=host, ip_version=v)
          for host in (domain, "*." + domain) for v in versions]
print(json.dumps({"settings": settings}))
PY
)"
    kubectl create secret generic dyndns-config -n dyndns --from-file=config.json=<(printf '%s' "$DDNS_CONFIG")
    echo "Enregistrements tenus à jour : $MYOWN_DOMAIN_VALUE et *.$MYOWN_DOMAIN_VALUE (IPv6 : $([ "$DDNS_IPV6" = 1 ] && echo oui || echo non))"
  fi
fi

step "Installation d'ArgoCD"
ARGOCD_CURRENT="$(kubectl get deploy argocd-server -n argocd -o jsonpath='{.spec.template.spec.containers[0].image}' 2>/dev/null | sed 's/.*://' || true)"
if [ -n "$ARGOCD_CURRENT" ] && [ -z "${MYOWN_ARGOCD_VERSION:-}" ]; then
  echo "ArgoCD $ARGOCD_CURRENT déjà en place, conservé (MYOWN_ARGOCD_VERSION pour changer de version)."
else
  ARGOCD_VERSION="${MYOWN_ARGOCD_VERSION:-$ARGOCD_DEFAULT_VERSION}"
  echo "ArgoCD $ARGOCD_VERSION"
  kubectl create namespace argocd --dry-run=client -o yaml | kubectl apply -f -
  kubectl apply -n argocd --server-side --force-conflicts \
    -f "https://raw.githubusercontent.com/argoproj/argo-cd/${ARGOCD_VERSION}/manifests/install.yaml"
fi
kubectl wait --for=condition=available --timeout=300s deployment --all -n argocd
kubectl patch configmap argocd-cmd-params-cm -n argocd --type merge \
  -p '{"data":{"server.insecure":"true"}}'
kubectl rollout restart deployment argocd-server -n argocd
kubectl rollout status deployment argocd-server -n argocd --timeout=120s

step "Health check ArgoCD pour Prometheus Operator"
kubectl patch configmap argocd-cm -n argocd --type merge \
  --patch-file gitops/bootstrap/argocd-cm-health-checks-patch.yaml

step "Choix des services"
FRESH=0
kubectl get application root -n argocd >/dev/null 2>&1 || FRESH=1
if [ "$FRESH" = 1 ]; then
  CURRENT="$(printf '%s\n' "${MYOWN_DEFAULT_SERVICES[@]}")"
else
  CURRENT="$(svc_installed)"
  echo "Installation existante — services actuellement en place :"
  for s in $CURRENT; do echo "  * ${SVC_LABEL[$s]}"; done
fi
# Sur k3d (dev), resolve_exposure n'a pas encore été appelé.
[ -n "${MYOWN_EXPOSURE_VALUE:-}" ] || resolve_exposure
DOMAIN_APPS=""
[ "$MYOWN_EXPOSURE_VALUE" = internet ] && DOMAIN_APPS="$(printf '%s\n' "${MYOWN_DOMAIN_APPS[@]}")"
SELECTED="$(svc_prompt "$CURRENT")"
WANTED="$(svc_filter_exposure "$MYOWN_EXPOSURE_VALUE" <<<"$SELECTED" | svc_resolve)"

if [ "$TARGET" = "k3s" ] && grep -qx nextcloud <<<"$WANTED"; then
  step "Stockage Nextcloud (hostPath)"
  # Doit exister, groupe www-data (gid 33) inscriptible, AVANT le tout premier
  # démarrage — sinon l'auto-installation échoue et ne se relance jamais
  # (manuel, section 14.4).
  NC_DIR=/var/lib/rancher/k3s/storage/myown/nextcloud-data
  sudo mkdir -p "$NC_DIR"
  sudo chown root:33 "$NC_DIR"
  sudo chmod g+rwx "$NC_DIR"
  # config/ aussi, en www-data : le chart y monte ses fichiers de config un
  # par un (subPath), donc sans ça c'est kubelet qui crée config/ en root
  # avant le conteneur — Nextcloud ne peut plus écrire config.php, et
  # l'image ne retente jamais l'installation après ce premier échec (vu en
  # VM, 2026-10-10 ; manuel §14.4).
  [ -d "$NC_DIR/config" ] || sudo install -d -o 33 -g 33 -m 775 "$NC_DIR/config"
  echo "$NC_DIR prêt."
fi

# Domaine (voir resolve_domain ; la question interactive et les niveaux A/B/C
# viennent avec l'étape 4 de docs/installation-utilisateur.md).
resolve_domain

# Plages autorisées à joindre les outils d'admin (ArgoCD, Grafana, admin
# Uptime Kuma : <outil>.<domaine>). Relance : la valeur déjà configurée.
# Sinon MYOWN_ADMIN_SOURCE_RANGES (liste séparée par des virgules), ou à défaut :
# réseau local de cette machine + VPN d'admin (wg0, s'il existe) + réseau des
# pods. Jamais le tunnel du relais mail : un VPS compromis ne doit atteindre
# aucun outil d'admin.
MYOWN_ADMIN_RANGES_JSON="$(kubectl get application root -n argocd -o jsonpath='{.spec.source.helm.valuesObject.adminSourceRanges}' 2>/dev/null || true)"
if [ -z "$MYOWN_ADMIN_RANGES_JSON" ] || [ "$MYOWN_ADMIN_RANGES_JSON" = "[]" ]; then
  if [ -n "${MYOWN_ADMIN_SOURCE_RANGES:-}" ]; then
    RANGES="$(tr ',' ' ' <<<"$MYOWN_ADMIN_SOURCE_RANGES")"
  else
    # `|| true` : une interface absente (pas de VPN d'admin wg0 sur une
    # machine neuve) fait échouer `ip`, ce qui sous pipefail arrêtait tout
    # l'installeur sans message (vu en VM, 2026-10-29).
    LAN_IF="$(ip -4 route show default | awk '{print $5; exit}' || true)"
    LAN_CIDR="$(ip -4 route show dev "$LAN_IF" scope link 2>/dev/null | awk '$1 ~ /\// {print $1; exit}' || true)"
    WG_CIDR="$(ip -4 route show dev wg0 scope link 2>/dev/null | awk '$1 ~ /\// {print $1; exit}' || true)"
    RANGES="$LAN_CIDR $WG_CIDR 10.42.0.0/16"
  fi
  MYOWN_ADMIN_RANGES_JSON="[$(for r in $RANGES; do printf '"%s",' "$r"; done | sed 's/,$//')]"
fi
export MYOWN_ADMIN_RANGES_JSON
echo "Outils d'admin réservés à : $MYOWN_ADMIN_RANGES_JSON"

step "Bootstrap GitOps"
if [ "$FRESH" = 1 ]; then
  kubectl apply -f gitops/bootstrap/root-app.yaml
fi
# Jamais de `kubectl apply` de root-app.yaml sur une relance : il remettrait
# targetRevision à master sur une installation qui suit un tag de release.
# (La forme Helm de root — paramètre `revision`, liste `apps` — est posée par
# svc_apply plus bas, y compris sur une installation qui ne l'a pas encore.)
if [ -n "${MYOWN_REVISION:-}" ]; then
  kubectl patch application root -n argocd --type merge \
    -p "{\"spec\":{\"source\":{\"targetRevision\":\"$MYOWN_REVISION\"}}}" >/dev/null
fi
echo "root suit : $(kubectl get application root -n argocd -o jsonpath='{.spec.source.targetRevision}')"
# Ancien DynDNS propre à un fournisseur (avant le 2026-10-27), remplacé par
# dyndns : arrêté avec ses ressources (sans le finaliseur, retirer
# l'Application laisserait son CronJob tourner).
if [ "$MYOWN_EXPOSURE_VALUE" = internet ] && kubectl get application gandi-dyndns -n argocd >/dev/null 2>&1; then
  kubectl get secret dyndns-config -n dyndns >/dev/null 2>&1 || \
    die "remplacement de l'ancien DynDNS : relancez avec MYOWN_DDNS_CREDENTIALS_FILE (manuel, section 16)."
  svc_remove_app gandi-dyndns
fi
# Passage de C à B : le DynDNS s'arrête avec ses ressources (sans le
# finaliseur, retirer l'Application laisserait son pod tourner). Les
# enregistrements DNS publics restent tels quels chez le fournisseur.
if [ "$MYOWN_EXPOSURE_VALUE" = lan ]; then
  for a in "${MYOWN_DOMAIN_APPS[@]}" gandi-dyndns; do svc_remove_app "$a"; done
fi

step "Secrets générés dans le cluster"
# Créés AVANT la synchronisation, pour que chaque service démarre avec les
# siens : seulement ceux qui manquent, jamais écrasés ni affichés
# (scripts/lib/cluster-secrets.py). Installation antérieure aux secrets générés
# (Secrets alors produits par KSOPS depuis des fichiers chiffrés du dépôt) :
# ils sont protégés de la suppression avant la synchronisation qui retire
# leurs sources, puis détachés d'ArgoCD après — valeurs inchangées.
python3 scripts/lib/cluster-secrets.py ensure --apps "$(paste -sd, <<<"$WANTED")" --domain "$MYOWN_DOMAIN_VALUE" \
  || die "secrets générés : échec (voir ci-dessus)."
python3 scripts/lib/cluster-secrets.py protect

svc_apply "$WANTED" "$DOMAIN_APPS"
[ "$TARGET" = k3s ] && svc_kick_cert_sync "$WANTED"
python3 scripts/lib/cluster-secrets.py release >/dev/null

if grep -qx jellyfin <<<"$WANTED"; then
  step "Médiathèque partagée Nextcloud (lue par Jellyfin)"
  # Jellyfin lit le dossier de groupe Nextcloud n°1 (gitops/apps/templates/jellyfin.yaml)
  # et reste bloqué au démarrage tant qu'il n'existe pas. Rejoue le §15 du
  # manuel : groupe « famille », dossier « Mediatheque ». occ toujours en
  # www-data — lancé en root il crée des fichiers illisibles pour Apache.
  echo "Attente de la fin de l'installation de Nextcloud (jusqu'à 15 min au premier lancement)..."
  NC_OK=0
  for _ in $(seq 1 90); do
    if kubectl exec -n nextcloud deploy/nextcloud -c nextcloud -- \
      su -s /bin/sh www-data -c "php occ status --output=json" 2>/dev/null | grep -q '"installed":true'; then
      NC_OK=1; break
    fi
    sleep 10
  done
  if [ "$NC_OK" = 1 ]; then
    occ() { kubectl exec -n nextcloud deploy/nextcloud -c nextcloud -- su -s /bin/sh www-data -c "php occ $*"; }
    # occ renvoie 1 quand l'app ou le groupe existe déjà : normal sur une
    # relance, ne doit pas arrêter le script.
    occ app:install groupfolders >/dev/null 2>&1 || occ app:enable groupfolders >/dev/null 2>&1 || true
    occ group:add famille >/dev/null 2>&1 || true
    GF_LIST="$(occ groupfolders:list --output=json)"
    if grep -q '"mountPoint":"Mediatheque"' <<<"$GF_LIST"; then
      echo "Dossier Mediatheque déjà présent."
    else
      GF_ID="$(occ groupfolders:create Mediatheque | tr -dc '0-9')"
      occ groupfolders:group "$GF_ID" famille read write share delete >/dev/null
      echo "Dossier Mediatheque créé (id $GF_ID), partagé avec le groupe famille."
      [ "$GF_ID" = 1 ] || echo "  ATTENTION : id $GF_ID ≠ 1 — gitops/apps/templates/jellyfin.yaml lit __groupfolders/1, à ajuster."
    fi
    echo "  Ajouter chaque membre au groupe : manuel-admin.md (occ group:adduser famille <compte>)."
  else
    echo "Nextcloud pas encore installé après 15 min — relancer ce script plus tard pour créer la médiathèque (Jellyfin attendra)."
  fi
fi

step "Compte de l'admin et places « premier arrivé »"
# Compte Authentik nominatif dans myown-admins (lien de définition du mot de
# passe affiché, jamais connu du script), puis comptes techniques aux places que
# le premier visiteur prendrait sinon : admin Immich, premier compte Tuwunel,
# assistant de Jellyfin (installation-utilisateur.md, étape 5). Rejouable.
python3 scripts/myown-admin.py init ${MYOWN_ADMIN_EMAIL:+--email "$MYOWN_ADMIN_EMAIL"} \
  || die "compte de l'admin : échec (voir ci-dessus) — relancer ce script une fois corrigé."

step "Vérification"
echo "Les Applications convergent en arrière-plan (plusieurs minutes au premier lancement) :"
kubectl get applications -n argocd
echo
svc_print_box "$WANTED" "$MYOWN_EXPOSURE_VALUE"
cat <<EOF

Installation terminée.
  - Suivi : kubectl get applications -n argocd${KUBECONFIG:+   (KUBECONFIG=$KUBECONFIG)}
  - Ajouter ou arrêter un service plus tard : relancer ce script.
  - Usage de chaque service : docs/manuel-utilisateur.md

ENSUITE, l'admin (docs/manuel-admin.md, « Comptes et droits d'admin ») :
  1. ouvre le lien de définition du mot de passe affiché plus haut ;
  2. se connecte une fois à chaque service (bouton Authentik) ;
  3. crée son coffre Vaultwarden, l'organisation « MyOwn » et ses collections
     Administration et Infrastructure ;
  4. sur ce serveur : python3 scripts/myown-admin.py coffre
     puis              python3 scripts/myown-admin.py sync --apply

À FAIRE UNE FOIS : ranger hors de cette machine (coffre de mots de passe,
papier) le mot de passe de la sauvegarde des secrets — sans lui, aucun
secret ne peut être restauré. Pour l'afficher (jamais fait par ce script) :
  kubectl get secret secrets-backup -n myown-backup -o jsonpath='{.data.RESTIC_PASSWORD}' | base64 -d; echo
EOF
