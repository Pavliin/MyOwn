---
name: publier-version
description: À utiliser quand on demande de couper une version de MyOwn, de créer sa release GitHub ou de déployer un tag en production. Demande un accord explicite avant toute action sur la production.
---

# Publier une version de MyOwn

La production sert une famille. Préparer la version ne demande rien de plus que la demande initiale ; **la déployer demande un accord explicite, donné pour ce tag**. Sans cet accord, arrête-toi après l'étape 4. Une tâche autonome ou de nuit ne déploie jamais.

`CLAUDE.md`, section « Git workflow & releases », fait foi si ce résumé en diffère.

## Préparer

1. Vérifie que ce qui part a été essayé en usage réel sur le dev, pas seulement déployé. Sinon, dis-le et ne coupe pas de version.
2. Sur une branche à jour de `master`, lance `npm run release` : version, `CHANGELOG.md`, commit et tag.
3. Relis la section du `CHANGELOG`. Pousse le commit sur `chore/release-x.y.z` avec une PR, et le tag seul : `git push origin vX.Y.Z`. Un tag poussé n'est **jamais** déplacé ; une erreur se corrige par une nouvelle version.
4. Fais fusionner la PR avec un commit de fusion, puis crée la release : `gh release create vX.Y.Z --title "vX.Y.Z — <phase>" --notes-file <fichier>`, avec un résumé en français suivi de la section du `CHANGELOG`.

## Annoncer avant l'accord

Donne en quelques lignes : les services touchés, la coupure attendue, les étapes manuelles, le tag de retour.

```bash
kubectl config current-context
kubectl get application root -n argocd -o jsonpath='{.spec.source.targetRevision}'
git diff --stat <tag en place> vX.Y.Z -- gitops scripts
```

Étapes manuelles à chercher dans ce diff :

- `authentik-blueprints/` : `ak apply_blueprint` après la synchronisation ;
- `gitops/bootstrap/` ou `scripts/install.sh` : rien ne suit tout seul en production ;
- montée majeure de Nextcloud ou Jellyfin : sauvegarde juste avant, procédure dans `docs/manuel-admin.md`, « Mises à jour des briques ».

## Déployer, après l'accord

1. Revérifie le contexte `kubectl` : c'est la production, et c'est voulu.
2. Vérifie que la dernière sauvegarde des services touchés a réussi.
3. Pointe `root` sur le tag, puis synchronise-le (commandes dans `docs/manuel-admin.md`, « ArgoCD »).
4. Applique les étapes manuelles relevées.
5. Contrôle : toutes les Applications `Synced`/`Healthy`, `kubectl get pods -A` sans redémarrage en boucle, une vraie connexion SSO, et une page de chaque service touché.

## Revenir en arrière

Repointe `root` sur le tag précédent et synchronise. Si une base a migré (Nextcloud, Immich, Authentik), revenir au tag ne suffit pas : arrête-toi, explique, et propose la restauration de la sauvegarde.

## Compte rendu

Version déployée, heure, contrôles réellement faits, ce qui reste à vérifier par un humain. Mets à jour l'état de l'installation dans le dépôt privé, pas ici.
