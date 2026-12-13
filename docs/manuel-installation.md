# Manuel d'installation

Reproduit l'état actuel du projet : un cluster de développement local (k3d), pas encore le mini PC de production ni un vrai nom de domaine. Ce document sera étendu avec une section "installation en production" une fois la Phase 0 de la roadmap déplacée sur le matériel cible.

## Prérequis

- Docker (avec accès au daemon)
- `git`, et [`gh`](https://cli.github.com/) authentifié (`gh auth login`)
- Node.js/npm (outillage de versioning du dépôt — voir `CLAUDE.md`)
- Une clé SSH de signature de commits configurée (obligatoire pour pousser sur `master` — voir `CLAUDE.md`, section "Commit signing")

## 1. Cloner le dépôt

```bash
git clone https://github.com/Pavliin/MyOwn.git
cd MyOwn
npm install
```

## 2. Installer les outils

```bash
# k3d, kubectl, helm : à adapter selon votre gestionnaire de paquets si des
# versions plus récentes existent — testé avec k3d v5.9.0, kubectl v1.36.2,
# helm v3.16.4.

```

## 3. Secrets : générés dans le cluster

**Aucun secret dans le dépôt, même chiffré, depuis le 2026-11-28** (pas de SOPS, de clé age ni de KSOPS). Chaque service reçoit ses Secrets de `scripts/lib/cluster-secrets.py`, appelé par l'installeur avant la synchronisation : valeurs aléatoires générées dans le cluster, jamais écrites dans le dépôt, jamais affichées, jamais écrasées à une relance. Le secret OIDC côté Authentik est toujours dérivé de celui du service. Seul paramètre à fournir : `MYOWN_ADMIN_EMAIL` (compte initial d'Authentik et d'Immich).

**Conséquence** : ces Secrets n'existent plus que dans le cluster, leur sauvegarde est indispensable (`notes-techniques.md`, étape 3 de l'installation indépendante).

Les configurations d'hôte (WireGuard) sont copiées dans le Secret `myown-backup/host-config` par les scripts WireGuard, et sauvegardées avec les autres. Le garde-fou `scripts/check-no-secret-files.py` (hook `pre-commit` et CI) refuse tout fichier secret dans le dépôt.

## 4. Créer le cluster

```bash
k3d cluster create myown-dev \
  -p "443:443@loadbalancer" \
  -p "7880:7880@loadbalancer" -p "7881:7881@loadbalancer" -p "7882:7882/udp@loadbalancer" \
  --wait
kubectl config use-context k3d-myown-dev
```

`scripts/install.sh` le fait avec `MYOWN_TARGET=k3d` (nom du cluster : `MYOWN_CLUSTER_NAME`), en prenant l'image de la même version de k3s que la production, puis pose comme en production Traefik, les certificats et CoreDNS (section 10).

Le mapping de ports doit être fait **à la création** — impossible à ajouter après coup sans recréer le cluster. `443` sert tous les services web (un seul schéma de noms, `<service>.<domaine>`, en HTTPS) ; les trois ports `78xx` sont pour le SFU LiveKit (signalisation WebSocket, repli ICE TCP, média UDP — cf. section LiveKit de `notes-techniques.md`). Les ports `8090`/`8453` des anciens noms `myown-*.local` ont été retirés le 2026-10-27 ; un cluster de dev créé avant les a encore, sans effet.

## 5. Installer ArgoCD

```bash
kubectl create namespace argocd
kubectl apply -n argocd --server-side --force-conflicts \
  -f https://raw.githubusercontent.com/argoproj/argo-cd/stable/manifests/install.yaml
kubectl wait --for=condition=available --timeout=180s deployment --all -n argocd
```

`--server-side` est obligatoire (les CRDs d'ArgoCD dépassent la limite de taille d'annotation en `apply` classique).

Passer `argocd-server` en mode insecure (TLS géré par l'Ingress) :

```bash
kubectl patch configmap argocd-cmd-params-cm -n argocd --type merge \
  -p '{"data":{"server.insecure":"true"}}'
kubectl rollout restart deployment argocd-server -n argocd
```

**Mot de passe admin** : celui qu'ArgoCD génère à l'installation, dans le Secret `argocd/argocd-initial-admin-secret`, copié dans le coffre par `myown-admin coffre` (entrée « ArgoCD — admin »). Ne pas supprimer ce Secret : c'est la seule copie du mot de passe dans le cluster.

## 6. KSOPS : retiré

Plus aucune Application ne déchiffre de fichier SOPS depuis le 2026-10-27, et le dépôt n'en contient plus depuis le 2026-11-28 (section 3). Sur une installation antérieure, le patch KSOPS de `argocd-repo-server` reste en place sans effet ; il peut être retiré avec `kubectl rollout undo` ou en réappliquant ArgoCD.

**Aide** : l'Application `aide`, toujours installée, sert les manuels utilisateur et admin sur `aide.<domaine>` avec les adresses de l'installation. Elle construit le site au démarrage de son pod (`gitops/manifests/aide`), sans rien à régler.

## 7. Health check ArgoCD pour Prometheus Operator

ArgoCD ne fournit aucun health check intégré pour les CRDs de Prometheus Operator (`Prometheus`, `Alertmanager`, `ServiceMonitor`, `PrometheusRule`...) — sans ça, la ressource `Prometheus` de l'`Application` `monitoring` reste affichée "Unknown" (gris) dans l'UI même quand tout va bien en dessous, faute d'avis d'ArgoCD sur cette ressource.

```bash
kubectl patch configmap argocd-cm -n argocd --type merge \
  --patch-file gitops/bootstrap/argocd-cm-health-checks-patch.yaml
```

## 8. Bootstrap GitOps

```bash
kubectl apply -f gitops/bootstrap/root-app.yaml
```

Puis poser dans les valeurs de `root` le domaine et les plages autorisées pour les outils d'admin (c'est ce que fait l'installeur, §14.3) : `spec.source.helm.valuesObject.domain` et `.adminSourceRanges`. L'accès à ArgoCD lui-même (`argocd.<domaine>`, réservé au réseau local et au VPN) est ensuite créé par ArgoCD (Application `argocd-access`).

À partir de là, tout le reste (monitoring, Authentik, futurs services) se synchronise automatiquement depuis `gitops/apps/` — plus aucune commande manuelle nécessaire pour les services eux-mêmes.

## 9. Noms et certificats

Un seul schéma de noms : `<service>.<domaine>` (`authentik`, `vaultwarden`, `nextcloud`…, et pour les outils d'admin `argocd`, `grafana`, `uptime`). Les certificats sont de vrais certificats Let's Encrypt, un seul wildcard pour tout le domaine, obtenus par validation DNS (section 16) — plus aucune autorité locale (mkcert) ni nom `myown-*.local` depuis le 2026-10-27.

HTTPS n'est pas un confort ici : Vaultwarden a besoin de l'API Subtle Crypto du navigateur (contexte sécurisé obligatoire), l'app SSO de Nextcloud (`user_oidc`) refuse le HTTP, et le cookie de session SSO de Tuwunel est marqué `Secure`.

Résolution des noms :

- **Depuis les pods** : CoreDNS réécrit chaque nom vers le Service interne de Traefik (`gitops/bootstrap/coredns-custom.yaml`, gabarit appliqué avec le domaine, §14.2) — les appels entre services ne sortent jamais du cluster.
- **Depuis les appareils de la maison** : Pi-hole répond l'adresse locale du serveur pour ces mêmes noms (section 20) ; sans Pi-hole, le DNS public renvoie l'adresse publique et la box ramène le trafic à la maison.

## 10. Accès depuis un navigateur

En production, rien à configurer sur les postes : les noms se résolvent par Pi-hole ou par le DNS public.

### Cluster de dev : son propre sous-domaine

Le **cluster de dev** (k3d, sur la machine de développement) prend un sous-domaine du domaine de la production, `dev.<domaine>` : ses services s'appellent `<service>.dev.<domaine>`, jamais comme ceux de la production. Il a son propre certificat wildcard (`*.dev.<domaine>`, même fournisseur DNS, mêmes identifiants), qui ne consomme rien des limites Let's Encrypt du certificat de la production.

```bash
MYOWN_TARGET=k3d MYOWN_DOMAIN=dev.<domaine> MYOWN_EXPOSURE=lan scripts/install.sh
```

- **Toujours au niveau B** : l'installeur refuse le niveau C sur k3d (le DynDNS repointerait les enregistrements publics du domaine sur la machine de dev). Mailu, qui exige C, n'y est donc pas installé.
- **Accès depuis le navigateur** : les services répondent sur `127.0.0.1:443`. Sans rien de plus, le wildcard DNS public de la production (`*.<domaine>`) envoie aussi `<service>.dev.<domaine>` vers la box, donc vers la production (erreur de certificat). Une entrée `/etc/hosts` par nom du dev (`127.0.0.1` et `::1`) les ramène sur la machine. Elle ne masque aucun nom de la production, qui reste joignable comme d'habitude depuis la même machine. Cela évite le piège des anciennes entrées `/etc/hosts` posées sur les noms de la production pour tester le dev (`notes-techniques.md`).
- **Outils d'admin** : sur k3d, tout arrive par le répartiteur de charge du cluster ; les plages autorisées par défaut sont le réseau Docker du cluster et celui des pods.

## 11. Vérification

```bash
kubectl get application -n argocd
```

Toutes les `Application` doivent converger vers `Synced`/`Healthy` (quelques minutes le temps que les images se téléchargent). Détail de chaque service et de ses identifiants : [`manuel-utilisateur.md`](manuel-utilisateur.md).

## 12. VPN d'accès admin (WireGuard, optionnel en dev)

Pas requis pour utiliser le cluster de dev — pertinent surtout à partir du vrai déploiement (mini PC, Phase 4), où ArgoCD/`kubectl`/SSH ne doivent jamais être exposés directement sur internet (`architecture.md` §6/§11). Volontairement **hors GitOps** (service systemd sur l'hôte, pas un manifeste k8s — cf. `wireguard/README.md` à la racine du dépôt pour le raisonnement).

```bash
scripts/wireguard-setup.sh
```

Nécessite `sudo` de façon interactive (installation du paquet, écriture dans `/etc/wireguard/`, activation du service) — à lancer directement dans votre terminal. Écrit la config serveur dans `/etc/wireguard/wg0.conf`, en copie une version dans la sauvegarde des secrets (`myown-backup/host-config`, par `scripts/host-config-backup.sh`), et écrit une config cliente locale (jamais commitée) à transférer à votre appareil. Sur un serveur repris après la perte du disque, le script remet d'abord la configuration sauvegardée en place. Relancer le même script avec `MYOWN_WG_PEER_NAME=<nom>` ajoute un nouveau pair sans toucher à la configuration existante.

## 13. Jellyfin — droits admin via Authentik

`scripts/jellyfin-sso-setup.py` (lancé par `scripts/myown-admin.py init`, voir `notes-techniques.md`) termine l'assistant de premier démarrage avec un compte local technique `admin` et installe le plugin SSO, réglé avec `AdminGroup` = `myown-admins`. Un compte connecté via Authentik est créé à sa première connexion, avec les droits d'administrateur seulement s'il est membre de ce groupe : sans eux, « Bibliothèques » et le reste du tableau de bord restent invisibles.

Les droits suivent le groupe à chaque connexion, pas en direct sur une session ouverte : se déconnecter puis se reconnecter côté Jellyfin après un changement. Le compte local `admin` (mot de passe dans le coffre, entrée « Jellyfin — admin technique ») reste utilisable en secours.

## 14. Installation en production (mini PC, k3s bare-metal)

Tout ce qui précède (sections 2-13) décrit le cluster de dev (**k3d**, k3s conteneurisé dans Docker). Sur le vrai mini PC (Phase 4), la cible est un **k3s bare-metal mono-nœud** — `architecture.md` §6, jamais k3d. Validé de bout en bout le 2026-08-20 sur le premier mini PC (Dell OptiPlex). Différences réelles par rapport au parcours dev :

### 14.1 Cluster

Pas de Docker requis pour le cluster lui-même (k3s embarque son propre containerd) :

```bash
curl -sfL https://get.k3s.io | sh -
mkdir -p ~/.kube
sudo cat /etc/rancher/k3s/k3s.yaml | sed "s/127.0.0.1/<IP LAN du nœud>/" > ~/.kube/config
chmod 600 ~/.kube/config
export KUBECONFIG=~/.kube/config   # + ajouter à ~/.bashrc pour les sessions interactives
kubectl get nodes   # Ready après quelques dizaines de secondes
```

`kubectl` de k3s (`/usr/local/bin/kubectl`, un symlink vers le binaire `k3s`) ne lit **pas** `~/.kube/config` par défaut comme un vrai `kubectl` — toujours passer par `$KUBECONFIG` explicitement (sinon il retombe sur `/etc/rancher/k3s/k3s.yaml`, illisible sans `sudo`).

**Ubuntu 26.04, noyau 7.0.0-42 ou plus récent** : avant de lancer des conteneurs, désactiver temporairement la restriction AppArmor qui bloque les signaux entre processus d'un même conteneur (Postgres et d'autres ne démarrent pas sinon). `scripts/install.sh` le fait tout seul ; à la main :

```bash
echo "kernel.apparmor_restrict_unprivileged_unconfined = 0" | sudo tee /etc/sysctl.d/60-myown-apparmor-containerd.conf
sudo sysctl --system
```

Contournement à retirer dès que k3s embarque un containerd corrigé — détail dans `notes-techniques.md` (« Noyau 7.0.0-44 : AppArmor bloque les signaux dans les conteneurs »).

### 14.2 Traefik — pas à déployer, à reconfigurer

k3s embarque Traefik par défaut (contrairement à k3d qui ne fournit qu'un load balancer nu) — inutile de le déployer via GitOps. Le Service Traefik généré par le Helm-controller de k3s écoute déjà nativement sur 80/443 (couvre le port 443 littéral requis par LiveKit/MatrixRTC, section 4 — rien à faire pour ça).

Le Service interne de Traefik et la réécriture CoreDNS sont hors GitOps, appliqués par l'installeur (CoreDNS après le choix des services, réduit aux noms des services choisis) — à la main, en remplaçant le domaine dans le gabarit CoreDNS, qui garde tous les noms :

```bash
kubectl apply -f gitops/bootstrap/traefik-internal-svc.yaml
sed 's/__DOMAIN__/<domaine>/g' gitops/bootstrap/coredns-custom.yaml | kubectl apply -f -
kubectl rollout restart deployment coredns -n kube-system
```

Le nœud répond directement sur son IP LAN réelle (ServiceLB/klipper de k3s), et Traefik voit l'adresse réelle des visiteurs (`externalTrafficPolicy: Local`, section 16).

LiveKit n'a besoin d'aucun ajustement : ses ports RTC (`podHostNetwork: true`) se bindent directement sur la vraie interface du nœud, sans la couche de port-mapping Docker qu'il fallait pour k3d.

### 14.3 Installeur automatique et choix des services

`scripts/install.sh` automatise tout ce chemin bare-metal (cible par défaut, `MYOWN_TARGET=k3s`) : installation de k3s, Services Traefik et CoreDNS de la section 14.2, certificats Let's Encrypt et, au niveau C, DynDNS (section 16), ArgoCD, health check, secrets générés dans le cluster, dossier `hostPath` de Nextcloud (section 14.4) et bootstrap GitOps. Ni SOPS, ni KSOPS, ni clé age : les secrets sont créés par l'installeur et sauvegardés par `secrets-backup` (`manuel-admin.md`). Le cluster de dev reste accessible avec `MYOWN_TARGET=k3d`.

```bash
MYOWN_DOMAIN=<domaine> MYOWN_ADMIN_EMAIL=<adresse> MYOWN_DNS_PROVIDER=<code lego> \
  MYOWN_ACME_EMAIL=<adresse> MYOWN_DNS_CREDENTIALS_FILE=dns.env scripts/install.sh
```

**Niveau réseau** (`installation-utilisateur.md`, « Les deux niveaux réseau ») : posé en premier, par une question, ou par `MYOWN_EXPOSURE` :

- `lan` (**B**, défaut) — vrais certificats, services joignables à la maison seulement, rien d'ouvert vers internet. Mailu est retiré de la sélection, en l'expliquant.
- `internet` (**C**) — B plus le DynDNS (`MYOWN_DDNS_CREDENTIALS_FILE` à la première fois, section 16) et les redirections de ports listées en fin d'installation.

Le niveau est enregistré dans la valeur `exposure` de `root` ; une relance le garde. En changer = relancer avec l'autre valeur : de C à B, l'installeur arrête le DynDNS (son Secret est gardé pour un retour en C) et Mailu. Les enregistrements DNS déjà écrits chez le fournisseur restent en place. **Une machine de test doit avoir son propre sous-domaine** (`vm.<domaine>`…) : en C, le DynDNS le repointe vers elle.

**Choix des services** : seul le socle est imposé, Authentik (identité) et Vaultwarden (reçoit les secrets générés, cf. `installation-utilisateur.md`). Le reste se coche dans une liste (Tuwunel, Uptime Kuma, Nextcloud, Immich, Jellyfin, LiveKit, Mailu, supervision). Les dépendances sont ajoutées d'office (Jellyfin → Nextcloud, LiveKit → Tuwunel). Sans question : `MYOWN_SERVICES=nextcloud,immich` (ou `all`, ou `none` pour le socle seul).

**Relancer le script** ajoute les services nouvellement cochés et **arrête** ceux décochés, après confirmation (`MYOWN_ASSUME_YES=1` en non interactif). Un service arrêté perd ses pods, jamais ses données : ses volumes sont marqués `Delete=false` avant suppression de son `Application`, et une réactivation les retrouve tels quels. Les dossiers `hostPath` ne sont jamais touchés. L'état installé n'est stocké nulle part ailleurs que dans le cluster (filtre `directory.include` de l'Application `root`). Une relance ne change jamais la version d'ArgoCD en place, ni la révision suivie par `root` (sauf `MYOWN_ARGOCD_VERSION` / `MYOWN_REVISION` explicites).

**Réglages de la box internet** : l'installeur liste, pour les services choisis, la réservation DHCP à faire dans tous les cas, puis, au niveau C seulement, les ports à rediriger vers la machine (443/tcp ; LiveKit 7881/tcp, 7882/udp, 5349/tcp ; Mailu 993/tcp et 465/tcp, jamais le 25 — relais VPS). Au niveau B, il indique qu'aucune redirection n'est nécessaire, et ceux à **ne surtout pas** rediriger (Jellyfin 8096, réseau local uniquement).

**Certificat de LiveKit et Mailu** : ils tirent leur certificat (TURN, IMAPS/SMTPS) de celui de Traefik. L'installeur lance tout de suite la première synchro au lieu d'attendre le passage quotidien de 05h05.

**Nextcloud et Jellyfin** : l'installeur pré-crée `config/` en `www-data` en plus du dossier de la section 14.4, et, si Jellyfin est choisi, crée le dossier partagé `Mediatheque` (groupe `famille`) une fois Nextcloud installé — les étapes de la section 15 n'ont plus à être faites à la main, sauf l'ajout de chaque membre au groupe.

**Réglages de l'hôte** : limites inotify relevées (`/etc/sysctl.d/90-myown-inotify.conf` : 8192 instances, 524288 watches — la valeur Ubuntu par défaut de 128 instances est trop basse pour un nœud Kubernetes), et k3s reçoit ses propres résolveurs DNS (`/etc/rancher/k3s/myown-resolv.conf`, Cloudflare `1.1.1.1` et Google `8.8.8.8`, qui valident tous deux DNSSEC — Quad9, choisi à l'origine, refuse depuis fin 2026 toute requête venant de France — exigé par Mailu) au lieu de ceux de l'hôte. L'hôte et le réseau local gardent leur propre DNS (Pi-hole compris).

**Compte de l'admin** : dernière étape, `scripts/myown-admin.py init` crée le compte Authentik nominatif de l'admin dans le groupe `myown-admins` (adresse `MYOWN_ADMIN_EMAIL`) et affiche un lien de définition de son mot de passe, valable 24 h ; puis il prend par des comptes techniques les places d'admin « premier arrivé » (admin Immich, premier compte Tuwunel, assistant Jellyfin) et fait une sauvegarde immédiate des secrets. L'installeur s'arrête ensuite sur la liste des gestes de l'admin : premières connexions, création du coffre Vaultwarden, puis `myown-admin.py coffre` et `sync --apply` (`manuel-admin.md`, « Comptes et droits d'admin »).

**Domaine** : la section 16 (Let's Encrypt, et DynDNS au niveau C) fait toujours partie de l'installation. Les étapes 17 et suivantes (LiveKit externe, watchdog, DKIM, Pi-hole) restent manuelles.

Toutes les options sont décrites dans l'en-tête du script. Validé le 2026-10-10 dans une VM Ubuntu 26.04 neuve : socle seul, puis ajout, arrêt et réactivation d'un service avec ses données retrouvées (`notes-techniques.md`).

### 14.4 Stockage `hostPath` — le dossier doit exister avec les bonnes permissions **avant** le premier démarrage

Nextcloud (`gitops/apps/templates/nextcloud.yaml`, `persistence.hostPath`) monte un `hostPath` de type `Directory` — n'est **jamais créé automatiquement**, contrairement à Immich (`DirectoryOrCreate`, se crée tout seul). Sur le cluster de dev, ce dossier existait déjà de longue date (créé pendant la migration de données, `notes-techniques.md`) — jamais rejoué sur une machine neuve avant ce premier déploiement bare-metal, où l'absence de ce dossier a fait échouer le pod (`FailedMount`).

**Point critique trouvé en le faisant pour de vrai** : créer le dossier avec un simple `mkdir` ne suffit pas — il doit appartenir au groupe `www-data` (gid 33, celui du `fsGroup` du pod) avec droits d'écriture de groupe, **avant** le tout premier démarrage du conteneur. Sans ça, le tout premier `occ maintenance:install` automatique du conteneur échoue en écriture (`Cannot write into "config" directory!`), laisse un `config.php` vide, et plus aucune tentative d'auto-installation ne se redéclenche ensuite (l'entrypoint ne réinstalle jamais tant que ce fichier existe, même vide) — piège découvert après une bonne heure de diagnostic en aval (voir `notes-techniques.md`, section Nextcloud). Fait dès le départ, l'auto-installation standard du conteneur (pilotée par `NEXTCLOUD_ADMIN_USER`/`NEXTCLOUD_ADMIN_PASSWORD`, déjà câblés via `existingSecret`) se déroule normalement, sans intervention manuelle :

```bash
sudo mkdir -p /var/lib/rancher/k3s/storage/myown/nextcloud-data
sudo chown root:33 /var/lib/rancher/k3s/storage/myown/nextcloud-data
sudo chmod g+rwx /var/lib/rancher/k3s/storage/myown/nextcloud-data
```

### 14.5 Vérification

Identique à la section 11 — sur un cluster tout juste créé, les `Application` ArgoCD des services avec un `CronJob` de backup Restic (Vaultwarden, Nextcloud, Immich, Tuwunel, Authentik, Jellyfin) restent affichées `Progressing` jusqu'au lendemain matin : leur PVC de dépôt Restic reste `Pending` (`WaitForFirstConsumer`) tant que le `CronJob` n'a pas eu son tout premier passage planifié — pas un vrai problème, ça se résout tout seul (détail dans `notes-techniques.md`). Vérifier plutôt directement les endpoints HTTP de chaque service (`manuel-utilisateur.md`) en attendant.

## 15. Nextcloud — dossier partagé familial (app Group Folders)

Pour que plusieurs comptes personnels (SSO) puissent déposer dans un même dossier — au lieu d'un compte unique dédié — plutôt qu'une app tierce, Nextcloud a une app officielle faite pour ça (`groupfolders`). Utilisé notamment pour la médiathèque lue par Jellyfin (`gitops/apps/templates/jellyfin.yaml`, `persistence.media.hostPath`).

```bash
php occ app:install groupfolders   # déjà dans le hook before-starting de nextcloud.yaml, idempotent
php occ group:add famille
php occ group:adduser famille <utilisateur>   # une fois par membre à ajouter
php occ groupfolders:create Mediatheque
php occ groupfolders:group <id-affiché> famille read write share delete
```

**Étape critique, sinon `403 Forbidden` sur tout dépôt de fichier** (voir `notes-techniques.md` pour le diagnostic complet) : ces commandes `occ`, lancées via `kubectl exec` (root par défaut), créent le dossier sur disque appartenant à `root:root` — inutilisable par les workers Apache réels, qui tournent en `www-data`. Corriger avant tout usage réel :

```bash
sudo chown -R www-data:www-data <hostPath Nextcloud>/data/__groupfolders
```

Le chemin réel sur disque (nécessaire si un autre service doit lire ce dossier, comme Jellyfin) : `<hostPath Nextcloud>/data/__groupfolders/<id>/files` — l'`id` est attribué à la création, pas prévisible à l'avance, à vérifier avec `php occ groupfolders:list --output=json` plutôt que deviné. Le `/files` final est nécessaire : un dossier de groupe a cette structure interne (`files/`, `trash/`, `versions/`), contrairement au dossier personnel classique d'un utilisateur.

Bibliothèques Jellyfin correspondantes (pas de mécanisme déclaratif — même limitation que le reste de la première config Jellyfin, `scripts/jellyfin-sso-setup.py`) :

```bash
curl -X POST "http://<jellyfin>/Library/VirtualFolders?name=Films&collectionType=movies" \
  -H "X-Emby-Authorization: ...Token=\"<token admin>\"" -H "Content-Type: application/json" \
  -d '{"LibraryOptions":{"PathInfos":[{"Path":"/media/files/Films"}]}}'
```

## 16. Nom de domaine réel + Let's Encrypt (DNS-01) et DynDNS

Vrais certificats Let's Encrypt sur le domaine de l'installation, par **défi DNS-01** : pas besoin d'exposer le port 80, et un seul certificat **wildcard** (`*.<domaine>` + apex) sert tous les services. N'importe quel fournisseur DNS pris en charge par [lego](https://go-acme.github.io/lego/dns/) (la bibliothèque ACME intégrée à Traefik, plus d'une centaine de fournisseurs) convient ; le fournisseur n'apparaît nulle part dans le code, seulement dans les paramètres de l'installeur. Choix techniques (pourquoi pas `cert-manager`, réutilisation du wildcard) dans `notes-techniques.md`.

L'installeur fait tout, à chaque installation, avec quatre paramètres (le dernier au niveau C seulement) :

| Variable | Contenu |
|---|---|
| `MYOWN_DNS_PROVIDER` | code lego du fournisseur (page du fournisseur dans la doc lego) |
| `MYOWN_ACME_EMAIL` | e-mail du compte Let's Encrypt (avis d'expiration) |
| `MYOWN_DNS_CREDENTIALS_FILE` | fichier `CLE=valeur` des variables qu'attend lego pour ce fournisseur → Secret `kube-system/dns-provider-credentials` |
| `MYOWN_DDNS_CREDENTIALS_FILE` | (C) fichier JSON des réglages [ddns-updater](https://github.com/qdm12/ddns-updater/tree/master/docs) du fournisseur, **sans** le domaine → Secret `dyndns/dyndns-config` |

Les deux Secrets ne sont créés que s'ils manquent, jamais commités. Une relance garde le fournisseur et l'e-mail déjà en place. Supprimer les deux fichiers d'identifiants une fois l'installation faite.

**Exemple : Gandi** (premier fournisseur utilisé par le projet). Jeton : Personal Access Token avec les droits « gérer la configuration technique des domaines », restreint au seul domaine (admin.gandi.net → Paramètres du compte → Sécurité). Jamais l'ancienne clé API (`GANDIV5_API_KEY`), dépréciée.

```bash
# dns.env (lego, fournisseur « gandiv5 »)
GANDIV5_PERSONAL_ACCESS_TOKEN=<jeton>
```

```json
{"provider": "gandi", "personal_access_token": "<jeton>", "ttl": 300}
```

```bash
MYOWN_EXPOSURE=internet MYOWN_DNS_PROVIDER=gandiv5 MYOWN_ACME_EMAIL=<adresse> \
  MYOWN_DNS_CREDENTIALS_FILE=dns.env MYOWN_DDNS_CREDENTIALS_FILE=ddns.json \
  scripts/install.sh
```

Le `ttl` vaut 300 parce que Gandi refuse toute valeur inférieure (`notes-techniques.md`) ; d'autres fournisseurs ont leurs propres bornes.

**Ce que fait l'installeur** :

1. **Résolveur ACME de Traefik** : `gitops/bootstrap/traefik-acme-helmchartconfig.yaml` est un gabarit (`__DNS_PROVIDER__`, `__ACME_EMAIL__`), appliqué comme surcouche du `HelmChart` Traefik géré par k3s (ne jamais éditer ce dernier). Le Secret des identifiants est chargé tel quel en variables d'environnement de Traefik.
2. **DynDNS** (niveau C) : l'Application `dyndns` (ddns-updater) vérifie toutes les 5 minutes que l'apex et le wildcard pointent sur l'IP publique, et ne modifie un enregistrement que s'il diffère. AAAA tenus à jour aussi si la machine a une route IPv6 par défaut (`MYOWN_DDNS_IPV6=0/1` pour forcer).

Pour valider un nouveau fournisseur sans brûler les quotas Let's Encrypt, passer d'abord par le serveur **staging** (`caServer: https://acme-staging-v02.api.letsencrypt.org/directory` sous `acme:`), puis le retirer, réappliquer, **et purger le certificat staging en cache**, sinon Traefik continue de le servir :

```bash
POD=$(kubectl get pods -n kube-system -l app.kubernetes.io/name=traefik -o jsonpath='{.items[0].metadata.name}')
kubectl exec -n kube-system "$POD" -- rm -f /data/acme.json
kubectl rollout restart deployment traefik -n kube-system
```

**Changer de jeton** (rotation) : remplacer la valeur dans les deux Secrets, puis redémarrer Traefik et `dyndns` (`manuel-admin.md`).

**Port-forward box** (niveau C) — `mafreebox.freebox.fr` → Paramètres avancés → **Gestion des ports** → rediriger vers l'IP LAN du mini PC les ports listés par l'installeur : 443/tcp pour les services web (jamais 80, inutile pour DNS-01), plus ceux de LiveKit et Mailu s'ils sont installés.

**Vérification** :

```bash
dig +short A <sous-domaine> @<serveur DNS du fournisseur>   # résolution DNS publique
echo | openssl s_client -connect <IP mini PC>:443 -servername <sous-domaine> 2>/dev/null | openssl x509 -noout -issuer
```

**SSO vers les hostnames publics** — pour qu'une connexion SSO externe aboutisse (pas juste que la page charge), deux étapes supplémentaires par service intégré (Vaultwarden, Nextcloud, Immich, Tuwunel, Jellyfin) :

- **DNS split-horizon d'abord** (`gitops/bootstrap/coredns-custom.yaml`, bloc `myown.override`) : sans ça, les appels serveur-à-serveur vers Authentik sortiraient par la box pour revenir dessus. Réappliquer + `kubectl rollout restart deployment coredns -n kube-system`.
- Basculer `authority`/`discoveryuri`/`issuer_url` de chaque service vers `authentik.<domaine>` (jamais `myown-authentik.local` — Authentik reflète le `Host` de la requête de découverte dans la redirection de connexion elle-même). **Jamais `server_name` pour Tuwunel** — seuls `issuer_url`/`callback_url`.
- Ajouter (pas remplacer, sauf Tuwunel dont `callback_url` est un champ unique) une entrée `redirect_uris` par blueprint Authentik pour le nouveau callback public.

Voir `notes-techniques.md`, section "Migration SSO vers les hostnames publics", pour les bugs réels rencontrés par service (Vaultwarden : réassociation SQLite nécessaire ; Jellyfin : `ForceHttpsRedirect`).

**Piège critique, à ne jamais oublier sur une installation dont `root` suit un tag épinglé (mini PC)** : ne **jamais** réactiver `syncPolicy`/`selfHeal` après des tests en direct sans avoir d'abord coupé une release contenant ces corrections et fait suivre ce nouveau tag à `root` — sinon ArgoCD réécrase silencieusement tout ce qui vient d'être validé en direct dès la resynchronisation, sans que l'UI ne signale de régression (`Synced`/`Healthy` reste affiché).

## 17. LiveKit — branchement externe et TURN

Une fois le domaine réel en place (section 16), LiveKit peut être ouvert à l'extérieur pour de vrais appels multi-appareils, pas seulement un test LAN.

**1. Config applicative** — `well_known.livekit_url` (`tuwunel.toml`) et `LIVEKIT_URL` (`lk-jwt-service`) vers `livekit(-jwt).<domaine>`. Piège trouvé en conditions réelles seulement (`curl` ne le détecte pas) : `well_known.client` de `tuwunel.toml` doit *lui aussi* pointer vers l'hôte public, sinon un client externe échoue à la toute première étape ("we couldn't reach this homeserver") — `well_known.server` (fédération) reste volontairement sur le nom LAN, sujet distinct.

**2. Port-forward box supplémentaires** — en plus du 443/tcp de la section 16 :

- `7881/tcp` et `7882/udp` — média RTC direct (déjà nécessaires pour LiveKit en général, cf. section 4).
- `5349/tcp` — TURN/TLS, nécessaire dès qu'un client est derrière un NAT qui bloque la connexion directe (quasi systématique en mobile). Sans lui, les appels échouent silencieusement uniquement pour certains clients (`removing participant without connection` dans les logs `livekit-sfu`) — pas une erreur visible côté configuration.

**3. TURN et validation d'IP externe** — `gitops/apps/templates/livekit.yaml` : `livekit.turn.enabled: true` (réutilise le certificat Let's Encrypt déjà émis, via `livekit-turn-cert-sync`, aucune émission supplémentaire) et `rtc.skip_external_ip_validation: true` — nécessaire dès que la box ne supporte pas le hairpin NAT en UDP (fréquent, indépendant du support hairpin TCP déjà utilisé pour HTTPS) : sans ce flag, LiveKit annonce des IP internes non routables au lieu de la vraie IP publique pourtant correctement détectée via STUN. Détail complet (pourquoi, logs à l'appui) dans `notes-techniques.md`.

**4. `livekit-turn-cert-sync`** (`gitops/apps/templates/livekit-turn-cert-sync.yaml`) — entièrement automatique une fois synchronisé par ArgoCD, aucune étape manuelle : `CronJob` quotidien qui extrait le certificat wildcard directement depuis l'`acme.json` de Traefik et le republie en `Secret` dans `livekit`.

**Prérequis côté Tuwunel : un `server_name` public.** Avec un `server_name` en `.local` (TLD réservé), les appels Element Call échouent sur mobile (appli Element X et navigateur mobile) avec `MISSING_MATRIX_RTC_TRANSPORT`, alors que le PC fonctionne et que toute l'infrastructure ci-dessus est correcte. Le blocage a disparu avec la migration de `server_name` vers `<domaine>` (2026-08-23), sans aucun changement côté LiveKit. Investigation et résolution dans `notes-techniques.md`.

## 18. Watchdog de remédiation automatique

Pertinent à partir du vrai déploiement (mini PC, k3s bare-metal) — cible directement le service `k3s`, pas k3d. Volontairement **hors GitOps** (service systemd sur l'hôte, pas un manifeste k8s — cf. `architecture.md` §6 pour le raisonnement de dépendance circulaire, même famille que le VPN WireGuard).

```bash
scripts/watchdog-setup.sh
```

Nécessite `sudo` de façon interactive (unités systemd, `/var/lib/myown-watchdog/`, redémarrage de `k3s`) — à lancer directement dans votre terminal. Installe `scripts/watchdog-check.sh` vers `/usr/local/bin/myown-watchdog-check.sh`, plus `myown-watchdog.timer` (déclenche un contrôle toutes les 60s par défaut) et `myown-watchdog.service` (`Type=oneshot`, pas un démon).

Vérifie l'API k3s (`k3s kubectl get --raw /healthz`) ; après 3 échecs consécutifs, redémarre automatiquement `k3s.service` — plafonné à 3 tentatives par heure au-delà desquelles le watchdog abandonne plutôt que de boucler indéfiniment. Notifie le salon Matrix `#etat-du-systeme` (bot de MyOwn, identifiants lus dans le Secret `tuwunel/tuwunel-bot` au moment de l'envoi — aucun secret sur l'hôte) une fois le cluster de nouveau joignable — les notifications sont mises en file localement (`/var/lib/myown-watchdog/pending-notifications`) et retentées à chaque contrôle tant que Tuwunel n'est pas joignable, puisqu'il tourne lui-même dans le cluster surveillé (même angle mort que celui déjà assumé pour Uptime Kuma).

Réglable via `MYOWN_WD_THRESHOLD`, `MYOWN_WD_MAX_REMEDIATIONS_PER_HOUR`, `MYOWN_WD_INTERVAL` (voir l'en-tête du script). Vérification :

```bash
journalctl -t myown-watchdog -f
sudo systemctl status myown-watchdog.timer
```

## 19. Mailu — vérifier la clé DKIM, pas seulement la publier

**Piège réel déjà rencontré** (2026-09-07) : un enregistrement DNS DKIM publié ne veut pas dire qu'une clé privée existe réellement sur le volume persistant de Mailu — le bouton "Generate keys" de l'admin (ou l'appel API équivalent) peut avoir été cliqué à un moment donné puis la clé perdue (recréation de volume, etc.) sans qu'aucune erreur ne le signale ; chaque envoi part alors silencieusement non signé. Voir `notes-techniques.md` pour l'investigation complète.

Après le premier déploiement de Mailu (et à chaque fois qu'un doute existe sur la signature DKIM), lancez, dans l'ordre :

```bash
# 1. Active l'API admin de Mailu si ce n'est pas déjà fait — voir le bloc
#    admin.extraEnvVars de gitops/apps/templates/mailu.yaml (API_TOKEN, Secret
#    mailu/mailu-secrets du cluster).
export MAILU_API_TOKEN=$(kubectl get secret mailu-secrets -n mailu -o jsonpath='{.data.API_TOKEN}' | base64 -d)

# 2. Génère la clé si absente, la relit pour de vrai depuis le disque avant
#    de la considérer valide, affiche l'enregistrement DNS exact à publier.
python3 scripts/mailu-dkim-setup.py <domaine>
```

Le script n'écrit rien côté DNS lui-même. Publiez-la avec `scripts/gandi-mail-dns-setup.sh` si votre DNS est chez Gandi : `MYOWN_VPS_IP=<IPv4 du VPS> MYOWN_DKIM_PUBKEY=<contenu de p=> KUBECTL="sudo k3s kubectl" scripts/gandi-mail-dns-setup.sh` (domaine et jeton Gandi lus dans le cluster). Chez un autre fournisseur, créez les mêmes enregistrements à la main. Vérifiez la propagation avant de faire confiance à la signature :

```bash
dig +short TXT dkim._domainkey.<domaine>
```

**Promotion d'un compte SSO en admin Mailu** — fait pour les membres de `myown-admins` par `scripts/myown-admin.py sync --apply` (`manuel-admin.md`) ; à la main, même API, même contournement du ForwardAuth : le compte bootstrap `admin@<domaine>` (chart `initialAccount`) est le seul admin par défaut, complètement déconnecté de l'identité SSO. Une fois qu'un utilisateur s'est connecté au moins une fois via SSO (mailbox auto-provisionnée par `proxyAuth`) :

```bash
python3 scripts/mailu-promote-admin.py <prénom.nom>@<domaine>
```

Idempotent — ne fait rien si le compte est déjà admin, échoue explicitement si le compte n'existe pas encore (pas encore connecté via SSO).

## 20. Pi-hole — DNS filtrant pour tout le foyer

Pertinent à partir du vrai déploiement (mini PC). Volontairement **hors GitOps et hors k3s** — conteneur Docker sur l'hôte, pas un manifeste k8s (cf. `architecture.md` §6 : le DNS de toute la maison ne doit pas dépendre de la santé du cluster, même raisonnement de dépendance circulaire que le VPN WireGuard et le watchdog). Nécessite Docker (nouvelle dépendance sur l'hôte, indépendante du containerd embarqué de k3s) :

```bash
sudo apt-get update
sudo apt-get install -y ca-certificates curl
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo "$VERSION_CODENAME") stable" | sudo tee /etc/apt/sources.list.d/docker.list
sudo apt-get update
sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
sudo systemctl enable --now docker
```

Puis, avec le domaine de l'installation :

```bash
MYOWN_DOMAIN=<domaine> scripts/pihole-setup.sh
```

Nécessite `sudo` (gestion de conteneur, répertoire de données sous `/opt`) — à lancer directement dans votre terminal. Idempotent : un second passage ne recrée pas le conteneur, mais réapplique toujours les overrides DNS locaux (utile après un `git pull` qui ajoute un nouveau service public).

**Piège réel rencontré au premier déploiement** : `systemd-resolved` occupe par défaut le port 53 sur Ubuntu (stub listener, `127.0.0.53`/`127.0.0.54`) — sous Linux, un bind en wildcard (`0.0.0.0:53`, ce que fait Docker en mode bridge avec un port publié) échoue en `EADDRINUSE` dès qu'une adresse spécifique est déjà bindée sur ce port, même sans recouvrement littéral. Le script détecte cette situation et corrige automatiquement (désactive le stub listener, repointe `/etc/resolv.conf` vers le fichier non-stub de `systemd-resolved`) — rien à faire manuellement, mais utile de savoir pourquoi si un diagnostic est nécessaire.

Une fois le conteneur démarré, le mot de passe admin généré est écrit hors dépôt (`~/myown-pihole-admin-password.txt` sur l'hôte cible, jamais commité) — à transférer dans le Vaultwarden admin puis supprimer.

**Garde-fou non négociable avant toute bascule réseau complète** : configurez un DNS secondaire de repli au niveau du DHCP du routeur (ex. `1.1.1.1`) en plus de l'IP de cet hôte en primaire, pour qu'une panne de Pi-hole dégrade le blocage de pub plutôt que de couper l'accès internet de toute la maison. Testez-le pour de vrai avant de considérer l'installation terminée (coupure temporaire du conteneur, vérification que la résolution continue de fonctionner sur un appareil de test).

Vérification :

```bash
dig @<IP LAN de l'hôte> github.com +short        # résolution normale
dig @<IP LAN de l'hôte> doubleclick.net +short   # doit renvoyer 0.0.0.0 (bloqué)
sudo docker logs -f pihole-myown
```

## 21. Nœud ami — copie hors machine des sauvegardes

À faire une fois l'installation en service : sans lui, une perte du disque du serveur emporte aussi toutes les sauvegardes des données. Une petite machine chez un ami (Raspberry Pi et disque USB) reçoit chaque nuit une copie chiffrée des dépôts Restic, par un tunnel WireGuard qu'elle ouvre elle-même. Elle n'a besoin ni de k3s ni de nom de domaine.

```bash
sudo scripts/noeud-ami.sh brancher                      # sur le serveur
sudo scripts/noeud-ami-installer.sh installer <conf> <dossier>   # sur le nœud ami
```

Mise en place pas à pas (matériel, choix de l'ami, préparation à la maison, test depuis l'extérieur, déménagement) : `guide-noeud-ami.md`, aussi publié sur le site d'aide. Référence technique et reprise après sinistre : `manuel-admin.md`, section « Nœud ami ».
