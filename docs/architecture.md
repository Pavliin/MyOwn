# Dossier d'architecture

## 1. Vision

Reprendre possession de ses données et services numériques du quotidien (fichiers, photos/vidéos, mots de passe, messagerie, mail) en les auto-hébergeant, pour soi et un cercle proche (famille, amis), sans dépendre des GAFAM — y compris depuis le téléphone Android, le point d'entrée principal des fuites de données au quotidien.

## 2. Principes directeurs

| Principe | Implication concrète |
|---|---|
| Open source / libre | Toutes les briques retenues sont open source ; le code d'intégration développé pour ce projet le sera aussi |
| Léger / peu coûteux | Un seul mini PC en phase 1, coûts récurrents minimisés (un seul poste accepté : la façade mail) |
| Accessible aux non-techos | Une identité unique (SSO), une seule app par usage (pas de doublons), UX proche des standards grand public |
| Sécurisé | Chiffrement au repos et en transit, secrets gérés hors du dépôt Git, principe du moindre privilège |
| Stable | GitOps + orchestration k8s (déjà maîtrisés professionnellement), sauvegardes testées, monitoring actif |

## 3. Approche : assembler, pas réinventer

Le projet n'est pas une réécriture des briques critiques (mot de passe, mail, stockage) — ces domaines sont matures, audités et à fort coût d'erreur. Le développement custom se concentre sur la **couche d'intégration** :

- Identité unique (SSO) devant tous les services
- Automatisations inter-services (ex : notification unifiée, tri intelligent)
- IA locale (Ollama) pour des fonctions qui justifient du code maison : tri/résumé de mails, à terme d'autres automatisations
- Dashboard familial simple (état des services, accès rapides)

## 4. Vue d'ensemble

```
                         Utilisateurs (famille/amis, 4-9)
                                     │
                    Android (apps dédiées par service)
                                     │
                         Domaine (à acquérir) + DNS
                                     │
                ┌────────────────────┴────────────────────┐
                │                                          │
        VPS façade mail (~5€/mois)                 Accès direct (HTTPS)
        Postfix relay IN/OUT                        via Traefik + Let's Encrypt
        (bonne réputation IP)                                │
                │                                          │
                └──────────────► Domicile (mini PC, k3s) ◄──┘
                                     │
        ┌───────────┬───────────┬───────────┬───────────┬───────────┐
        │ Authentik  │ Vaultwarden│ Nextcloud │  Immich   │  Tuwunel  │
        │   (SSO)    │   (mdp)   │ (fichiers)│ (photos)  │(messagerie)│
        └───────────┴───────────┴───────────┴───────────┴───────────┘
                │                                          │
              Mailu                                     LiveKit
           (stockage mail)                          (appels vidéo groupe)
                │
        Ollama (tri/résumé mail, local)

        Monitoring : Prometheus + Grafana + Uptime Kuma
        Sauvegarde : Restic (chiffré) ──────────► nœud ami (offsite, WireGuard)
```

## 5. Composants applicatifs

### 5.1 Identité — Authentik

SSO/OIDC devant tous les services. Un seul compte par personne. Choisi plutôt que Keycloak pour une empreinte plus légère et une administration plus simple.

### 5.2 Mots de passe — Vaultwarden

Réimplémentation Rust légère de l'API Bitwarden. Compatible avec toutes les apps officielles Bitwarden (Android, extensions navigateur, desktop). Premier service à livrer : risque faible, valeur immédiate.

### 5.3 Fichiers, contacts, calendrier — Nextcloud

Suite complète plutôt qu'un empilement de services séparés (fichiers + Radicale/Baïkal pour contacts/calendrier) : moins de composants à opérer et à sécuriser pour un gain de légèreté marginal à l'échelle de 4-9 utilisateurs.

### 5.4 Photos / vidéos — Immich

Remplace Google Photos. ML local embarqué (reconnaissance faciale, recherche sémantique), backup automatique depuis Android très proche en UX de l'original. Pas de développement custom nécessaire ici.

### 5.5 Messagerie — Tuwunel + Element X + LiveKit

- **Tuwunel** (serveur Matrix, Rust) : successeur officiel de Conduwuit — **Conduwuit lui-même est archivé et n'est plus maintenu en amont**, découvert en préparant le déploiement de la Phase 3, donc écarté avant tout déploiement réel. Deux successeurs actifs existaient : Continuwuity (continuation communautaire, pas de SSO natif confirmé) et Tuwunel (adopté à l'échelle gouvernementale — Suisse —, staffé à temps plein, support OIDC natif déjà mergé, cohérent avec le "tout par Authentik" du reste de ce projet) ; Tuwunel retenu. Léger, adapté à un petit serveur personnel/familial, sans base Postgres séparée (RocksDB embarqué).
- **Fédération native** : condition du besoin exprimé de "discovery" avec d'autres serveurs personnels tiers (comme l'email), impossible avec WhatsApp/Signal.
- **Spaces** : équivalent Matrix des "communautés" WhatsApp.
- **LiveKit** : SFU léger pour les appels vidéo de groupe (3-4 personnes) via Element Call.
- **Element X** : client Android.

### 5.6 Mail — Mailu + façade VPS

Le composant le plus risqué techniquement (cf. §7). **Mailu** (Postfix/Dovecot/Rspamd/Roundcube, + Radicale CalDAV/CardDAV optionnel — désactivé ici, Nextcloud couvre déjà ce besoin) retenu après comparaison directe avec Mailcow : recherche de faisabilité Kubernetes menée le 2026-08-23 (`notes-techniques.md`) a confirmé Mailcow structurellement incompatible avec k3s (composant `privileged: true` + `network_mode: host` manipulant iptables, pilotage direct du socket Docker, aucun Helm chart, refus explicite des mainteneurs — issue #189/#7200), alors que Mailu dispose d'un chart Helm maintenu par l'organisation elle-même (`github.com/Mailu/helm-charts`, actif) et d'une stack sans composant privilégié ni accès au socket Docker — s'intègre directement au patron ArgoCD/k3s déjà en place pour tout le reste du projet, sans décision d'hébergement hors-cluster à trancher. Comparatif fonctionnel réel (aliases, filtres Sieve, tags, intégration carnet d'adresses Nextcloud) : parité sur alias/catch-all et filtres Sieve (UI par défaut des deux côtés) ; SOGo (Mailcow) a des tags multi-étiquettes natifs que Roundcube (Mailu) n'a pas nativement ; Mailu peut en contrepartie connecter le plugin `rcmcarddav` de Roundcube directement aux contacts Nextcloud pour l'autocomplétion, ce que SOGo ne sait pas faire (LDAP/SQL uniquement) — détail complet dans `notes-techniques.md`. Stockage réel à domicile dans les deux cas. Un VPS à bonne réputation IP (Hetzner/OVH/Scaleway, ~5€/mois) sert de façade SMTP entrée/sortie et relaie vers le domicile — seule dépense récurrente acceptée du projet.

### 5.7 IA locale — Ollama

Modèle local **Qwen3 8B**, retenu après un comparatif réel contre Mistral 7B et Llama 3.1 8B sur le tri/résumé multilingue (français/anglais/russe) et l'extraction structurée d'événements/échéances — net devant sur ce dernier point (le vrai besoin pour la création d'événements/tâches Calendrier/Tasks Nextcloud), chiffrage complet dans `notes-techniques.md`. Origine chinoise (Alibaba Cloud) acceptée en connaissance de cause malgré une préférence de départ pour une solution française, l'écart mesuré étant net. Aucune donnée ne sort du réseau local. Assistant en tâche de fond, pas de chat — principe appliqué à toute action qui modifie une donnée : l'IA propose, l'utilisateur valide (canal : bot Tuwunel), jamais d'écriture automatique silencieuse. Extension possible à d'autres automatisations une fois le socle stable.

## 6. Infrastructure & orchestration

- **k3s mono-nœud** sur le mini PC en phase 1 (base sqlite embarquée), avec bascule vers etcd embarqué prévue pour une topologie multi-nœuds ultérieure — pas de réécriture nécessaire, changement de topologie uniquement.
- **Développement** sur poste personnel via k3d/kind, miroir de la prod.
- **GitOps via ArgoCD** : déploiement piloté par ce dépôt Git, cohérent avec la pratique professionnelle de l'auteur. **ArgoCD n'est pas l'orchestrateur** — k3s l'est, et continue de faire tourner tous les services indépendamment d'ArgoCD ; ArgoCD ne fait que réconcilier l'état du cluster avec git, rien ne dépend de lui à l'exécution. Chaque déploiement MyOwn a sa propre instance ArgoCD, locale à son propre cluster — aucun mécanisme central ne peut ni ne doit déclencher une synchronisation sur l'installation de quelqu'un d'autre (cohérent avec le principe déjà posé dans `vision-long-terme.md` : chaque installation reste souveraine, pas d'opérateur central unique). Les 13 `Application` enfants restent en synchronisation automatique (`selfHeal: true`) — un `git push` sur `master` se propage au cluster de dev en quelques minutes. **Décidé mais pas encore implémenté** : à terme, distinction entre services sensibles (basculeraient en synchronisation manuelle, déclenchée par l'admin de l'installation concernée, précédée d'une annonce — cf. ci-dessous) et services d'infrastructure invisibles pour la famille (peuvent rester automatiques sans risque) :
  - **Sensibles** (impact direct sur l'usage familial) : Authentik (SSO, point d'entrée unique — une régression y bloque l'accès à tout le reste), Vaultwarden, Nextcloud, Immich, Tuwunel, LiveKit, Mailu, Jellyfin, Ollama (une fois la Phase 5 réelle).
  - **Sûrs, restent automatiques** : `monitoring` (Prometheus/Grafana, admin uniquement), `uptime-kuma`, `dyndns`, `livekit-turn-cert-sync`, `mailu-cert-sync` (outils de supervision/infra, invisibles pour la famille).
  - Ampleur exacte du passage en manuel (tout ou partiellement) non tranchée — à décider au moment de l'implémentation, une fois un usage familial réel en place.
  - **`root` (l'app-of-apps) fait exception, et reste volontairement en synchronisation manuelle dès aujourd'hui** — pas seulement pour les installations en usage familial réel. Ancienne raison documentée ici ("doit rester automatique pour continuer à découvrir les nouvelles `Application`") invalidée par la pratique réelle : `root` est aussi ce qui répercute un `git push` sur `master` vers le `spec` de chaque `Application` enfant (sources, `targetRevision`) — s'il resynchronisait tout seul, il écraserait silencieusement tout test réalisé en direct sur un enfant avant que le correctif ne soit committé (heurté pour de vrai au moins deux fois, 2026-08-15 et 2026-08-22, voir `notes-techniques.md`). Sur une installation qui suit un tag de release épinglé (mini PC), un `argocd app sync root` explicite fait de toute façon déjà partie du cycle de release à chaque fois (`scripts/pin-release.sh`) — la découverte automatique de nouvelles `Application` n'a en pratique jamais été utile sans cette étape manuelle.
- **Canal d'annonce familial** : réutilise le salon Matrix partagé `#etat-du-systeme` déjà en place pour l'alerting (`gitops/apps/templates/uptime-kuma.yaml`, `scripts/tuwunel-alertbot-setup.py`) plutôt que d'en créer un nouveau — les deux relèvent du même besoin ("que se passe-t-il avec notre système ?") du point de vue de la famille. `scripts/tuwunel-announce.py` permet de poster une annonce formatée avant un changement notable.
- **Traefik** comme reverse proxy / ingress, gestion automatique TLS via Let's Encrypt.
- **Helm charts** communautaires réutilisés quand ils existent (Nextcloud, Immich, Vaultwarden, Mailu) plutôt que des manifests réécrits from scratch.
- **Accès administrateur distant** : VPN WireGuard auto-hébergé (Phase 4) — aucune dépendance tierce (écarté volontairement : Tailscale, plus simple à poser mais qui ajoute un service de coordination propriétaire externe), aucun outil d'administration exposé directement sur internet. Déployé en service systemd sur l'hôte, volontairement **hors GitOps** (pas de `Deployment` k8s) : ce VPN sert justement à accéder au cluster pour intervenir dessus, le placer dedans créerait une dépendance circulaire (cluster en panne → VPN censé permettre d'y remédier tombe avec lui). Détail dans `wireguard/README.md`.
- **Watchdog de remédiation automatique** (Phase 4) — même raisonnement de dépendance circulaire que le VPN ci-dessus : ce mécanisme existe pour réparer le cluster quand il est en panne, donc il ne peut pas vivre dedans. Service systemd sur l'hôte (`myown-watchdog.timer`, déclenche `scripts/watchdog-check.sh`), volontairement hors GitOps. Vérifie périodiquement l'API k3s, redémarre automatiquement le service après plusieurs échecs consécutifs, avec un plafond de tentatives pour éviter une boucle infinie qui masquerait un vrai problème (dans ce cas, priorité au VPN admin, déblocage téléphonique guidé en dernier recours — cf. §11). Notifie le salon Matrix partagé `#etat-du-systeme` (même canal que l'alerting Uptime Kuma) une fois le cluster de nouveau joignable — limite assumée : comme ce salon vit dans le cluster surveillé, aucune alerte ne peut sortir pendant une panne totale, seulement après coup.
- **Pi-hole** (Phase 4) — DNS filtrant (blocage pub/trackers) pour tout le réseau familial. Même famille de raisonnement de dépendance circulaire que le VPN et le watchdog ci-dessus, mais l'enjeu est différent : ce n'est pas l'accès au cluster qui est en jeu, c'est le DNS de toute la maison — le cluster de dev a déjà été recréé plusieurs fois pendant le développement (Phase 3.5, pression disque/remapping de ports), ce qui aurait coupé le DNS du foyer entier si Pi-hole y avait tourné comme un `Deployment` k8s normal. Conteneur Docker sur l'hôte (`pihole-myown`, `scripts/pihole-setup.sh`), volontairement hors GitOps et hors k3s — nouvelle dépendance Docker sur le mini PC, indépendante du containerd embarqué de k3s. Garde-fou non négociable : DNS secondaire de repli (1.1.1.1) configuré au niveau du DHCP du routeur, pour qu'une panne de Pi-hole dégrade le blocage de pub plutôt que de couper l'accès internet de toute la maison — validé avec un vrai test (coupure du conteneur, bascule confirmée en moins d'une seconde). Overrides DNS locaux pour `*.<domaine>` (résolution directe vers l'IP LAN du mini PC) : même logique de split-horizon que `coredns-custom.yaml` côté cluster, cette fois côté réseau domestique — contourne la limite de hairpin NAT UDP de la box déjà rencontrée avec LiveKit. Pas de sauvegarde Restic dédiée : contenu quasi entièrement reproductible (config recréée à l'identique par le script, liste de blocage publique retéléchargée automatiquement) — seule perte potentielle serait une éventuelle liste blanche/noire ajoutée manuellement dans le futur, acceptée comme limitation connue plutôt qu'un pipeline de sauvegarde pour une valeur quasi nulle.

## 7. Mail : risques et mitigation

Un domicile résidentiel français est structurellement inadapté à l'envoi de mail direct :

- **Blacklist par politique** (ex. Spamhaus PBL) sur les plages IP résidentielles, indépendamment du comportement — n'affecte que l'**envoi**, pas la réception.
- **Port 25 bloqué** par la plupart des FAI résidentiels en sortie (anti-botnet).
- Aucun des deux points n'est une question légale : ce sont des mécanismes privés/techniques, pas une interdiction réglementaire.

**Mitigation retenue** : VPS façade (IP à bonne réputation par défaut) gérant l'entrée et la sortie SMTP, relayant vers le stockage réel à domicile. Compromis de confiance assumé : le VPS voit transiter le mail en clair au moment de l'envoi (SMTP n'est chiffré que saut par saut par défaut) — le choix du fournisseur (juridiction UE, RGPD) mitige ce risque par rapport à un acteur GAFAM.

## 8. Sécurité

- Secrets (mots de passe DB, tokens API, clés TLS) jamais en clair dans le dépôt Git — SOPS ou Sealed Secrets à trancher en phase d'implémentation.
- Chiffrement au repos pour les volumes de données sensibles (Vaultwarden, Nextcloud, Mailu).
- Principe du moindre privilège entre services (réseaux k8s séparés / NetworkPolicies).
- Scan de vulnérabilités des images (Trivy), cohérent avec la pratique professionnelle de l'auteur.

## 9. Sauvegarde & continuité

- Règle 3-2-1 : copie locale (mini PC) + copie chiffrée chez un ami technophile (réciprocité communautaire, sans coût récurrent). Mise en œuvre (2026-11-29) : « nœud ami » léger (Raspberry Pi + disque, sans k3s ni nom de domaine), qui appelle le serveur par un tunnel WireGuard dédié et n'expose qu'un rest-server Restic en append-only. Le serveur y copie chaque nuit ses dépôts, déjà chiffrés, sans pouvoir effacer quoi que ce soit (`manuel-admin.md`, « Nœud ami »).
- **Restic** pour les sauvegardes (snapshots, déduplication, rétention), pas Syncthing (qui répliquerait aussi les suppressions/corruptions en temps réel et n'offre pas de politique de rétention).
- Restauration à tester régulièrement (une sauvegarde non testée n'est pas une sauvegarde).

## 10. Matériel cible

- **Déploiement initial** (roadmap Phase 4, bascule infra réelle) : un mini PC (32-64 Go RAM, NVMe), single-node k3s. Budget : achat correct one-shot, coûts récurrents proches de zéro (hors VPS mail).
- **Cible à terme** : plusieurs profils de dimensionnement matériel selon le nombre d'utilisateurs (ex. 1-6 / 7-15 / 15+), à définir une fois le profil de charge réel observé en production réelle.
- **Décision détaillée (2026-08-13)** : achat en deux étapes plutôt qu'un seul — une machine minimale d'occasion pour boucler la Phase 4 sans attendre, puis la cible long terme une fois Phase 5/6 réelles (raisonnement complet, chiffrage, pistes d'achat concrètes : voir [`materiel.md`](materiel.md)).

## 11. Limites connues et risques assumés

- **Point de défaillance unique** en mono-nœud (phase 1) : accepté comme compromis de démarrage, la topologie k3s permet une évolution vers du multi-nœud sans réécriture.
- **Dépendance à la disponibilité du nœud de sauvegarde chez l'ami** : à documenter comme risque, pas de solution de repli en phase 1.
- **Responsabilité informelle** d'opérateur de service pour la famille/les amis (disponibilité, support, sécurité de leurs données) : risque assumé plutôt que traité par une procédure de continuité formelle, cohérent avec l'échelle POC (cercle proche). Mitigation : accès distant admin via VPN (voir §6) en priorité, déblocage téléphonique guidé de quelqu'un sur place en dernier recours (panne matérielle complète). À communiquer clairement à la famille/aux amis, pas seulement assumé en interne.
- **Délivrabilité mail** : la façade VPS mitige mais n'élimine pas complètement le risque de classement en spam par les gros acteurs, en particulier au démarrage d'un nouveau domaine.
