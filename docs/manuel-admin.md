# Manuel admin

Actions d'administration courantes, service par service. Pour l'installation
initiale, voir [`manuel-installation.md`](manuel-installation.md) ; pour le
détail technique et l'historique des bugs réels rencontrés, voir
[`notes-techniques.md`](notes-techniques.md) — ce document-ci reste
volontairement au niveau des gestes du quotidien.

**Convention** : tous les mots de passe cités ci-dessous sont **stables**
(fixés une fois pour toutes, pas régénérés à chaque déploiement). Ils vivent
dans des Secrets du cluster, jamais dans le dépôt. Ils se lisent dans le coffre
Vaultwarden, organisation « MyOwn — administration », remplie par
`myown-admin coffre`, ou sur le serveur :

```bash
kubectl get secret <secret> -n <namespace> -o jsonpath='{.data.<clé>}' | base64 -d; echo
```

ArgoCD, Grafana et l'admin Uptime Kuma ne sont **jamais** accessibles
depuis internet : uniquement depuis le réseau de la maison ou via le VPN
d'administration (WireGuard) — choix délibéré, pas un oubli. (Les pages
d'administration de Nextcloud, Immich, Mailu… font partie de leur application,
accessible publiquement mais derrière la connexion SSO.)

## Accès aux outils réservés au LAN

Chaque outil a son nom dans le domaine, résolu à la maison par Pi-hole —
plus rien à ajouter dans `/etc/hosts` :

| Outil | Adresse |
|---|---|
| ArgoCD | `https://argocd.<domaine>` |
| Grafana | `https://grafana.<domaine>` |
| Admin Uptime Kuma | `https://uptime.<domaine>` |

Depuis internet, ces noms existent (le DNS public couvre tout le domaine)
mais Traefik répond **403** : seules les adresses du réseau local, du VPN
d'administration et des pods sont acceptées (valeur `adminSourceRanges` de
l'installation). **Hors de la maison, pas encore d'accès par ces noms** : la
configuration client WireGuard ne fait passer que le sous-réseau du tunnel,
sans DNS — ces noms se résolvent donc vers l'adresse publique et reçoivent
**403**. Il faudra faire passer l'adresse du mini PC dans le tunnel et utiliser
Pi-hole comme DNS (`scripts/wireguard-setup.sh`, à faire). En attendant, à
distance : `kubectl port-forward` via SSH dans le tunnel.

La page d'état publique, `https://status.<domaine>`, ne montre que l'état
des services — l'administration d'Uptime Kuma n'y est pas accessible.

## Enrôlement — ajouter un utilisateur

1. **Authentik** (`https://authentik.<domaine>/if/admin/`) → Répertoire →
   Utilisateurs → Créer. Si un accès Mailu est prévu, saisir directement
   l'email définitif en `@<domaine>` — le changer plus tard demande une
   manipulation admin en plus (voir Mailu ci-dessous). **Username : un seul
   mot, sans espace** (ex. `prenomnom`, pas `Prénom Nom`) — sert tel quel
   d'identifiant Tuwunel/LiveKit à la première connexion SSO, voir la section
   Tuwunel ci-dessous si ce point est raté. **Groupe : `myown-famille`**
   (onglet Groupes du compte → Ajouter à un groupe existant). Sans lui, la
   personne se connecte à Authentik mais chaque service lui répond « Accès
   refusé » : seuls `myown-famille` et `myown-admins` ouvrent les
   applications. À ne pas confondre avec le groupe `famille` de Nextcloud
   (étape 4).
2. Générer un **lien de récupération** pour ce compte (jamais choisir le mot
   de passe à sa place) et le transmettre à la personne.
3. Elle définit son propre mot de passe via ce lien, puis se connecte en SSO
   à chaque service — le compte s'y crée automatiquement à la première
   connexion.
4. **Après sa première connexion à Nextcloud**, l'ajouter au groupe
   `famille`. Sans quoi le dossier partagé **Mediatheque** (et donc l'ajout
   de contenu à Jellyfin) lui reste invisible, et ni elle ni le reste de la
   famille ne se voient pour partager : chaque compte ne voit que les membres
   de ses groupes (`notes-techniques.md`). Le compte SSO a un
   identifiant opaque, à retrouver d'abord (voir la section Nextcloud) :

   ```bash
   occ user:list
   occ group:adduser famille <identifiant>
   ```

5. Vérifier ces cas particuliers après le premier login :

   | Service | Point d'attention |
   |---|---|
   | Mailu | Refuse la connexion tant que l'email Authentik n'est pas en `@<domaine>` (erreur avec `domain=...`). |
   | Tuwunel | Connexion refusée (« User ID is not available ») si le username Authentik contient une espace ou un accent — voir la section Tuwunel. |
   | Tous | Le compte SSO créé n'a **pas** les droits admin — normal pour un utilisateur. Un admin se nomme par le groupe `myown-admins` (section suivante). |

   Les places d'admin « premier arrivé » d'Immich et de Tuwunel sont prises
   à l'installation par des comptes techniques : rien à surveiller pour les
   comptes suivants.

6. Envoyer le [fichier de favoris](https://aide.<domaine>/downloads/myown-favoris.html){: download="myown-favoris.html" }
   et le lien du [manuel utilisateur](manuel-utilisateur.md) — ou simplement
   le lien de [l'accueil](https://aide.<domaine>), qui pointe déjà vers
   les deux.

## Comptes et droits d'admin (`myown-admin`)

Être admin de MyOwn, c'est être membre du groupe Authentik **`myown-admins`**
(super-utilisateur Authentik, admin Jellyfin à la connexion suivante). Pour
Nextcloud, Immich, Tuwunel et Mailu, le groupe ne suffit pas : la commande
`sync` y reporte les droits. Conception : `installation-utilisateur.md`,
« Modèle de gestion des comptes admin ».

Toutes les commandes se lancent **sur le serveur**, dans le dépôt cloné :

```bash
python3 scripts/myown-admin.py <commande>
```

| Besoin | Commande |
|---|---|
| Voir qui manque ou a de trop des droits d'admin | `sync` (rien n'est changé) |
| Les corriger | `sync --apply` |
| Remettre le coffre à jour (nouveau service, restauration, après un retrait) | `coffre` |
| Recréer son compte ou un lien de mot de passe, reprendre les comptes techniques | `init` (rejouable) |

**Ajouter un co-admin** : l'ajouter au groupe `myown-admins` dans Authentik
(Répertoire → Groupes), lui demander une connexion à chaque service, puis
`sync --apply`. **En retirer un** : le sortir du groupe, puis `sync --apply`.
Un membre qui ne s'est jamais connecté à un service y est signalé « pas
encore de compte » : relancer `sync --apply` après sa connexion.

**Le coffre** est l'organisation Vaultwarden dont le nom contient « MyOwn »,
avec deux collections, **Administration** (comptes d'admin, mot de passe de
la sauvegarde des secrets) et **Infrastructure** (tout le reste). À créer
une fois dans Vaultwarden (Nouvelle organisation, puis les deux
collections). `coffre` demande la **clé d'API personnelle** (Paramètres →
Sécurité → Clés → Clé d'API : `client_id` en `user.…`, pas celle de
l'organisation) puis le mot de passe maître, sans jamais les afficher ni les
écrire. Les entrées viennent du cluster, qui reste la référence : une entrée
modifiée à la main dans le coffre est réécrite à la relance suivante.

**Remettre les clés** à un nouveau propriétaire, en trois temps :

1. Préparateur : `transfert ajout --email <adresse>`. Le nouveau propriétaire
   ouvre le lien affiché, se connecte une fois à chaque service, crée son
   coffre ; le préparateur l'invite dans l'organisation (rôle
   **Propriétaire**) puis le **confirme** (Membres → ⋮ → Confirmer — sans
   serveur mail, l'invitation est acceptée d'office et seule la
   confirmation lui ouvre l'organisation).
2. Nouveau propriétaire, sur le serveur : `transfert verifier` (sa propre
   clé d'API et son mot de passe maître). Rien n'est retiré tant que cette
   vérification n'a pas réussi.
3. Préparateur : `transfert retrait --preparateur <son nom d'utilisateur>`.
   Son compte est désactivé (jamais supprimé), ses droits retirés, et tous
   les identifiants d'admin régénérés. Puis, comme la commande le rappelle :
   le nouveau propriétaire le retire de l'organisation et relance `coffre` ;
   retirer ses clés SSH et pairs WireGuard ; remplacer les copies hors
   machine de la sauvegarde des secrets.

Une commande interrompue se relance telle quelle : elle reprend où elle
s'était arrêtée.

## Authentik — identité (SSO)

- **Admin** : `https://authentik.<domaine>/if/admin/`
- **Compte de secours** (bootstrap, à utiliser si plus aucun admin ne peut se
  connecter) : utilisateur `akadmin`, identifiants dans le Secret
  `authentik/authentik-secrets`
  (`AUTHENTIK_BOOTSTRAP_EMAIL` / `AUTHENTIK_BOOTSTRAP_PASSWORD`).
- **Actions courantes** : créer/désactiver un utilisateur (Répertoire →
  Utilisateurs), générer un lien de récupération, modifier l'email d'un
  compte (nécessaire avant sa première connexion à Mailu).
- Les intégrations SSO (Vaultwarden, Nextcloud, Immich, Tuwunel, Jellyfin,
  Mailu) sont définies par blueprint dans
  `gitops/manifests/authentik-blueprints/` (en clair, rendus avec le domaine)
  — jamais à la main dans l'UI. Leurs secrets OIDC sont dans le Secret
  `authentik/authentik-sso-clients`, dérivés de ceux des services par
  `scripts/lib/cluster-secrets.py`.
- **Changer un secret OIDC** (secret exposé, par exemple) : supprimer le
  secret côté service (pour Immich, le Secret `immich/immich-oauth-config`)
  et la clé `<SERVICE>_CLIENT_SECRET` de `authentik/authentik-sso-clients`,
  puis relancer `cluster-secrets.py ensure` : il génère une nouvelle valeur
  et la recopie côté Authentik, sans l'afficher. Redémarrer
  `authentik-worker` (le secret y arrive par variable d'environnement), puis
  `ak apply_blueprint mounted/cm-authentik-blueprint-<service>-sso/<service>-sso.yaml`
  dans le worker — chemin relatif à `/blueprints` : un chemin absolu est
  ignoré sans erreur. Redémarrer enfin le service. Pour vérifier sans
  afficher le secret, comparer les empreintes SHA-256 des deux côtés.
- La récupération en libre-service (identification + TOTP) exige que
  l'utilisateur ait déjà un authentificateur configuré — sans quoi le flow
  refuse délibérément (`not_configured_action: deny`, pas de contournement
  silencieux). Un lien admin-généré reste le seul recours pour un compte
  sans TOTP (voir `notes-techniques.md`).
- **Comptes créés par erreur par la récupération** (faille corrigée le
  2026-12-09, voir `notes-techniques.md`) : un compte sans groupe dont
  l'email n'est pas une adresse (ou n'est pas celle de la personne), créé
  via `myown-recovery-flow`, est un doublon. Hors de `myown-famille`, il
  n'ouvre plus aucun service. Avant de le désactiver,
  vérifier ce que la personne y a mis (Nextcloud crée un compte à part au
  premier passage), le récupérer, puis lui envoyer un lien de récupération
  pour son vrai compte et lui rappeler son identifiant (l'email `@<domaine>`
  fonctionne aussi à l'écran de connexion).
- **Modifier un flow à chaud** (`ak shell`) : le plan calculé est en cache.
  Pour un visiteur non connecté, supprimer la clé
  `goauthentik.io/flows/planner/<pk du flow>#None`, sinon l'ancien plan
  continue de servir jusqu'à son expiration.
- **Passkeys** (blueprint `passkeys`) : connexion sans mot de passe,
  facultative, à côté du mot de passe : par l'autoremplissage du champ
  identifiant, ou par le bouton « Utiliser une clé de sécurité » (flow
  `myown-passkey-login`). L'utilisateur l'enregistre lui-même
  (Paramètres → Identifiants → Appareils de MFA → S'inscrire → WebAuthn device). Pour une passkey perdue (téléphone volé,
  par exemple) : Répertoire → Utilisateurs → l'utilisateur → onglet des
  appareils MFA, supprimer l'appareil WebAuthn. Une passkey enregistrée
  avant ce blueprint (sans « resident key ») ne sert pas à la connexion
  sans identifiant : la supprimer et la refaire.
- **Double authentification à la connexion : pour les admins seulement.**
  L'étape MFA par défaut du flow de connexion reste liée mais désactivée par
  la politique `myown-login-mfa-disabled` (blueprint `login-mfa-optional`) ;
  ne pas supprimer la liaison à la main, un blueprint par défaut d'Authentik
  peut la recréer sans la politique. Les membres de `myown-admins` et
  `akadmin` passent par l'étape `myown-admin-mfa-validation` : code TOTP ou
  clé de sécurité, au plus toutes les 12 heures par navigateur. Un admin sans
  appareil doit en enregistrer un à sa prochaine connexion (garder une
  application TOTP sur le téléphone, par exemple Aegis). Appareil perdu :
  Répertoire → Utilisateurs → l'admin → appareils MFA, le supprimer depuis
  un autre compte admin, ou depuis `akadmin` ; l'admin en réenregistre un à
  la connexion suivante.
- **Appliquer un blueprint modifié** (après la synchronisation de `root`) :
  `kubectl -n authentik exec deploy/authentik-worker -- ak apply_blueprint
  mounted/cm-authentik-blueprint-<nom>/<nom>.yaml`.

## ArgoCD — déploiement GitOps

- **URL** : `https://argocd.<domaine>` (LAN/VPN uniquement)
- **Mot de passe** : Secret `argocd/argocd-initial-admin-secret` →
  `password` (utilisateur `admin`)
- La page d'accueil liste toutes les `Application` — vert
  (`Synced`/`Healthy`) = tout va bien. `root` (l'app-of-apps) reste
  volontairement en **synchronisation manuelle**, précédée d'une annonce
  dans le salon `#etat-du-systeme` pour les services sensibles à la famille
  (`scripts/tuwunel-announce.py`).
- **Déployer une nouvelle release** sur le mini PC (une fois la release
  coupée et sa PR fusionnée, voir `CLAUDE.md`, section Releases) : pointer
  `root` sur le nouveau tag puis le synchroniser — toutes les `Application`
  enfants, secrets compris, suivent automatiquement :

  ```bash
  kubectl patch application root -n argocd --type merge \
    -p '{"spec":{"source":{"targetRevision":"vX.Y.Z"}}}'
  argocd app sync root
  ```

  **Si la release modifie un blueprint Authentik** (fichiers de
  `gitops/manifests/authentik-blueprints/`), ne pas attendre : Authentik ne
  le réapplique qu'au prochain passage de sa tâche de découverte, pas au
  redémarrage du worker. L'appliquer à la main, chemin relatif à
  `/blueprints` :

  ```bash
  kubectl -n authentik exec deploy/authentik-worker -- \
    ak apply_blueprint mounted/cm-authentik-blueprint-<nom>/<nom>.yaml
  ```

- Ne jamais réactiver `selfHeal` sur une `Application` après un test en
  direct sans que la correction testée soit dans le tag suivi par `root` :
  ArgoCD réécraserait silencieusement le correctif en affichant toujours
  `Synced`/`Healthy`.

## Grafana — métriques du cluster

- **URL** : `https://grafana.<domaine>` (LAN/VPN uniquement)
- **Mot de passe** : Secret `monitoring/monitoring-secrets` →
  `admin-password`
- ~29 tableaux de bord préconfigurés (menu **Dashboards**), rien à
  configurer.

## Vaultwarden — mots de passe

- **Panneau admin** : `https://vaultwarden.<domaine>/admin`, depuis le LAN
  ou le VPN d'admin seulement (plages `adminSourceRanges`) ; 403 ailleurs.
  Sans plages configurées, passer par le cluster :
  `kubectl -n vaultwarden port-forward svc/vaultwarden 8080:80` puis
  `http://localhost:8080/admin`.
- **Jeton** : Secret `vaultwarden/vaultwarden-secrets` →
  `ADMIN_TOKEN`
- **Actions courantes** : inviter/désactiver un compte, diagnostics serveur.
  Impossible de récupérer le mot de passe maître d'un utilisateur ni de
  déverrouiller son coffre (chiffrement zero-knowledge, volontaire).

## Nextcloud — fichiers, agenda, contacts

- **Compte admin local** : Secret `nextcloud/nextcloud-secrets` →
  `NEXTCLOUD_USERNAME` / `NEXTCLOUD_PASSWORD` (à garder en secours, en plus
  du SSO).
- **Identifiant interne d'un compte SSO** : les comptes provisionnés par
  `user_oidc` ont un identifiant opaque (pas l'email) — utile à connaître
  pour aider un utilisateur à relier son carnet d'adresses dans Mailu (voir
  la section Mailu du manuel utilisateur) :

  ```bash
  occ user:list
  ```

- **Actions via `occ`** (`kubectl exec` dans le pod Nextcloud) :

  ```bash
  # Gestion du dossier familial partagé
  occ groupfolders:create Mediatheque
  occ groupfolders:group <id> famille

  # Domaines de confiance : vérifier l'index déjà utilisé avant d'écrire,
  # occ écrase l'entrée existante à cet index plutôt que d'en ajouter une.
  occ config:system:get trusted_domains
  occ config:system:set trusted_domains <index> --value=<domaine>
  ```

- **Tâches de fond (cron)** : un conteneur `nextcloud-cron` du pod lance
  `cron.php` toutes les 5 minutes (rafraîchissement des abonnements d'agenda,
  rappels, corbeille, versions…). Pour vérifier qu'il tourne :

  ```bash
  occ config:app:get core backgroundjobs_mode   # doit afficher « cron »
  occ config:app:get core lastcron              # horodatage Unix, < 5 min
  occ background-job:list --limit=20            # last_run récents, pas 1970
  kubectl logs -n nextcloud deploy/nextcloud -c nextcloud-cron
  ```

  Dans l'interface, Paramètres d'administration → Paramètres de base →
  Tâches de fond : « Cron » doit être coché, avec une dernière exécution de
  moins de 5 minutes. Pour forcer une tâche précise tout de suite (par
  exemple un abonnement) : `occ background-job:execute <id> --force-execute`,
  l'identifiant venant de `occ background-job:list --class=<classe>`.
- Toute commande `occ` lancée via `kubectl exec` s'exécute en `root`, pas en
  `www-data` — penser à `chown -R www-data:www-data` après toute action qui
  touche des fichiers sur le volume.

### Compte de démonstration

Pour essayer une appli, faire des captures d'écran ou passer l'examen d'un
store : un seul compte **local** à Nextcloud, jamais un compte
Authentik, avec uniquement des données fictives.

```bash
# Seul dans son groupe : il ne voit alors aucun compte de la famille.
# Le mot de passe est demandé, il n'apparaît pas dans la commande.
occ user:add --display-name="Camille Martin" --group=demo demo

# Sans limite, ce compte partagé pourrait remplir le disque du serveur.
occ user:setting demo files quota '1 GB'
```

Se connecter ensuite une fois avec ce compte sur le site de Nextcloud
(formulaire identifiant et mot de passe, pas le bouton Authentik), et y ajouter
les événements et tâches fictifs. **À faire avant de créer le mot de passe
d'application** : si une appli se connecte la première, l'agenda par défaut n'est
jamais créé (`notes-techniques.md`).

```bash
# Mot de passe d'application à donner aux testeurs. Il s'affiche une seule
# fois : le ranger aussitôt dans Vaultwarden. Valider à vide quand le mot
# de passe du compte est demandé.
occ user:auth-tokens:add --name=testeurs demo
```

- **Ne pas l'ajouter à `famille`** et ne rien partager avec lui.
- Donner aux testeurs le **mot de passe d'application**, jamais celui du
  compte : il ne permet ni de changer le mot de passe, ni d'en créer un
  autre. Il donne en revanche accès en écriture à toutes les données du
  compte : un testeur peut modifier ou effacer celles des autres.
- Dans l'appli : « Autre serveur, ou connexion par mot de passe », puis
  l'adresse du serveur, `demo` et le mot de passe d'application.
- Fin des essais : `occ user:auth-tokens:list demo`, puis
  `occ user:auth-tokens:delete demo <id>`. Le compte reste, l'accès des
  testeurs est coupé.

## Immich — photos et vidéos

- Le premier compte (admin d'office) est un **compte technique**,
  `immich-admin@<domaine>`, créé à l'installation (mot de passe dans le
  coffre). Les admins de MyOwn reçoivent les droits par `myown-admin sync`.
  Installations antérieures à l'étape 5 : ce premier compte est le vôtre.
- Réglages admin (gestion des utilisateurs, tâches de reconnaissance
  faciale/recherche sémantique) directement dans l'interface, menu
  Administration.

## Tuwunel — messagerie

- Le tout premier compte enregistré est admin du serveur : c'est le bot
  (`@alertbot`), inscrit à l'installation. Être admin, c'est être membre du
  salon d'administration (`#admins`), où des commandes serveur s'envoient
  comme des messages (voir la documentation Tuwunel). `myown-admin sync`
  y fait entrer les membres de `myown-admins` et en fait sortir les autres.
- **Première connexion refusée avec « User ID is not available »** : le
  username Authentik contient une espace, un accent ou un autre caractère
  non permis dans un ID Matrix. Le corriger en un seul mot, puis refaire la
  connexion.
- **Identifiant Matrix illisible** (`@ai2f-xt4jrh-vxtx:<domaine>` au lieu de
  `@prenomnom:<domaine>`) : même cause, sur un compte créé avant le réglage
  `unique_id_fallbacks = false`. Tuwunel mémorise le lien entre le compte
  Authentik et cet identifiant : corriger le username ne suffit pas, il faut
  aussi supprimer le lien.
  1. Dans Authentik, vérifier que le username est un seul mot, et qu'aucun
     compte Matrix d'une autre personne ne porte déjà ce nom : Tuwunel y
     connecterait l'utilisateur directement.
  2. Déconnecter l'utilisateur de toutes ses applications Element.
  3. Dans le salon `#admins`, avec l'identifiant illisible complet :

     ```text
     !admin query oauth delete @<id-illisible>:<domaine> --force
     ```

  4. Refaire la connexion SSO : elle crée un **nouveau** compte Matrix au bon
     nom. Salons et messages ne suivent pas, il faut réinviter la personne.
     L'ancien compte reste orphelin, à désactiver une fois le nouveau vérifié.

  Pour repérer d'autres comptes dans ce cas, envoyer dans `#admins` :

  ```text
  !admin users list-users
  !admin query oauth list-users
  ```

  La première liste donne les comptes actifs, la seconde ceux liés à
  Authentik. Chaque nom de la seconde doit correspondre au username d'un
  compte Authentik.

  Détail du mécanisme : `notes-techniques.md`.
- **Salon `#etat-du-systeme` rejoint automatiquement** (`auto_join_rooms`
  dans `tuwunel.toml`, depuis 2026-09-16) : rien à faire à l'enrôlement, la
  première connexion SSO y ajoute le compte tout seul. Ne s'applique
  qu'aux comptes créés **après** l'activation de ce réglage — un compte déjà
  existant avant cette date doit encore rejoindre via le lien `matrix.to`
  donné dans `manuel-utilisateur.md`, ou être invité à la main
  (`POST /_matrix/client/v3/rooms/{roomId}/invite` avec le token de
  `alertbot`).
- Sauvegarde/restauration : voir `notes-techniques.md` (même mécanisme
  Restic que Vaultwarden, base RocksDB embarquée).

## Jellyfin — films et musique

- Le compte SSO créé à la première connexion n'a pas les droits admin par
  défaut — pour les donner au vôtre : voir `manuel-installation.md`,
  section 13.
- **Compte admin local de secours** : utilisateur `admin`, mot de passe dans le
  Secret `jellyfin/jellyfin-secrets` → `ADMIN_PASSWORD`.
- Ajout de contenu : toujours via le dossier **Mediatheque** de Nextcloud,
  jamais d'upload direct dans Jellyfin.

## Mailu — courrier électronique

- **Panneau admin** : `https://mailu.<domaine>/admin`, avec votre
  propre compte SSO — à condition qu'il ait été promu admin. Tout
  `mailu.<domaine>` passe par Authentik : le compte bootstrap ne peut
  pas s'y connecter par cette adresse. Les membres de `myown-admins` sont
  promus par `myown-admin sync --apply` (après leur première connexion SSO,
  qui crée leur boîte). Pour un autre compte, à la main :

  ```bash
  export MAILU_API_TOKEN=$(kubectl get secret mailu-secrets -n mailu -o jsonpath='{.data.API_TOKEN}' | base64 -d)
  python3 scripts/mailu-promote-admin.py <email>@<domaine>
  ```

- **Compte de secours** (bootstrap) : `admin@<domaine>`, mot de passe
  dans le Secret `mailu/mailu-secrets` →
  `initial-account-password`. Joignable uniquement en contournant
  l'Ingress public (`kubectl port-forward` vers `mailu-admin`), pas via
  l'adresse ci-dessus.
- **Actions courantes** : gestion des domaines/alias, consultation des
  files d'attente et du filtrage anti-spam.
- **DKIM** : la clé privée vit sur le volume persistant de Mailu
  (`/dkim/<domaine>.dkim.key`), **pas** dans un Secret du cluster — un
  enregistrement DNS publié ne garantit pas qu'elle existe encore. En cas
  de doute (mails classés en spam, `dkim=none` dans les en-têtes reçus) :
  `python3 scripts/mailu-dkim-setup.py <domaine>` (même `MAILU_API_TOKEN`)
  la régénère si absente et la relit depuis le disque — détail dans
  `manuel-installation.md` §19.
- Une adresse `@<domaine>` est créée automatiquement pour chaque compte
  Authentik dont l'email est déjà sur ce domaine — pas de création manuelle
  nécessaire une fois l'email corrigé côté Authentik.
- **Carnet d'adresses (rcmcarddav)** : déjà activé par défaut dans l'image
  webmail, aucun réglage admin global — chaque utilisateur ajoute sa propre
  source CardDAV en libre-service (voir le manuel utilisateur). Pas de
  preset admin possible : les identifiants Nextcloud provisionnés par
  `user_oidc` sont opaques par personne, pas substituables par un preset
  commun.
- **"Le webmail n'affiche plus le contenu des mails" après un
  rafraîchissement de session Authentik** : gotcha connu (2026-09-17,
  `notes-techniques.md`) — la session IMAP interne de Roundcube peut se
  désynchroniser. Un simple rechargement de page ne suffit pas : demander
  une **déconnexion explicite du webmail** (menu utilisateur → Déconnexion)
  puis une reconnexion.

## Uptime Kuma — supervision

- **Admin** (LAN/VPN) : `https://uptime.<domaine>` — identifiants
  dans le Secret `monitoring/uptime-kuma-admin`
  (`username` / `password`).
- **Page publique** (lecture seule, pour la famille) :
  `https://status.<domaine>`
- Ajout d'un moniteur ou modification de la page de statut : configurés via
  `scripts/uptime-kuma-setup.py` plutôt qu'à la main, pour rester
  reproductible après une recréation du cluster.

## Domaine — certificats et DynDNS

Les identifiants du fournisseur DNS vivent dans deux Secrets, créés par l'installeur et jamais commités (`manuel-installation.md` §16) : `kube-system/dns-provider-credentials` (Traefik, certificats Let's Encrypt) et `dyndns/dyndns-config` (ddns-updater).

- **État du DynDNS** : `kubectl logs -n dyndns deploy/dyndns`. Rien n'est journalisé tant que les enregistrements sont à jour ; une mise à jour ou une erreur du fournisseur apparaît en clair. Ne jamais passer `LOG_LEVEL=debug` : ce niveau affiche la configuration, jeton compris.
- **Rotation du jeton** : préparer les mêmes fichiers qu'à l'installation (`dns.env`, `ddns.json`), puis remplacer les deux Secrets et redémarrer leurs consommateurs. La configuration DynDNS se régénère avec le domaine : le plus simple est de supprimer `dyndns-config` et de relancer l'installeur avec `MYOWN_DDNS_CREDENTIALS_FILE=ddns.json`, qui ne recrée que ce qui manque (il garde le niveau C en place).

```bash
kubectl create secret generic dns-provider-credentials -n kube-system --from-env-file=dns.env \
  --dry-run=client -o yaml | kubectl apply -f -
kubectl rollout restart deployment traefik -n kube-system
kubectl delete secret dyndns-config -n dyndns
MYOWN_DDNS_CREDENTIALS_FILE=ddns.json scripts/install.sh
kubectl rollout restart deployment dyndns -n dyndns
```

Supprimer les deux fichiers ensuite.

### Certificats : vérifier, et que faire quand ça échoue

Traefik est le seul client ACME : il obtient et renouvelle (30 jours avant l'échéance) le certificat Let's Encrypt. Mailu (IMAPS, SMTPS) et LiveKit (TURN/TLS) en veulent un fichier : un CronJob quotidien par service (`mailu-cert-sync`, `livekit-turn-cert-sync`, 05h05 et 05h10, namespace `kube-system`) le copie depuis Traefik dans leur Secret. LiveKit ne le relit qu'au démarrage : il est redémarré quand le certificat change (quelques secondes de coupure, tous les deux mois environ).

```bash
scripts/certs-status.sh <domaine>                      # certificats de Traefik, Secrets publiés, certificats servis
KUBECTL="ssh <hôte> sudo k3s kubectl" scripts/certs-status.sh   # sur un serveur distant
kubectl get jobs -n kube-system | grep cert-sync       # un Job « Failed » est le signal
kubectl logs -n kube-system job/<job>                  # ce qui a été refusé, et pourquoi
```

Le Job échoue (jamais en silence) dans quatre cas, et ne touche alors pas à un certificat encore valide :

| Code | Sens | Quoi faire |
| --- | --- | --- |
| 1 | aucun certificat utilisable dans `acme.json` (tous périmés, clé qui ne correspond pas, certificat de test) | le renouvellement de Traefik échoue : voir ses journaux (`kubectl logs -n kube-system deploy/traefik \| grep -i acme`), le plus souvent le jeton du fournisseur DNS (erreur 403) → rotation ci-dessus |
| 2 | publié, mais il expire dans moins de 14 jours | même cause, avec un peu de temps devant soi |
| 3 | Mailu ne sert toujours pas le certificat du Secret 2 min 30 s après sa publication (il le recharge normalement en moins de deux minutes) | `kubectl rollout restart deployment mailu-front -n mailu` |
| 4 | le cluster n'a pas répondu | relancer : `kubectl create job --from=cronjob/mailu-cert-sync cert-sync-manuel -n kube-system` |

Uptime Kuma prévient aussi dans le salon « État du système » avant l'expiration du certificat des noms publics (réglages « expiration TLS » de Kuma). Un Job en échec est aussi annoncé dans `#admins` (section suivante).

Un cluster de dev qui n'a pas le jeton DNS de la prod ne renouvelle rien : ses certificats finissent périmés, sans autre conséquence. Lui donner un jeton **à lui** (un jeton distinct de celui de la prod, révocable séparément), puis `kubectl rollout restart deployment traefik -n kube-system`.

### Alertes de tâches en échec

Une sauvegarde, la mise à jour DynDNS ou la synchronisation des certificats qui échouent laissent un Job en erreur derrière elles, et rien ne le disait. Le service `job-alerts` (installé avec Tuwunel, namespace `job-alerts`) regarde toutes les 5 minutes les Jobs de tout le cluster et poste **une fois par échec** dans le salon d'administration `#admins` (le bot `@alertbot` et les membres de `myown-admins` en font partie) :

```text
[MyOwn Alerte] Tâche en échec : kube-system/mailu-cert-sync (trop d'essais ratés, code de sortie 1). Détail : kubectl logs -n kube-system job/mailu-cert-sync-29932090
```

- Le message donne la tâche, la cause, le code de sortie et la commande pour lire les journaux ; **jamais une ligne de journal** (un salon est lu par plusieurs personnes).
- Seuls les échecs des dernières 24 heures sont annoncés, 5 messages au plus par passage (le reste est résumé), pour qu'une première mise en service ne noie pas le salon. Si Tuwunel est arrêté, l'annonce part à son retour.
- Ce n'est **pas** une supervision de services : un pod qui redémarre en boucle ou un service lent ne passent pas par là, seulement les Jobs. Pour ça, Uptime Kuma (`#etat-du-systeme`).
- Pour l'envoyer dans le salon de la famille plutôt que dans `#admins`, mettre `room: "#etat-du-systeme"` dans les valeurs du chart `job-alerts`.

Essayer de bout en bout (sans attendre les 5 minutes) :

```bash
kubectl create namespace test-alerte
kubectl apply -n test-alerte -f - <<'EOF'
apiVersion: batch/v1
kind: Job
metadata: {name: echec-test}
spec:
  backoffLimit: 0
  template:
    spec:
      restartPolicy: Never
      containers: [{name: x, image: "busybox:1.36", command: ["sh", "-c", "exit 3"]}]
EOF
kubectl create job -n job-alerts --from=cronjob/job-alerts alerte-test
kubectl logs -n job-alerts job/alerte-test        # « announced: … », puis le message dans #admins
kubectl delete namespace test-alerte
```

Si rien n'arrive : `kubectl logs -n job-alerts job/<le Job en échec>`. Les causes habituelles : Secret `tuwunel/tuwunel-bot` absent (un cluster de dev ancien), Tuwunel arrêté, ou le bot absent du salon. Un échec d'envoi n'est pas marqué comme annoncé : la passe suivante réessaie, et l'échec de `job-alerts` lui-même est annoncé au retour de Matrix.

## Pi-hole — DNS filtrant

- **Admin** (LAN/VPN) : `http://<IP LAN du mini PC>:8081/admin` — pas de
  panneau public, outil admin-only comme Grafana/ArgoCD.
- **Mot de passe** : authentification par mot de passe seul, pas de
  username. Généré à l'installation, transféré dans le Vaultwarden admin
  (voir `manuel-installation.md` §20) — si perdu, réinitialiser avec
  `sudo docker exec pihole-myown pihole setpassword`.
- **Actions courantes** :
  - Liste blanche d'un domaine faussement bloqué : onglet **Domains** →
    ajouter en `Allow` (exact ou regex).
  - Journal des requêtes en direct : onglet **Query Log**, filtrable par
    appareil (IP) — utile pour vérifier qu'un appareil du foyer utilise
    bien Pi-hole et voir ce qui lui est réellement bloqué.
  - Si un utilisateur signale "le blocage ne fait pas grand-chose" alors
    que le DNS est correctement configuré côté appareil : vérifier le
    "DNS sécurisé" (DoH) du navigateur (Edge/Chrome), qui contourne le
    DNS système par défaut sur beaucoup d'installations Windows récentes
    — pas un problème Pi-hole.
- Volontairement **hors GitOps et hors k3s** (conteneur Docker sur l'hôte,
  `scripts/pihole-setup.sh`) — voir `architecture.md` §6. Pas de
  sauvegarde Restic dédiée (décision explicite, voir `notes-techniques.md`).
- **Limitation connue** : le DNS IPv6 annoncé par la box (RA) n'est
  pas redirigé — les appareils IPv6 natifs peuvent échapper au filtrage
  pour les domaines avec enregistrement AAAA.

## WireGuard — VPN d'administration

- Service systemd sur le mini PC (`wg-quick@wg0`), hors GitOps et hors k3s
  pour rester disponible même si le cluster est en panne (voir
  `wireguard/README.md`).
- **Ajouter un appareil** (sur le mini PC, `sudo` interactif nécessaire) :

  ```bash
  MYOWN_WG_PEER_NAME=<nom-appareil> scripts/wireguard-setup.sh
  ```

  Le nom est obligatoire dès que le serveur existe (pas de valeur par
  défaut, pour ne jamais écraser un pair existant). Le script met à jour
  `/etc/wireguard/wg0.conf` et sa copie dans la sauvegarde des secrets
  (`myown-backup/host-config`), et écrit la config cliente
  hors dépôt, dans `~/myown-wireguard-<nom>.conf` — à importer dans l'appli
  WireGuard, ou à afficher en QR code avec `qrencode -t ansiutf8 <` ce
  fichier (scanner depuis l'appli WireGuard elle-même, pas depuis
  l'appareil photo du téléphone).
- **Limitation actuelle** : seul l'usage en LAN a été validé ; l'accès
  depuis l'extérieur demande encore une redirection de port sur la
  box.
- **Clé partagée (PresharedKey)** : depuis le 2026-12-14, chaque nouveau
  pair des trois tunnels (VPN d'admin, relais mail, nœud ami) reçoit une
  clé partagée en plus des clés Curve25519 : le trafic enregistré
  aujourd'hui reste illisible pour un futur ordinateur quantique
  (`notes-techniques.md`). Un pair créé avant n'en a pas ; pour lui en
  donner une, la poser **des deux côtés en même temps** (si elles
  diffèrent, le tunnel ne monte plus) :
  1. `wg genpsk` sur le serveur, une fois par pair ;
  2. `PresharedKey = <clé>` dans le bloc `[Peer]` de ce pair, dans
     `/etc/wireguard/<interface>.conf` côté serveur, puis
     `sudo bash -c "wg syncconf <interface> <(wg-quick strip <interface>)"` ;
  3. la même ligne dans le bloc `[Peer]` de la config de l'appareil
     (appli WireGuard : modifier le tunnel) ;
  4. `sudo wg show <interface> preshared-keys` ne doit plus afficher
     `(none)` pour ce pair, et la dernière poignée de main doit être
     récente ; puis `sudo scripts/host-config-backup.sh sauver`.

  Nœud ami : `MYOWN_AMI_RENOUVELER=1 sudo scripts/noeud-ami.sh brancher`
  refait toutes les clés, clé partagée comprise, puis copier la nouvelle
  config sur le nœud ami.

## Watchdog — redémarrage automatique de k3s

- Timer systemd sur le mini PC (`myown-watchdog.timer`), hors GitOps : si
  l'API k3s ne répond plus pendant 3 minutes d'affilée, il redémarre
  `k3s.service` tout seul, au maximum 3 fois par heure.
- **Messages `[MyOwn Watchdog]` dans `#etat-du-systeme`** : ils arrivent
  avec du retard (Tuwunel tourne dans le cluster surveillé, ils partent au
  retour du cluster).
  - *« redémarrage automatique de k3s tenté »* : rien à faire si tout est
    revenu au vert, sinon regarder pourquoi :
    `journalctl -t myown-watchdog` et `journalctl -u k3s`.
  - *« le watchdog abandonne »* : le cluster ne revient pas malgré 3
    redémarrages — intervention manuelle nécessaire (SSH ou VPN).

## Sauvegardes (Restic)

Chaque service avec état a son propre `CronJob` de sauvegarde et son propre
`RESTIC_PASSWORD` dans son secret (`gitops/manifests/<service>-backup/`) —
seule exception, Pi-hole (hors k3s, contenu jugé quasi entièrement
reproductible, voir `notes-techniques.md`). Procédure de sauvegarde/
restauration manuelle détaillée, service par service, dans
`notes-techniques.md` — pas dupliquée ici pour éviter la dérive entre les
deux documents.

**Voir ce que le nettoyage garderait et supprimerait**, sans rien supprimer (sur le serveur, demande `jq`) :

```bash
scripts/sauvegardes-apercu.sh                          # toutes les sauvegardes
scripts/sauvegardes-apercu.sh --restaurer nextcloud    # un service, avec un essai de restauration
```

À faire avant d'installer la version qui corrige la rétention (`notes-techniques.md`, « la rétention ne supprimait rien ») : la nuit suivante, l'essentiel des anciens snapshots est supprimé définitivement. Avec une base Postgres, l'essai restaure l'export SQL, pas les fichiers. À lancer hors de la plage des sauvegardes (02:30 à 06:00).

## Sauvegarde des secrets

Les Secrets des services sont générés dans le cluster (`scripts/lib/cluster-secrets.py`) et n'existent nulle part ailleurs. Une sauvegarde quotidienne (02:30, Application `secrets-backup`, namespace `myown-backup`) les chiffre dans un dépôt Restic dédié.

- **Mot de passe de cette sauvegarde** : la seule valeur à garder **hors du serveur** (coffre de mots de passe, papier) — sans lui, aucun secret ne peut être restauré, et sans les secrets, aucune autre sauvegarde ne s'ouvre (chaque service chiffre la sienne avec un mot de passe qui fait partie de ces Secrets). À relever une fois :

```bash
kubectl get secret secrets-backup -n myown-backup -o jsonpath='{.data.RESTIC_PASSWORD}' | base64 -d; echo
```

- **Contenu du dernier snapshot** : `scripts/secrets-restore.sh --list` (noms et nombre de clés, jamais de valeur).
- **Restaurer un Secret** supprimé ou abîmé : `scripts/secrets-restore.sh <namespace>/<nom>` (plusieurs possibles, `SNAPSHOT=<id>` pour un autre que le dernier). Les valeurs passent d'un pod jetable directement à `kubectl apply`, sans être affichées ni écrites sur disque. Redémarrer ensuite le service concerné pour qu'il relise ses variables.
- **Copie hors machine, sur clé USB** : le dépôt est sur le même disque que le cluster. Il protège d'une erreur de manipulation ou d'une réinstallation, **pas de la perte du disque**. Une copie sur une clé USB rangée loin du serveur couvre ce cas pour les secrets. Clé branchée et montée sur le serveur :

```bash
sudo scripts/secrets-usb.sh copier /media/<utilisateur>/<clé>
```

Le script lance une sauvegarde immédiate, copie le dépôt chiffré tel quel dans `myown-secrets-backup/` sur la clé, puis le vérifie depuis la clé : `restic check`, restauration du dernier snapshot en mémoire, comparaison Secret par Secret avec le cluster (seuls des noms et des comptes sont affichés). Le mot de passe est demandé à la main, depuis le coffre ou le papier : la vérification prouve aussi que cette copie du mot de passe est la bonne. Il n'est jamais écrit sur la clé. `verifier` au lieu de `copier` refait seulement la vérification. **Refaire `copier` après chaque changement de secrets** : nouveau service, rotation d'un secret, remise des clés (après `transfert retrait`, une ancienne copie ne s'ouvre plus qu'avec l'ancien mot de passe). Démonter la clé (`umount`) avant de la retirer.

- **Données des services** (photos, fichiers, mail) : leurs dépôts Restic sont aussi sur le même disque. Leur copie hors machine passe par le nœud ami (section suivante). Cette copie contient aussi la sauvegarde des secrets, mais la clé USB reste nécessaire : elle seule permet de reconstruire le tunnel vers le nœud ami.

### Reprise après perte du serveur

Validée dans une VM neuve le 2026-11-28 (`notes-techniques.md`). Il faut la clé USB, le mot de passe de la sauvegarde des secrets, et les réglages de l'ancienne installation : domaine, niveau réseau, services, fournisseur DNS.

1. Installer Ubuntu 26.04 sur la nouvelle machine, puis cloner le dépôt MyOwn.
2. Brancher la clé et la monter, par exemple `sudo mkdir -p /mnt/cle && sudo mount /dev/sdb1 /mnt/cle`. `lsblk` donne le nom de la partition.
3. Lancer l'installeur avec les **mêmes réglages qu'avant**, plus `MYOWN_SECRETS_FROM` :

   ```bash
   MYOWN_SECRETS_FROM=/mnt/cle MYOWN_DOMAIN=<domaine> MYOWN_EXPOSURE=<lan|internet> \
     MYOWN_SERVICES=<services> MYOWN_DNS_PROVIDER=<code lego> MYOWN_ACME_EMAIL=<adresse> \
     MYOWN_REVISION=<tag de la version installée> bash scripts/install.sh
   ```

   Juste après k3s, l'installeur demande le mot de passe de la sauvegarde. Il recrée alors tous les Secrets du dernier snapshot de la clé, avant le premier démarrage de chaque service, et ne génère ensuite que ce qui manque. Les identifiants du fournisseur DNS et la configuration DynDNS font partie de la sauvegarde : pas besoin de fichiers d'identifiants. Le mot de passe de la sauvegarde reste le même. Si un Secret existe déjà avec une autre valeur, l'installeur s'arrête sans rien écraser.

4. **Données** : les services repartent vides, avec leurs anciens secrets. Elles reviennent du nœud ami (section suivante) :
   - `sudo scripts/noeud-ami.sh brancher` : le tunnel revient de la sauvegarde des secrets, avec les mêmes clés. Le nœud ami se reconnecte seul, dès que le domaine pointe vers la nouvelle machine (DynDNS) ;
   - `sudo scripts/noeud-ami.sh rapatrier <service>` pour chaque service : son dépôt Restic revient du nœud ami dans son dépôt local ;
   - restaurer ensuite les données du service depuis ce dépôt local. Exemple pour Vaultwarden : `kubectl scale statefulset vaultwarden -n vaultwarden --replicas=0` ; un pod `restic/restic` monte la PVC `vaultwarden-restic-repo` sur `/repo` et `data-vaultwarden-0` sur `/data`, avec `RESTIC_PASSWORD` tiré de `vaultwarden-secrets`, et lance `restic restore latest:/data --target /data --delete` ; `--replicas=1`. Les services avec une base Postgres (Nextcloud, Immich, Authentik) ont en plus un `pg_dump` à réimporter : voir `notes-techniques.md`, service par service.

5. `python3 scripts/myown-admin.py coffre`, puis `sync --apply`, comme après toute installation.

## Nœud ami — copie hors machine des sauvegardes

Une petite machine chez quelqu'un d'autre (Raspberry Pi 4 ou 5 en 64 bits, disque USB alimenté, ou toute machine Debian/Ubuntu) garde une copie des dépôts Restic de tous les services et de la sauvegarde des secrets. Il n'y a pas de k3s sur cette machine, et pas besoin de nom de domaine : le nœud ami appelle ce serveur par un tunnel WireGuard dédié (`wg-ami`, `10.100.2.0/24`, port UDP 51822).

- **Ce que voit l'ami** : rien. Les dépôts sont chiffrés ici, avec les mots de passe des Secrets des services.
- **Ce que peut ce serveur** : ajouter des snapshots, jamais en effacer ni en modifier (rest-server en mode *append-only*). Un serveur compromis ne peut pas détruire la copie. Contrepartie : rien n'est élagué là-bas, le disque de l'ami se remplit au rythme des changements.
- **Isolation** : ce serveur refuse toute connexion ouverte depuis le tunnel, et le nœud ami n'y accepte que le port du rest-server.

Pour une première mise en place (matériel, choix de l'ami, préparation à la maison, test, déménagement), suivre le [guide nœud ami](guide-noeud-ami.md). Cette section en est la référence technique.

**Mise en place** :

1. Sur le serveur : `sudo scripts/noeud-ami.sh brancher`. Le tunnel est créé et copié dans la sauvegarde des secrets, la copie nocturne est activée (valeur `noeudAmi.url` de root, Application `noeud-ami`). Le script écrit `~/myown-noeud-ami.conf`, qui contient la clé privée du nœud ami. Par défaut, le nœud ami appelle `<domaine>:51822` : prévoir la redirection 51822/udp sur la box, vers le serveur, pour toutes les IP sources. Si le domaine a aussi une adresse IPv6 (celle du serveur), le nœud la préfère quand il a lui-même de l'IPv6 : ce chemin ne passe pas par la redirection, et il marche aussi depuis le réseau local. Sans IPv6 côté serveur, un nœud ami sur le même réseau local doit utiliser `MYOWN_AMI_ENDPOINT=<IP locale du serveur>:51822`, car toutes les box ne renvoient pas l'UDP vers l'intérieur.
2. Copier ce fichier sur le nœud ami (`scp`), puis le supprimer du serveur.
3. Sur le nœud ami, avec le disque monté de façon permanente (`/etc/fstab`) et un clone du dépôt : `sudo scripts/noeud-ami-installer.sh installer myown-noeud-ami.conf <dossier sur le disque>`. Supprimer ensuite le fichier.
4. Sur le serveur : `sudo scripts/noeud-ami.sh copier` lance une première copie, puis `sudo scripts/noeud-ami.sh etat`.

**Préparer le nœud ami à la maison** : la première copie envoie tout (environ la taille des dépôts locaux). Elle va beaucoup plus vite sur le réseau local filaire (environ 50 Mo/s constatés). On prépare donc le nœud ami à la maison, on fait la première copie, puis on le déplace chez l'ami. Si le nœud appelle déjà `<domaine>:51822` (cas IPv6 ci-dessus), il n'y a rien à faire au déplacement : brancher le Pi chez l'ami suffit, il rappelle seul. Sinon, là-bas : `sudo scripts/noeud-ami-installer.sh adresse <domaine>:51822`.

**Préparer un Raspberry Pi** (Pi 4 ou 5) :

1. Raspberry Pi OS Lite **64 bits**, écrit avec un Raspberry Pi Imager **récent** (AppImage du site de Raspberry Pi, lancée sans `sudo`). Le paquet apt d'Ubuntu (1.8.x) ne sait pas personnaliser les images actuelles : nom d'hôte, utilisateur et clé SSH sont ignorés sans message. Avant le premier démarrage, ouvrir `user-data` sur la partition `bootfs` : il doit contenir le nom d'hôte, l'utilisateur et la clé publique, pas seulement des commentaires. Sinon, l'écrire soi-même (`#cloud-config`, `hostname`, `users` avec `ssh_authorized_keys`, `ssh_pwauth: false`) et ajouter un fichier vide `ssh`.
2. Une clé SSH dédiée au nœud ami (`ssh-keygen -t ed25519 -f ~/.ssh/id_ed25519_noeud_ami`), pour pouvoir la retirer sans toucher aux autres accès.
3. Le système sur une microSD ou une clé USB **de qualité**. Une clé lente sans cache fait partir le Pi en mode de secours, avec le compte root verrouillé. On le diagnostique avec `f3probe --destructive --time-ops` (temps d'écriture), et `systemd.setenv=SYSTEMD_SULOGIN_FORCE=1` ajouté à `cmdline.txt` ouvre un shell root au clavier pour lire `journalctl -xb`. Retirer cette option ensuite.
4. Une fois connecté par clé : `PasswordAuthentication no` dans `/etc/ssh/sshd_config.d/`, et le disque des sauvegardes en ext4, monté par UUID dans `/etc/fstab` avec `nofail` (le Pi démarre même sans le disque). Vérifier l'alimentation sous charge : `vcgencmd get_throttled` doit rester à `0x0` pendant une grosse écriture.

**Tester depuis l'extérieur avant le départ** : faire sortir le nœud par le partage de connexion d'un téléphone (Wi-Fi du Pi sur le partage, câble Ethernet débranché). Sur le serveur, `sudo wg show wg-ami endpoints` doit montrer une adresse de l'opérateur mobile, et `curl http://10.100.2.2:8000/` répond `405` par le tunnel (racine du rest-server : c'est normal). Pour tester aussi la redirection IPv4, mettre temporairement l'IPv4 publique de la box comme `Endpoint` dans `/etc/wireguard/wg-ami.conf` du nœud (puis `systemctl restart wg-quick@wg-ami`), et remettre `<domaine>:51822` après. Si rien n'arrive, `tcpdump -n -i any udp port 51822` sur le serveur, avec un paquet envoyé depuis une machine extérieure (`echo t > /dev/udp/<IP publique>/51822`), dit si la box laisse passer. Un champ « IP source » mal rempli dans la règle de la box suffit à tout bloquer.

**Chaque nuit**, entre 05:00 et 06:00, après les sauvegardes locales : un `CronJob` `<service>-noeud-ami` par dépôt lance `restic copy` (seuls les nouveaux snapshots partent), puis `restic check`. Un nœud ami éteint fait échouer la copie de la nuit sans toucher à la sauvegarde locale. La copie suivante rattrape ce qui manque.

**Suivi** : `sudo scripts/noeud-ami.sh etat` sur le serveur (dernière poignée de main, dernière copie réussie de chaque dépôt, Jobs en échec). `sudo scripts/noeud-ami-installer.sh etat` sur le nœud ami (tunnel, disque, taille et date du dernier snapshot reçu de chaque dépôt).

**Changer de nœud ami** : `MYOWN_AMI_RENOUVELER=1 sudo scripts/noeud-ami.sh brancher` émet de nouvelles clés, et l'ancien nœud ne peut plus se connecter. Le nouveau nœud reçoit tout à la première copie.

## Cloisonnement réseau (NetworkPolicies)

Chaque namespace d'application refuse le trafic entrant qui ne vient ni de lui-même ni de `kube-system` (Traefik), sauf Mailu, qui a ses propres règles (`gitops/manifests/network-policies`, `notes-techniques.md`).

- **Un service n'arrive plus à en joindre un autre** : passer par son nom public `<service>.<domaine>` (CoreDNS le renvoie vers Traefik, autorisé partout), ou autoriser le namespace appelant : `(dict "root" . "allowFrom" (list "<namespace>"))` dans l'`include "myown.networkPolicySource"` de l'Application appelée.
- **Un appareil du réseau local n'atteint plus un port ouvert directement sur le serveur** (Service `LoadBalancer`, comme le 8096 de Jellyfin pour la TV) : déclarer ce port dans le même `include`, `(dict "root" . "lanPorts" (list 8096))`. Tester depuis un autre appareil : depuis le serveur, le port répond toujours.
- **Voir les règles d'un namespace** : `kubectl get networkpolicy -n <namespace>`.
- **Un pod qui vient de démarrer peut être refusé quelques secondes** : les CronJobs (`OnFailure`) et les applications réessaient d'eux-mêmes, un échec isolé au démarrage n'est pas une panne.

## Chiffrement au repos

- **Secrets du cluster** : depuis le 2026-12-14, `scripts/install.sh` lance
  k3s avec `secrets-encryption` (fichier
  `/etc/rancher/k3s/config.yaml.d/myown-securite.yaml`) et rechiffre les
  Secrets existants à la première relance. Vérifier :
  `sudo k3s secrets-encrypt status` doit afficher `Encryption Status:
  Enabled` et `Current Rotation Stage: reencrypt_finished`. La clé est sur
  le même disque (`/var/lib/rancher/k3s/server/cred`) : cela protège une
  copie de la base, pas le vol de la machine. La sauvegarde des secrets
  (`secrets-backup`) n'est pas concernée : elle lit les Secrets par l'API.
- **Changer la clé** (après une fuite supposée de la base, par exemple) :
  `sudo k3s secrets-encrypt rotate-keys`.
- **Disque** : voir `manuel-installation.md`, section « Chiffrement du
  disque ».

## Mises à jour des briques

**Renovate** (GitHub App, configuration `renovate.json`) ouvre, chaque lundi avant 9 h, une PR par nouvelle version détectée. Rien n'est fusionné automatiquement. Ce qu'il suit :

- les charts Helm des Applications (`gitops/apps/templates/`) ;
- les images des manifestes (`gitops/manifests/`, `gitops/bootstrap/`) ;
- les tags d'image fixés dans les valeurs Helm, l'image de Traefik (`gitops/bootstrap/traefik-acme-helmchartconfig.yaml`) et les versions des scripts (k3s, ArgoCD, Pi-hole), repérés par un commentaire `# renovate: datasource=… depName=…` juste au-dessus. Le contrôle CI `renovate` (`scripts/check-renovate-coverage.py`) refuse une source `chart:` ou un `tag:` de template qu'il ne verrait pas.

Les montées majeures de Postgres sont désactivées (la version suit celle du serveur). Les commits sont en `fix(deps): …` : ils apparaissent dans le CHANGELOG et déclenchent une version de correctif à la release. Vue d'ensemble dans l'issue « Tableau de bord des mises à jour (Renovate) ».

Fusionner une PR la déploie sur le cluster de dev (qui suit `master`) ; la production ne bouge qu'à la release suivante, après validation (`CLAUDE.md`, section Releases). Une PR qui modifie `scripts/install.sh` (k3s, ArgoCD) ne met pas à jour le mini PC : elle change la version d'une installation neuve, la montée de la production reste à faire à la main. De même pour `gitops/bootstrap/` (hors ArgoCD) : une montée de l'image Traefik s'applique à la main sur chaque cluster, en ajoutant ou modifiant le bloc `image:` du `HelmChartConfig` en place (`kubectl edit helmchartconfig traefik -n kube-system`) ; k3s redéploie Traefik seul. Le fichier du dépôt est un modèle (`__DNS_PROVIDER__`, `__ACME_EMAIL__`), ne pas l'appliquer tel quel.

**Appliquer un changement de configuration de Traefik** (par exemple la redirection HTTP et le HSTS du 2026-12-14), depuis la racine du dépôt, à la version voulue — le fournisseur DNS et l'e-mail sont relus dans la configuration en place, comme le fait l'installeur :

```bash
V="$(kubectl get helmchartconfig traefik -n kube-system -o jsonpath='{.spec.valuesContent}')"; sed -e "s/__DNS_PROVIDER__/$(awk '$1 == "provider:" {print $2; exit}' <<<"$V")/" -e "s/__ACME_EMAIL__/$(awk '$1 == "email:" {print $2; exit}' <<<"$V")/" gitops/bootstrap/traefik-acme-helmchartconfig.yaml | kubectl apply -f -
```

k3s redéploie Traefik (quelques secondes de coupure).

**Montée majeure de Nextcloud** : sauvegarde Restic juste avant (`kubectl create job -n nextcloud --from=cronjob/nextcloud-restic-backup <nom>`). Une `startupProbe` laisse environ 10 minutes à la migration de la base. Avant qu'elle existe, la sonde de vivacité tuait le conteneur en pleine migration (incident du 2026-11-28, voir `notes-techniques.md`). Si le pod part malgré tout en `CrashLoopBackOff` avec `needsDbUpgrade: true` :

1. couper la synchronisation automatique : `kubectl patch application nextcloud -n argocd --type merge -p '{"spec":{"syncPolicy":{"automated":null}}}'` ;
2. démarrer le pod sans l'entrypoint : patch JSON du `Deployment` qui retire `livenessProbe`/`readinessProbe` et ajoute `command: ["sleep","infinity"]` ;
3. en `www-data` : `php occ upgrade`, puis `php occ maintenance:mode --off` ;
4. si une app reste désactivée et que `app:install` répond `not found on the appstore` : `chown -R www-data:www-data` sur `custom_apps` et `data/appdata_*/appstore`, supprimer `data/appdata_*/appstore/*.json`, `php occ config:app:delete settings appstore-fetcher-lastFailure`, déplacer l'ancien dossier de l'app hors de `custom_apps`, puis `php occ app:install <app>` ;
5. retirer `command` par un patch JSON (l'apply d'ArgoCD ne le retire pas), réactiver la synchronisation automatique et lancer `argocd app sync nextcloud`.

Puis, dans tous les cas, après le redémarrage : `php occ status` (version, `needsDbUpgrade: false`), `php occ app:list` (les apps désactivées par la mise à jour sont réinstallées par le hook `before-starting`), `php occ db:add-missing-indices`, et une vraie connexion SSO.

**Montée majeure de Jellyfin** : sauvegarde Restic juste avant (`kubectl create job -n jellyfin --from=cronjob/jellyfin-restic-backup <nom>`) ; après le démarrage, attendre `Plugin installed: Authentik SSO …` dans les journaux puis redémarrer le pod (`kubectl rollout restart -n jellyfin deploy/jellyfin`) pour charger la nouvelle version du plugin ; lancer un scan complet de la bibliothèque (Tableau de bord → Bibliothèques) ; tester une vraie connexion SSO et l'application Android TV.
