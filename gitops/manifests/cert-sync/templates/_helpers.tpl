{{/* Le service desservi (values.yaml, `consumers`), ou un échec lisible. */}}
{{- define "cert-sync.consumer" -}}
{{- $c := get .Values.consumers .Values.consumer -}}
{{- if not $c }}{{ fail (printf "cert-sync: consommateur inconnu %q (attendu : mailu ou livekit)" .Values.consumer) }}{{ end -}}
{{- toJson $c -}}
{{- end -}}
