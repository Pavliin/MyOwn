{{/*
Scope mapping « email vérifié », partagé par tous les fournisseurs OIDC.
Déclaré dans CHAQUE blueprint qui s'en sert (Authentik l'identifie par son
nom : une seule entrée en base, quel que soit le nombre de déclarations) —
les blueprints s'appliquent dans un ordre quelconque, et un `!Find` vers un
mapping que seul Vaultwarden créait échouait quand Tuwunel passait avant lui
(installation neuve en VM, 2026-10-29). Nom historique conservé : c'est
l'identifiant de l'objet déjà en place sur les installations existantes.
*/}}
{{- define "myown.emailVerifiedMapping" -}}
- model: authentik_providers_oauth2.scopemapping
  id: email-verified-mapping
  identifiers:
    name: "Vaultwarden: email (verified)"
    scope_name: email
  attrs:
    description: "Comme le mapping email par défaut d'Authentik, mais avec email_verified forcé à true — ce projet est le seul opérateur/IdP, pas un tiers non fiable, donc pas de flux de vérification d'email séparé à faire porter aux comptes."
    expression: |
      return {
          "email": request.user.email,
          "email_verified": True,
      }
{{- end }}

{{/*
Accès à une application réservé aux groupes `myown-famille` et
`myown-admins` (2026-12-09). Sans liaison, Authentik laisse entrer tout compte
valide : un compte créé par erreur (faille du flow de récupération, corrigée
le même jour) recevait un Nextcloud complet. Le blueprint de chaque service
déclare les deux groupes (identifiés par leur nom, une seule entrée en base,
attributs laissés à `admins` pour `myown-admins`), car les blueprints
s'appliquent dans un ordre quelconque, même raison que le mapping ci-dessus.
Les membres ne sont jamais déclarés ici : ajoutés à l'enrôlement
(`manuel-admin.md`), par `myown-admin` pour les admins.
Argument : le slug de l'application, déclarée plus haut dans le même blueprint.
*/}}
{{- define "myown.familyAccess" -}}
- model: authentik_core.group
  id: myown-famille
  identifiers:
    name: myown-famille
- model: authentik_core.group
  id: myown-admins
  identifiers:
    name: myown-admins
- model: authentik_policies.policybinding
  identifiers:
    target: !Find [authentik_core.application, [slug, {{ . }}]]
    group: !KeyOf myown-famille
  attrs:
    order: 0
    enabled: true
    negate: false
    timeout: 30
- model: authentik_policies.policybinding
  identifiers:
    target: !Find [authentik_core.application, [slug, {{ . }}]]
    group: !KeyOf myown-admins
  attrs:
    order: 1
    enabled: true
    negate: false
    timeout: 30
{{- end }}
