#!/usr/bin/env bash
# Montre ce que le nettoyage des sauvegardes Restic garderait et supprimerait,
# SANS rien supprimer (restic forget --dry-run). À lancer sur le serveur.
#
#   scripts/sauvegardes-apercu.sh                 toutes les sauvegardes
#   scripts/sauvegardes-apercu.sh nextcloud       un seul service
#   scripts/sauvegardes-apercu.sh --restaurer nextcloud
#       en plus : relit 1 % du dépôt et restaure la dernière sauvegarde dans le
#       pod jetable. Avec une base Postgres (nextcloud, immich, authentik),
#       seul l'export SQL est restauré, pas les fichiers.
#
# Un Job jetable par service, copié du CronJob en place, effacé à la fin.
# Demande jq. KUBECTL="sudo k3s kubectl" si besoin.
set -euo pipefail

KUBECTL=${KUBECTL:-kubectl}
restore=0
[ "${1:-}" = "--restaurer" ] && { restore=1; shift; }
only=${1:-}
[ "$restore" = 0 ] || [ -n "$only" ] || { echo "--restaurer demande un nom de service" >&2; exit 2; }

# Commande du Job : la politique du CronJob en place, à blanc.
build_job() {
  jq --argjson restore "$restore" --arg name "$1" '
    (.spec.jobTemplate.spec.template.spec.containers[0].command[-1]
      | split("\n") | map(select(test("^\\s*restic forget "))) | first // error("pas de restic forget"))
      as $forget
    | ($forget | gsub(" --(group-by [a-z,]+|dry-run)"; "") + " --group-by tags --dry-run") as $preview
    | ($forget | capture("--tag (?<t>[a-z0-9-]+)").t) as $tag
    | .spec.jobTemplate.spec.template.spec as $pod
    | ([$pod.containers[0].volumeMounts[].mountPath] | index("/dump") != null) as $sql
    | {apiVersion: "batch/v1", kind: "Job",
       metadata: {name: $name, namespace: .metadata.namespace},
       spec: {backoffLimit: 0, ttlSecondsAfterFinished: 3600,
         template: {spec: ($pod | del(.initContainers) | .restartPolicy = "Never"
           | .containers[0].command = ["sh", "-c", (["set -eu", $preview]
             + (if $restore == 1 then
                 ["restic check --read-data-subset=1%",
                  "restic restore latest --tag \($tag) --target /tmp/essai" + (if $sql then " --include /dump" else "" end),
                  "test -n \"$(find /tmp/essai -type f -size +0 | head -1)\"",
                  "du -sh /tmp/essai", "echo \"Restauration : OK\""]
                else [] end) | join("\n"))])}}}'
}

list=$($KUBECTL get cronjobs -A -o json |
  jq -r --arg only "$only" '.items[].metadata
    | select(.name | endswith("-restic-backup"))
    | select($only == "" or .name == "\($only)-restic-backup") | "\(.namespace) \(.name)"')
[ -n "$list" ] || { echo "Aucune sauvegarde trouvée" >&2; exit 1; }

failed=0
while read -r ns cronjob <&3; do
  job="apercu-${cronjob%-restic-backup}-$(date +%s)"
  echo "=== ${cronjob%-restic-backup}"
  $KUBECTL get cronjob "$cronjob" -n "$ns" -o json | build_job "$job" | $KUBECTL apply -f - >/dev/null
  state=""
  while [ -z "$state" ]; do
    state=$($KUBECTL get job "$job" -n "$ns" -o json |
      jq -r '[.status.conditions[]? | select(.status == "True" and (.type == "Complete" or .type == "Failed")) | .type] | first // ""')
    [ -n "$state" ] || sleep 3
  done
  $KUBECTL logs "job/$job" -n "$ns" || true
  $KUBECTL delete job "$job" -n "$ns" >/dev/null
  [ "$state" = Complete ] || { echo "ÉCHEC : $cronjob" >&2; failed=1; }
done 3<<<"$list"
exit "$failed"
