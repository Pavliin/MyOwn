# Manuel utilisateur

Guide de prise en main des services MyOwn — un compte unique, une section par
service : à quoi il sert, comment démarrer.

Tous les services se rejoignent avec la même identité : un email et un mot de
passe, créés une fois pour toutes via **Authentik**, votre "compte MyOwn". Sur
chaque service, cherchez un bouton du type *« Se connecter via Authentik »* —
c'est toujours la même connexion.

## 👤 Mon compte (Authentik)

**À quoi ça sert** : le compte qui ouvre tous les autres services — vous ne
créez un compte séparé nulle part ailleurs.

- **Adresse** : `https://authentik.<domaine>`

### Pour commencer

1. Le premier accès se fait via un **lien envoyé par l'administrateur** — pas
   d'inscription libre.
2. Ce lien vous laisse choisir vous-même votre mot de passe ; personne
   d'autre, pas même l'administrateur, ne le voit passer.
3. Une fois connecté, vous pouvez retrouver vos informations de profil dans
   le menu en haut à droite.

### Ajouter un authentificateur (obligatoire)

Un **authentificateur** est une application de votre téléphone qui affiche un
code à 6 chiffres, renouvelé toutes les 30 secondes. C'est **le seul moyen de
récupérer votre compte vous-même** si vous oubliez votre mot de passe :
l'écran « Mot de passe oublié ? » vous demande ce code avant de vous laisser
en choisir un nouveau. Sans authentificateur, personne ne peut réinitialiser
votre mot de passe à votre place depuis cet écran, et vous devrez passer par
l'administrateur. **Configurez-le dès votre première connexion.**

Le code ne vous est **jamais** demandé pour une connexion normale :
uniquement pour cette récupération.

#### Quelle application ?

| Votre téléphone | Application conseillée | Où la trouver |
|---|---|---|
| Android | **Aegis Authenticator** | Google Play ou F-Droid |
| iPhone | **Ente Auth** (Aegis n'existe pas sur iPhone) | App Store |

Les deux sont libres, gratuites, sans publicité, et gardent vos codes
chiffrés sur le téléphone. Ente Auth existe aussi sur Android, si vous
préférez la même application que le reste de la famille. Google
Authenticator ou Microsoft Authenticator fonctionnent aussi, mais les deux
premières ne dépendent d'aucun grand groupe.

#### Étape 1 : installer et préparer l'application

1. Installez **Aegis Authenticator** (ou Ente Auth sur iPhone).
2. Au premier lancement, Aegis propose de protéger vos codes : choisissez
   **un mot de passe** (et, si vous le souhaitez, le déverrouillage par
   empreinte). Notez ce mot de passe dans votre coffre Vaultwarden : sans
   lui, Aegis ne pourra pas rouvrir ses codes.
3. Activez les **sauvegardes automatiques** d'Aegis (Paramètres →
   Sauvegardes) : en cas de changement de téléphone, elles vous évitent de
   tout refaire.

!!! example "Capture à venir"
    Premier lancement d'Aegis et écran des sauvegardes.

#### Étape 2 : demander un QR code à votre compte MyOwn

Sur un ordinateur de préférence (le QR code se scanne avec le téléphone) :

1. Connectez-vous à `https://authentik.<domaine>`, puis ouvrez les
   **paramètres** (engrenage en haut à droite).
2. Onglet **Identifiants**, section **Appareils de MFA** : cliquez sur
   **S'inscrire**, puis choisissez **TOTP Device**.

![Paramètres du compte, onglet Identifiants, menu « S'inscrire » ouvert sur « TOTP Device »](images/totp/01-identifiants.jpg){ width="640" }

#### Étape 3 : scanner le QR code avec le téléphone

1. Un QR code s'affiche à l'écran (flouté sur la capture ci-dessous : le
   vôtre est unique, ne le montrez à personne).
2. Dans Aegis, touchez le bouton **+** en bas à droite, puis **Scanner un
   code QR**, et visez l'écran. Une ligne apparaît dans Aegis, avec un code
   à 6 chiffres qui change toutes les 30 secondes.
3. Recopiez ce code dans le champ **Code TOTP**, sous le QR code, puis
   **Continuer**.

![Écran d'ajout : QR code (flouté ici) et champ « Code TOTP »](images/totp/02-qr-code.jpg){ width="640" }

!!! example "Capture à venir"
    Ajout du code dans Aegis (bouton +, « Scanner un code QR »).

!!! tip "Pas de second appareil sous la main ?"
    Sur le téléphone seul, le bouton **Copy Secret** copie la clé en texte :
    dans Aegis, **+** puis **Saisir manuellement**, et collez-la dans le
    champ « Secret ».

#### Étape 4 : vérifier

De retour dans les paramètres, la ligne **TOTP Authenticator** apparaît dans
**Appareils de MFA**. C'est terminé.

![Liste des appareils de MFA avec la ligne « TOTP Authenticator »](images/totp/03-appareil-ajoute.jpg){ width="640" }

!!! warning "Téléphone perdu ou changé"
    Le code vit dans votre téléphone. Si vous le perdez sans sauvegarde
    Aegis, demandez un lien de récupération à l'administrateur, puis
    refaites ce tutoriel. Après un changement de téléphone, restaurez la
    sauvegarde Aegis, ou supprimez l'ancienne ligne dans **Appareils de MFA**
    et recommencez à l'étape 2.

### Mot de passe oublié

1. Sur l'écran de connexion, saisissez votre identifiant, puis cliquez sur
   **Mot de passe oublié ?** sous le champ du mot de passe.

    ![Écran du mot de passe, lien « Mot de passe oublié ? » encadré](images/totp/04-mot-de-passe-oublie.jpg){ width="420" }

2. Saisissez votre identifiant ou votre adresse email, puis **Continuer**.
3. Ouvrez Aegis et recopiez le code à 6 chiffres de la ligne MyOwn dans
   **Code d'authentification**.

    ![Récupération de compte : champ « Code d'authentification »](images/totp/05-code-recuperation.jpg){ width="420" }

4. Choisissez votre nouveau mot de passe (deux fois), puis **Continuer**.
   Pensez à le mettre à jour dans votre coffre Vaultwarden.

    ![Récupération de compte : nouveau mot de passe, saisi deux fois](images/totp/06-nouveau-mot-de-passe.jpg){ width="420" }

Si l'écran affiche **« La requête a été refusée »** à la place du code,
aucun authentificateur n'est configuré sur ce compte : demandez un lien à
l'administrateur.

### Se connecter sans mot de passe (passkey, facultatif)

Une **passkey** remplace la saisie du mot de passe par une validation sur
votre téléphone : empreinte, visage ou code de déverrouillage. Elle ne
fonctionne que sur la vraie adresse de MyOwn : un faux site ne peut pas
l'utiliser. Votre mot de passe reste valable, gardez-le.

1. **D'abord, choisissez où la passkey sera rangée.** Sans réglage, le
   téléphone la range dans son propre gestionnaire (Google ou Apple), sans
   vous le demander. Pour la garder chez vous, dans **Bitwarden**
   (l'application reliée à Vaultwarden), activez-le comme fournisseur :
    - **Android 14 ou plus récent** : Paramètres → *Mots de passe, clés
      d'accès et comptes* (le libellé varie selon la marque) → choisir
      **Bitwarden** comme service préféré ;
    - **iPhone (iOS 17 ou plus récent)** : Réglages → Général →
      *Remplissage automatique et mots de passe* → activer **Bitwarden**.
2. Connectez-vous normalement, puis ouvrez les **paramètres** de votre
   compte (engrenage en haut à droite), onglet **Identifiants**, section **Appareils de MFA**.
3. Cliquez sur **S'inscrire** et choisissez **WebAuthn device**.
   Le téléphone propose d'enregistrer la passkey : choisissez Bitwarden et
   validez avec votre empreinte. Depuis un ordinateur, choisissez
   « utiliser un téléphone » et scannez le QR code.

Pour vous connecter ensuite, sur l'écran de connexion, cliquez sur
**Utiliser une clé de sécurité** (sous le champ identifiant ; c'est le nom
qu'Authentik donne aux passkeys). Ou, plus rapide, touchez le champ
identifiant **sans rien taper** : la passkey apparaît dans les suggestions.

- **Sur le téléphone** : choisissez votre passkey, puis validez avec votre
  empreinte.
- **Sur un ordinateur avec l'extension Bitwarden** : l'extension propose
  la passkey, sans téléphone ni QR code (Bitwarden peut demander son code
  PIN ou votre mot de passe maître). En navigation privée, l'extension est
  désactivée par défaut : autorisez-la dans les réglages de l'extension
  (*Autoriser en navigation privée*).
- **Sur un ordinateur sans l'extension** : choisissez « utiliser un
  téléphone » (ou un libellé proche), scannez le QR code avec le téléphone
  et validez. Le Bluetooth doit être activé sur les deux : il sert à
  vérifier que le téléphone est à côté.

Si vous tapez votre identifiant et continuez, c'est la connexion par mot de
passe, comme avant.

!!! warning "Téléphone perdu ou changé"
    Connectez-vous avec votre mot de passe, puis supprimez l'ancienne passkey
    dans **Appareils de MFA** et enregistrez-en une nouvelle. Si vous n'avez
    plus accès à votre compte, prévenez l'administrateur.

## 🗂️ Nextcloud — fichiers, agenda, contacts

**À quoi ça sert** : vos fichiers, votre calendrier, vos contacts, vos notes
et vos listes de tâches, accessibles depuis n'importe où — le remplaçant
maison de Google Drive.

- **Adresse** : `https://nextcloud.<domaine>`

### Pour commencer

1. Connectez-vous avec le bouton *« Se connecter via Authentik »*.
2. Glissez-déposez un fichier depuis votre ordinateur pour l'envoyer.
3. Dans le menu de gauche : **Calendrier**, **Contacts**, **Notes** (texte
   libre) et **Tâches** (listes à cocher partagées — une tâche avec une date
   apparaît aussi automatiquement dans le Calendrier).
4. Le dossier **Mediatheque** est partagé avec toute la famille : déposez-y
   un film ou un album pour qu'il apparaisse dans Jellyfin (voir plus bas).

!!! example "Capture à venir"
    Écran d'accueil Nextcloud après connexion — vue Fichiers.

### Agenda et contacts sur mobile

L'application Nextcloud ne synchronise pas l'agenda/les contacts elle-même :
elle renvoie vers une application tierce (par exemple **DAVx5** — payante
sur le Play Store, gratuite via F-Droid). Cette application ne propose pas
de connexion via Authentik, mais un **mot de passe d'application** scanné
par QR code :

1. Sur Nextcloud (navigateur) : **Réglages → Sécurité → « Appareils et
   sessions »**.
2. Donnez un nom à l'appareil, puis **« Créer un nouveau mot de passe
   d'application »**.
3. Un QR code s'affiche : scannez-le depuis l'application de synchronisation
   sur votre téléphone — serveur, identifiant et mot de passe se remplissent
   automatiquement.

!!! example "Capture à venir"
    QR code de mot de passe d'application dans Nextcloud.

## 🔑 Vaultwarden — mots de passe

**À quoi ça sert** : un coffre-fort qui retient tous vos mots de passe à
votre place, compatible avec l'application officielle Bitwarden (navigateur,
téléphone, ordinateur).

- **Adresse** : `https://vaultwarden.<domaine>`

### Pour commencer

1. Ouvrez l'adresse ci-dessus. Ici, pas de bouton « Authentik » : saisissez
   votre **adresse email** (celle de votre compte MyOwn), puis cliquez sur
   **« Utiliser l'authentification unique »** — et non sur *« Autre »*, qui
   demande un mot de passe maître classique. Vous êtes alors redirigé vers
   Authentik pour vous identifier, comme sur les autres services.
2. À cette première connexion, Vaultwarden vous demande de définir votre
   **mot de passe maître**. Le SSO prouve qui vous êtes, mais seul ce mot de
   passe peut déchiffrer votre coffre — d'où cette double étape :
   choisissez-le solide et dont vous vous souviendrez, personne ne peut vous
   le retrouver s'il est perdu, pas même l'administrateur du serveur. Aux
   connexions suivantes, ce mot de passe maître vous est redemandé après
   Authentik, pour déverrouiller le coffre.
3. Installez l'extension ou l'application Bitwarden, puis dans ses réglages
   changez le **serveur** pour l'adresse ci-dessus (Bitwarden pointe vers
   bitwarden.com par défaut) avant de vous connecter de la même façon :
   email, puis l'option d'authentification unique (voir encadré ci-dessous).
4. Ajoutez votre premier mot de passe avec le bouton **+**.

!!! example "Capture à venir"
    Réglage « Serveur auto-hébergé » dans l'application Bitwarden.

!!! note "Applications Bitwarden : option « Use single sign-on »"
    Une fois votre email saisi, ne cliquez pas sur *Continuer* (qui demande
    un mot de passe classique) : choisissez plutôt l'option distincte
    **« Use single sign-on »** (*« Utiliser l'authentification unique »* en
    français). Si un « identifiant SSO » est ensuite demandé, n'importe
    quelle valeur convient (tapez par exemple `myown`).

!!! warning "Avertissement Chrome « Dangerous site »"
    Un avertissement rouge plein écran peut apparaître pendant la
    redirection — faux positif connu de Chrome, sans rapport avec la
    sécurité réelle du site. Le bouton pour continuer est caché : cherchez
    un lien texte (souvent la phrase *« this unsafe site »*) plutôt qu'un
    vrai bouton, en dépliant les détails de l'avertissement si besoin.

## 📷 Immich — photos et vidéos

**À quoi ça sert** : le remplaçant maison de Google Photos — stockage,
albums, recherche parmi vos photos et vidéos, avec reconnaissance des
visages qui tourne localement (rien n'est envoyé à l'extérieur).

- **Adresse** : `https://immich.<domaine>`

### Pour commencer

1. Connectez-vous avec le bouton *« Se connecter via Authentik »*.
2. Glissez-déposez des photos ou vidéos depuis votre navigateur.
3. L'application mobile officielle Immich peut aussi être configurée pour
   pointer vers cette adresse, pour une sauvegarde automatique depuis votre
   téléphone.

!!! example "Capture à venir"
    Bibliothèque de photos après un premier import.

## 💬 Messagerie (Tuwunel)

**À quoi ça sert** : discussions texte et appels vidéo de groupe — pas
seulement avec la famille : ce serveur peut aussi discuter avec n'importe
qui possédant un compte sur un autre serveur Matrix (comme email, mais pour
la messagerie).

- **Sur ordinateur** : [Element Web](https://app.element.io) (aucune
  installation nécessaire)
- **Sur mobile** : **Element X**, disponible sur le Play Store et l'App
  Store

### Pour commencer

#### Sur ordinateur (Element Web)

1. Ouvrez [app.element.io](https://app.element.io).
2. Sur l'écran de connexion, cliquez sur **Modifier** en face du serveur
   proposé par défaut, et saisissez `<domaine>`.
3. Connectez-vous via Authentik. Votre identité est
   `@votre-prenom:<domaine>`.
4. Dans une conversation, un bouton d'appel démarre un appel vidéo de
   groupe.

#### Sur mobile (Element X)

1. Installez **Element X** depuis le Play Store ou l'App Store.
2. Au démarrage, choisissez l'option pour un **serveur personnalisé** et
   saisissez `<domaine>`.
3. Connectez-vous via Authentik.

!!! note "État du système du foyer"
    Vous êtes ajouté automatiquement au salon
    [#etat-du-systeme](https://matrix.to/#/#etat-du-systeme:<domaine>) dès
    votre première connexion — il prévient en cas de panne d'un service. Si
    votre compte existait déjà avant la mise en place de cet ajout
    automatique, cliquez sur le lien pour le rejoindre manuellement (la
    recherche de salon dans Element ne trouve pas toujours les alias
    existants).

## ✉️ Mailu — courrier électronique

**À quoi ça sert** : une boîte mail complète (webmail, anti-spam) sur le
domaine `<domaine>` — le remplaçant maison de Gmail/Outlook.

- **Adresse** : `https://mailu.<domaine>`

### Pour commencer

1. Connectez-vous via Authentik — pas de formulaire de connexion séparé, la
   page redirige directement.
2. Votre adresse mail est automatiquement créée à cette première connexion,
   à partir de l'email de votre compte MyOwn.

!!! warning "Adresse en @<domaine> requise"
    Si votre compte MyOwn utilise encore un email extérieur (Gmail...), la
    connexion à Mailu est refusée. Demandez à l'administrateur de mettre à
    jour votre email vers une adresse `@<domaine>` avant votre première
    connexion.

### Lier votre carnet d'adresses Nextcloud

Le webmail affiche vos contacts Nextcloud directement à la composition,
ajoutés en libre-service, comme l'authentificateur plus haut.

1. Dans le webmail, **Paramètres → CardDAV**, puis **+**.
2. Renseignez :
   - **URL** : `https://nextcloud.<domaine>/remote.php/dav/`
   - **Nom d'utilisateur** : votre identifiant Nextcloud interne — **pas**
     votre email. S'il n'est pas visible dans vos réglages Nextcloud,
     demandez-le à l'administrateur.
   - **Mot de passe** : un **mot de passe d'application** généré dans
     Nextcloud (**Paramètres → Sécurité → « Appareils et sessions »**), pas
     votre mot de passe MyOwn habituel.

!!! example "Capture à venir"
    Formulaire d'ajout CardDAV dans le webmail Mailu.

### Sur mobile (application FairEmail)

Mailu ne propose pas de connexion via Authentik pour les applis mail
(IMAP/SMTP — technologie différente du web, non prise en charge ici). On
utilise à la place un **jeton d'authentification**, propre à chaque
appareil.

**1. Créer le jeton** (dans le webmail, une seule fois par appareil) :

1. `https://mailu.<domaine>` → menu de gauche, section **« Mon
   compte »** → **« Jetons d'authentification »**.
2. Bouton **« Nouveau jeton »** en haut à droite.
3. Champ **« Commentaire »** : un nom pour vous y retrouver (ex.
   « Téléphone »). Le champ « Adresse IP autorisée » reste vide.
4. **« Enregistrer »** — le jeton ne s'affiche qu'une seule fois :
   copiez-le immédiatement.

**2. Configurer FairEmail** — installez
[FairEmail](https://f-droid.org/en/packages/eu.faircode.email/) (F-Droid ou
Play Store), puis configuration **manuelle** (pas l'assistant automatique,
qui ne connaît pas Mailu) :

1. Écran principal des réglages → **« Manual setup and account options »**
   (sous l'assistant) → **« Accounts »** → **« + »**.
2. Choisissez **« Custom »** dans la liste des fournisseurs, puis
   renseignez :
    - **Host** : `mailu.<domaine>`
    - **Port** : `993`
    - **Encryption** : SSL/TLS
    - **User name** : votre adresse complète `@<domaine>`
    - **Password** : le jeton créé à l'étape précédente
3. **« Check »**, vérifiez les dossiers détectés, puis **« Save »** en
   laissant **« Add related identity »** coché.
4. FairEmail tente ensuite une configuration automatique de l'envoi (SMTP),
   qui échoue pour Mailu — un écran d'**identité** s'affiche pour la suite
   en manuel :
    - **Host** : `mailu.<domaine>`
    - **Port** : `465`
    - **Encryption** : SSL/TLS
    - **User name** : la même adresse `@<domaine>`
    - **Password** : le même jeton
    - Renseignez aussi le nom d'expéditeur demandé sur cet écran.

!!! example "Capture à venir"
    Écran de création d'un jeton d'authentification dans Mailu.

## 🎬 Jellyfin — films et musique

**À quoi ça sert** : votre bibliothèque de films, séries et musique, en
streaming sur tous vos écrans.

- **Adresse** : `https://jellyfin.<domaine>`

### Pour commencer

1. Connectez-vous via Authentik — votre compte Jellyfin est créé
   automatiquement à la première connexion.
2. Pour ajouter un film ou un album : déposez le fichier dans le dossier
   **Mediatheque** de Nextcloud (voir plus haut) — Jellyfin le détecte et
   l'affiche après une courte mise à jour automatique.

!!! example "Capture à venir"
    Écran d'accueil Jellyfin avec la bibliothèque de films.

## 🛡️ Filtrage des publicités (à la maison)

**À quoi ça sert** : à la maison, la plupart des publicités et des traqueurs
sont bloqués automatiquement pour tous les appareils connectés à la box —
rien à installer ni à configurer.

!!! tip "Un site ou une appli ne marche plus correctement à la maison ?"
    Il arrive qu'un site légitime soit bloqué par erreur (bouton qui ne
    répond pas, page incomplète, appli qui ne charge pas). Si le problème
    disparaît en 4G ou hors de la maison, c'est probablement ça : prévenez
    l'administrateur en lui indiquant le site ou l'appli concernés, il peut
    le débloquer en quelques secondes.

## 🟢 État du système

**À quoi ça sert** : vérifier en un coup d'œil que tout fonctionne, sans
avoir à demander à l'administrateur.

- **Adresse** : `https://status.<domaine>`

Vert = tout va bien. En cas de panne, un message est aussi posté
automatiquement dans le salon
[#etat-du-systeme](https://matrix.to/#/#etat-du-systeme:<domaine>).
