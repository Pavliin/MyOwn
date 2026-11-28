# WireGuard — accès admin distant

VPN d'accès distant pour l'administration (`architecture.md` §6/§11) : ArgoCD,
`kubectl`, SSH ne doivent jamais être exposés directement sur internet — tout
passe par ce tunnel. Volontairement **hors GitOps** : un service systemd sur
l'hôte, pas un `Deployment` Kubernetes.

**Pourquoi hors cluster** : WireGuard est un protocole UDP à point d'ancrage
unique — aucun bénéfice du modèle réplicas/LoadBalancer de k8s ici, seulement
de la friction (pod privilégié `NET_ADMIN`/`SYS_MODULE`, stratégie `Recreate`
imposée). Plus important : ce VPN sert justement à accéder au cluster pour
intervenir dessus. Le placer *dans* le cluster qu'il est censé dépanner crée
une dépendance circulaire — si le cluster est en panne, le VPN censé permettre
d'y remédier tombe avec lui.

## Où est la configuration

Nulle part dans ce dépôt, qui est le même pour toutes les installations. La
référence est le fichier en place sur le serveur, `/etc/wireguard/wg0.conf`
(clé privée du serveur, pairs autorisés), écrit et mis à jour par
`scripts/wireguard-setup.sh`, jamais édité à la main. Une copie part dans le
Secret `myown-backup/host-config` (`scripts/host-config-backup.sh`), compris
dans la sauvegarde des secrets et donc dans sa copie sur clé USB
(`manuel-admin.md`, « Sauvegarde des secrets »). Après une reprise, le script
remet la configuration en place depuis cette copie.

Les configs **clientes** (clé privée de chaque pair) ne sont gardées nulle
part : écrites par le script hors du dépôt, à transférer directement à
l'appareil de l'admin, puis à supprimer.

## Utilisation

Voir `scripts/wireguard-setup.sh` — un seul script gère à la fois
l'amorçage initial (première exécution) et l'ajout d'un nouveau pair
(exécutions suivantes), cf. l'en-tête du script pour les variables d'env.

Nécessite `sudo` de façon interactive (installation du paquet, écriture dans
`/etc/wireguard/`, activation du service) — à lancer par l'admin lui-même
dans son propre terminal, jamais par un outil automatisé.
