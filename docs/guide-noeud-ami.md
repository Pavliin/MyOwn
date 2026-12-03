# Guide — mettre en place un nœud ami

Ce guide accompagne l'administrateur d'une installation MyOwn, du choix du matériel jusqu'au moment où la machine est branchée chez l'ami. Les commandes de référence, le fonctionnement détaillé et la reprise après sinistre sont dans le [manuel admin](manuel-admin.md#nud-ami-copie-hors-machine-des-sauvegardes).

## À quoi ça sert

Chaque nuit, MyOwn sauvegarde les données de chaque service : photos, fichiers, mots de passe, messages, mails. Ces sauvegardes sont sur **le même disque** que le serveur. Si ce disque meurt, ou si la maison brûle ou est cambriolée, tout part d'un coup : les données et leurs sauvegardes.

Le **nœud ami** est une petite machine installée chez un proche (un Raspberry Pi et un disque). Chaque nuit, le serveur lui envoie une copie de ses sauvegardes. C'est la règle classique des sauvegardes : une copie hors de la maison.

- **L'ami ne voit rien** : tout arrive chiffré, avec des clés qui restent sur le serveur. Il garde une boîte fermée.
- **La copie ne peut pas être détruite depuis le serveur** : le nœud ami accepte de nouvelles sauvegardes, jamais d'en effacer. Même un serveur piraté ne peut pas l'atteindre.
- **Rien à régler chez l'ami** : c'est le nœud qui appelle le serveur, par un tunnel chiffré (WireGuard). La box de l'ami n'a besoin d'aucune configuration.
- **Une panne chez l'ami n'est pas grave** : si le nœud est débranché quelques jours, la copie suivante rattrape ce qui manque.

## Ce qu'il faut

**Le matériel** :

| Élément | Conseil |
|---|---|
| Ordinateur | Raspberry Pi 4 ou 5. 2 Go de mémoire suffisent. Toute autre petite machine sous Debian ou Ubuntu convient aussi. |
| Alimentation | L'alimentation officielle du Pi (3 A pour le Pi 4, 5 A pour le Pi 5). Un chargeur de téléphone fait souvent défaut sous charge. |
| Carte du système | Une microSD **de marque**, 16 à 32 Go. Éviter les clés USB bas de gamme : une clé trop lente empêche le Pi de démarrer. |
| Disque des sauvegardes | Un disque USB d'au moins **deux fois** la taille actuelle des sauvegardes (voir ci-dessous). Un 2,5" alimenté par le Pi convient. Un 3,5" doit avoir sa propre alimentation. |
| Réseau | Un câble Ethernet. Le Wi-Fi marche, mais il est plus lent et moins fiable. |

**Pourquoi deux fois la taille** : le nœud ami n'efface jamais rien. Il garde aussi les anciennes versions, et son disque se remplit au rythme des changements (nouvelles photos, nouveaux fichiers). Pour connaître la taille actuelle des sauvegardes, sur le serveur :

```bash
sudo du -sch /var/lib/rancher/k3s/storage/*restic-repo*
```

**Côté serveur** :

- **Niveau C (accessible partout)** : c'est le cas simple. Le nœud ami appelle le serveur par son nom de domaine, qui suit l'adresse de la maison. Il faut une **redirection du port 51822 en UDP** sur la box de la maison, vers le serveur, ouverte à toutes les adresses sources. Si la box et le fournisseur d'accès donnent de l'IPv6, le nœud passera même directement par là.
- **Niveau B (accès à la maison seulement)** : le nom de domaine pointe vers l'adresse locale du serveur, inutilisable depuis chez l'ami. Le nœud ami reste possible si la box a une **adresse publique fixe** (c'est le cas chez beaucoup de fournisseurs) : le nœud appellera cette adresse. Il faut la même redirection UDP 51822. Ce port ne répond qu'aux machines qui ont la bonne clé : sans elle, il reste muet, et rien d'autre n'est ouvert.

**Côté ami**, il suffit de lui demander :

- une prise électrique et un port libre sur sa box (ou un câble jusqu'à elle) ;
- de laisser la machine branchée. Elle consomme quelques watts, et le disque ne tourne que pendant la copie de la nuit ;
- de prévenir s'il change de box ou déménage. En général, rebrancher suffit.

## Les étapes

On prépare tout **à la maison**, où la première copie (qui envoie tout) va beaucoup plus vite, puis on déplace la machine chez l'ami.

### 1. Préparer le Raspberry Pi

1. Sur un ordinateur, installer **Raspberry Pi Imager** depuis le site de Raspberry Pi (version récente : les versions anciennes des paquets de certaines distributions ignorent les réglages sans prévenir).
2. Créer une clé SSH dédiée au nœud ami :

    ```bash
    ssh-keygen -t ed25519 -f ~/.ssh/id_ed25519_noeud_ami -C "noeud-ami"
    ```

3. Dans Imager : appareil **Raspberry Pi 4** (ou 5), système **Raspberry Pi OS Lite (64-bit)** (rubrique *Raspberry Pi OS (other)*), stockage **la microSD**. Dans les réglages : nom d'hôte (par exemple `noeud-ami`), utilisateur, **SSH par clé publique** avec le contenu de `~/.ssh/id_ed25519_noeud_ami.pub`. Pas besoin de Wi-Fi si le Pi est en Ethernet.
4. Avant de retirer la carte, ouvrir le fichier `user-data` de la partition `bootfs` : il doit contenir le nom d'hôte, l'utilisateur et la clé. S'il ne contient que des commentaires, les réglages n'ont pas été appliqués. Voir le [manuel admin](manuel-admin.md#nud-ami-copie-hors-machine-des-sauvegardes) pour l'écrire soi-même.
5. Carte dans le Pi, câble Ethernet, alimentation. Après une à deux minutes, il apparaît sur le réseau (liste des appareils de la box) et on s'y connecte :

    ```bash
    ssh -i ~/.ssh/id_ed25519_noeud_ami <utilisateur>@<adresse du Pi>
    ```

### 2. Sécuriser l'accès et préparer le disque

Sur le Pi, couper la connexion SSH par mot de passe (seule la clé ouvrira) :

```bash
echo 'PasswordAuthentication no' | sudo tee /etc/ssh/sshd_config.d/10-cle-seulement.conf && sudo systemctl reload ssh
```

Brancher le disque sur un port USB bleu, puis le formater et le monter de façon permanente. **Tout ce qu'il contient sera effacé** : `lsblk` affiche les disques, vérifier que `/dev/sda` est bien le disque USB (taille, modèle) avant de continuer.

```bash
lsblk -o NAME,SIZE,MODEL,TRAN
```

```bash
sudo wipefs -a /dev/sda && printf 'label: gpt\n,,L\n' | sudo sfdisk /dev/sda
```

```bash
sudo mkfs.ext4 -L myown-ami -m 0 /dev/sda1
```

```bash
sudo mkdir -p /srv/myown-ami && echo "UUID=$(sudo blkid -s UUID -o value /dev/sda1) /srv/myown-ami ext4 defaults,noatime,nofail 0 2" | sudo tee -a /etc/fstab && sudo systemctl daemon-reload && sudo mount /srv/myown-ami
```

`nofail` permet au Pi de démarrer même si le disque est débranché. Enfin, récupérer les scripts de MyOwn :

```bash
sudo apt install -y git && git clone https://github.com/Pavliin/MyOwn.git ~/MyOwn
```

### 3. Relier le nœud au serveur

Sur le **serveur**, depuis sa copie du dépôt MyOwn :

```bash
sudo scripts/noeud-ami.sh brancher
```

Au niveau B, préciser l'adresse publique fixe de la box :

```bash
sudo MYOWN_AMI_ENDPOINT=<adresse publique de la box>:51822 scripts/noeud-ami.sh brancher
```

Le script crée le tunnel, l'ajoute à la sauvegarde des secrets, active la copie de chaque nuit, et écrit le fichier `~/myown-noeud-ami.conf`. Ce fichier contient la clé du nœud ami : le copier sur le Pi, puis le supprimer du serveur.

```bash
scp ~/myown-noeud-ami.conf <utilisateur>@<adresse du Pi>: && shred -u ~/myown-noeud-ami.conf
```

Sur le **Pi** :

```bash
cd ~/MyOwn && sudo scripts/noeud-ami-installer.sh installer ~/myown-noeud-ami.conf /srv/myown-ami/depots && shred -u ~/myown-noeud-ami.conf
```

Le script se termine par l'état du nœud : « serveur joint » veut dire que le tunnel fonctionne.

### 4. Faire la première copie

Sur le serveur :

```bash
sudo scripts/noeud-ami.sh copier
```

La première copie envoie tout : compter environ 50 Mo par seconde sur un réseau filaire, soit une petite heure pour 150 Go. Elle vérifie chaque sauvegarde reçue. Ensuite, `sudo scripts/noeud-ami.sh etat` affiche la dernière copie réussie de chaque service.

### 5. Tester comme si le Pi était chez l'ami

Avant de le déplacer, vérifier que le nœud joint le serveur **depuis l'extérieur**. Le partage de connexion d'un téléphone (en 4G ou 5G, pas sur le Wi-Fi de la maison) fait l'affaire :

1. Sur le Pi, se connecter au partage (le nom est sensible aux majuscules) ; le mot de passe est demandé :

    ```bash
    sudo nmcli device wifi connect "<nom du partage>" --ask
    ```

2. Débrancher le câble Ethernet du Pi.
3. Sur le serveur, après une minute :

    ```bash
    sudo wg show wg-ami endpoints
    ```

    L'adresse affichée doit être celle de l'opérateur mobile, et non une adresse de la maison.
4. Rebrancher l'Ethernet, puis oublier le partage sur le Pi (`sudo nmcli connection delete "<nom du partage>"`).

Si le Pi ne se reconnecte pas, c'est presque toujours la redirection UDP 51822 de la box de la maison : protocole UDP, destination le serveur, toutes les adresses sources. Le [manuel admin](manuel-admin.md#nud-ami-copie-hors-machine-des-sauvegardes) décrit comment le vérifier depuis une machine extérieure.

### 6. Le déplacer chez l'ami

Éteindre le Pi proprement (`sudo poweroff`), puis chez l'ami : Ethernet sur sa box, alimentation. Rien d'autre : le nœud rappelle le serveur seul. Pour vérifier, sur le serveur, `sudo scripts/noeud-ami.sh etat` doit afficher une poignée de main récente, puis, le lendemain matin, une copie réussie pour chaque service.

Si le nœud avait été relié avec l'adresse locale du serveur (installation sans domaine utilisable depuis l'extérieur), lui donner la bonne adresse avant de le débrancher :

```bash
sudo scripts/noeud-ami-installer.sh adresse <domaine ou adresse publique>:51822
```

## Ensuite

- **Suivi** : `sudo scripts/noeud-ami.sh etat` sur le serveur. Si la messagerie (Tuwunel) est installée, une copie qui échoue (nœud éteint, box de l'ami en panne) est signalée comme les autres tâches en échec, dans le salon des administrateurs.
- **Disque presque plein** : `sudo scripts/noeud-ami-installer.sh etat` sur le Pi affiche la place restante. Prévoir un disque plus grand avant qu'il soit plein, et repartir avec une première copie complète.
- **Changer d'ami, ou nœud perdu** : `MYOWN_AMI_RENOUVELER=1 sudo scripts/noeud-ami.sh brancher` sur le serveur crée de nouvelles clés. L'ancien nœud ne peut plus se connecter, et le nouveau reçoit tout à sa première copie.
- **Le jour où le serveur est perdu** : les sauvegardes se récupèrent depuis le nœud ami. La procédure est dans le manuel admin, [reprise après perte du serveur](manuel-admin.md#reprise-apres-perte-du-serveur).
