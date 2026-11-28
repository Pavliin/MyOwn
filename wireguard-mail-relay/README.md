# WireGuard — tunnel relais mail VPS ↔ domicile

Tunnel dédié entre le VPS façade (relais SMTP, `mail-relay-vps/`) et le
serveur qui héberge réellement les boîtes mail à la maison (Mailu). Sert
uniquement à relayer le trafic SMTP entre Postfix (VPS) et Mailu, rien d'autre.

## Pourquoi une instance séparée du VPN admin (`wireguard/`)

**Topologie inversée** : ici le **serveur WireGuard tourne sur le VPS**, pas à
la maison — le VPS a une IP publique stable, la maison est derrière le NAT
de la box, sans redirection de port pour cet usage. La maison se connecte donc en
sortant (UDP sortant uniquement, aucune redirection de port supplémentaire à
poser sur la box). C'est l'inverse exact du VPN admin (`wireguard/`),
serveur à la maison, clients qui se connectent depuis l'extérieur.

**Tunnel logiquement séparé, même si l'hôte "maison" est aujourd'hui la même
machine physique que pour le VPN admin** : le VPS est un environnement moins
sûr par nature (exposé publiquement sur le port 25/tcp) — s'il est un jour
compromis, il ne doit obtenir un accès réseau qu'au port SMTP de Mailu, jamais
à `kubectl`/ArgoCD/SSH admin. D'où une identité de clés et un sous-réseau
(`10.100.1.0/24`, port UDP `51821`) entièrement distincts du VPN admin
(`10.100.0.0/24`, port UDP `51820`).

## Où est la configuration

Nulle part dans ce dépôt. La référence côté serveur est le fichier en place sur
le VPS, `/etc/wireguard/wg-mail0.conf`, écrit et mis à jour par
`scripts/wireguard-mail-relay-setup.sh` (lancé depuis une machine qui joint le
VPS en SSH, avec un compte à `sudo` sans mot de passe, et le cluster par
`KUBECTL`). Après chaque changement, le script en copie une version dans le
Secret `myown-backup/host-config` (clé `vps--wg-mail0.conf`), compris dans la
sauvegarde des secrets : un VPS reconstruit récupère sa configuration depuis
cette copie. La config **cliente** du serveur à la maison est écrite par le
script hors du dépôt, installée à la main (`sudo` interactif), puis copiée dans
la sauvegarde par `sudo scripts/host-config-backup.sh sauver` sur ce serveur.
