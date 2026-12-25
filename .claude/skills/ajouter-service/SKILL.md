---
name: ajouter-service
description: À utiliser pour ajouter, remplacer ou retirer un service dans MyOwn (gitops/apps, gitops/manifests), ou changer son exposition, ses secrets ou sa sauvegarde. Donne les fichiers à toucher et les contrôles à passer.
---

# Ajouter ou modifier un service MyOwn

But : un service déployable par n'importe quel foyer, sauvegardé, cloisonné et documenté. `gitops/apps/README.md` décrit le mécanisme ; cette liste sert à ne rien oublier.

## Avant d'écrire

1. Lis `docs/architecture.md` §3 et §5 : un composant mûr plutôt qu'un développement maison.
2. Cherche le service et les pièges voisins sans charger tout le journal : `grep -n '^## ' docs/notes-techniques.md`, puis lis seulement la section utile.
3. Choisis un modèle proche dans `gitops/apps/templates/` : `aide.yaml` (manifestes maison), `vaultwarden.yaml` (service avec données), `monitoring.yaml` (outil d'administration).

## Fichiers à toucher

| Sujet | Où | À vérifier |
| --- | --- | --- |
| Application ArgoCD | `gitops/apps/templates/<app>.yaml` | `if has "<app>" .Values.apps`, `repoURL` et `revision` venus des valeurs |
| Manifestes | `gitops/manifests/<app>/` | un chart s'il a besoin du domaine |
| Activation | `apps` dans `gitops/apps/values.yaml` et `scripts/lib/services.sh` | libellé, dépendances et ports de box ; sinon l'installeur refuse de tourner |
| Cloisonnement | `myown.networkPolicySource` | n'ouvrir que les namespaces et ports nécessaires |
| Exposition | Ingress public, ou `myown.adminAccessSource` pour un outil d'administration | mêmes annotations TLS que les autres Ingress publics |
| Secrets | `scripts/lib/cluster-secrets.py` et `gitops/manifests/secrets-backup/values.yaml` | aucun secret dans le dépôt, même chiffré |
| SSO | `gitops/manifests/authentik-blueprints/templates/` | vraie connexion dans un navigateur, `curl` ne suffit pas |
| Sauvegarde | `gitops/manifests/<app>-backup/` | sauvegarde **et** restauration essayées |
| Versions | commentaire `# renovate:` au-dessus d'un `tag:` | contrôle Renovate |
| Documentation | `notes-techniques.md` ; manuels admin, utilisateur et installation si concernés | aucune commande ni secret dans le manuel utilisateur |

## Règles qui évitent les pannes déjà vues

- Aucun domaine, nom, adresse ou matériel d'une installation : le dépôt est public et commun à tous les foyers.
- Ne jamais afficher une valeur secrète pour la vérifier : comparer des empreintes.
- Kubernetes injecte des variables `<SERVICE>_*`. Si l'appli lit le même préfixe, mettre `enableServiceLinks: false`.
- Un blueprint Authentik modifié s'applique à la main (`ak apply_blueprint`), pas au redémarrage.
- Un essai fait en direct est écrasé par `selfHeal` : fusionner le correctif avant de réactiver la synchronisation.

## Contrôles

```bash
helm template x gitops/apps --set revision=master --set domain=exemple.fr > /dev/null
python3 scripts/check-no-secret-files.py
python3 scripts/lib/cluster-secrets.py check-backup
python3 scripts/check-renovate-coverage.py
npm run lint:md
```

Puis valide sur le cluster de **dev** : Application `Synced`/`Healthy`, page ouverte dans un navigateur, connexion SSO, une sauvegarde restaurée.

## Fin

Ouvre une PR avec des commits Conventional Commits, et indique ce qui a été réellement essayé et ce qui ne l'a pas été. Fusionner déploie sur le dev ; la production ne bouge que par le skill `publier-version`.
