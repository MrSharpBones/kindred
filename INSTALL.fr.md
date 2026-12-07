# Installer Kindred

[English](INSTALL.md) · [Español](INSTALL.es.md) · **Français**

Ce guide t'accompagne étape par étape. Tu n'as besoin de rien connaître à la
programmation. Compte environ 30 minutes, surtout pour attendre la fin des
téléchargements.

> **L'installateur est en anglais,** comme LM Studio, le logiciel qui fait tourner
> l'IA. Dans ce guide, tu verras leurs messages tels qu'ils s'affichent, en anglais,
> avec leur traduction. Kindred lui-même peut fonctionner en français.

**Windows :**

- [Avant de commencer](#avant-de-commencer)
- [Installer : la méthode facile](#installer--la-méthode-facile)
- [Installer depuis un téléchargement](#installer-depuis-un-téléchargement)
- [Ce que fait l'installateur](#ce-que-fait-linstallateur)
- [Lancer Kindred](#lancer-kindred)
- [Mettre à jour](#mettre-à-jour)
- [Désinstaller](#désinstaller)
- [En cas de problème](#en-cas-de-problème)

**Mac et Linux :** [tout dans une section](#mac-et-linux)

**N'importe quel système :** [utiliser Kindred sur ton téléphone](#utiliser-kindred-sur-ton-téléphone) · [installer à la main](#installer-à-la-main)

## Avant de commencer

**Ton ordinateur a besoin de :**

| | Minimum | Recommandé |
| --- | --- | --- |
| Système | Windows 10 ou 11, 64 bits | Windows 11 |
| Mémoire (RAM) | 8 Go | 16 Go |
| Carte graphique | aucune : ça tourne sur le processeur, mais lentement | NVIDIA, AMD ou Intel avec 6 Go de mémoire vidéo ou plus |
| Espace disque libre | 10 Go | 15 Go |
| Autre | un micro et une connexion internet pour l'installation | un casque ou des écouteurs |

**Tu ne sais pas ce qu'il y a dans ton ordinateur ?** Appuie sur `Ctrl` + `Maj` +
`Échap` pour ouvrir le **Gestionnaire des tâches**, puis clique sur **Performances**.
**Mémoire** indique ta RAM. **GPU** indique ta carte graphique ; sa « Mémoire GPU
dédiée » est la mémoire vidéo. L'installateur vérifie aussi tout ça pour toi et te
prévient s'il manque quelque chose.

**À propos de la carte graphique.** Le modèle d'IA de Kindred tourne sur ton propre
ordinateur. Avec une carte graphique de 6 Go de mémoire vidéo ou plus, les réponses
commencent en une ou deux secondes. Sans, ça marche quand même, mais chaque réponse
peut prendre de 10 à 30 secondes.

**Tu n'as pas besoin des droits d'administrateur.** Tout s'installe uniquement pour ton
utilisateur Windows.

## Installer : la méthode facile

1. Ouvre le menu **Démarrer**, tape `PowerShell` et ouvre **Windows PowerShell**. Une
   fenêtre au fond bleu ou noir s'ouvre.
2. Copie cette ligne, colle-la dans cette fenêtre (un clic droit colle) et appuie sur
   `Entrée` :

   ```powershell
   irm https://raw.githubusercontent.com/MrSharpBones/kindred/main/install.ps1 | iex
   ```

3. L'installateur vérifie ton ordinateur et te montre son plan. Appuie sur `Entrée` pour
   continuer.
4. Patiente. Le modèle d'IA fait environ 6 Go, donc cette partie peut être longue avec
   une connexion lente. Si LM Studio ouvre une fenêtre pendant l'installation, tu peux
   passer ses écrans d'accueil et la laisser ouverte.
5. Quand il affiche **Kindred is installed** (« Kindred est installé »), appuie sur
   `Entrée` pour le lancer.

Kindred s'installe dans `%LOCALAPPDATA%\Kindred` (par exemple
`C:\Users\toi\AppData\Local\Kindred`). Une icône **Kindred** est ajoutée sur ton bureau
et dans le menu Démarrer.

> **Est-ce sûr de coller une commande comme ça ?** C'est une bonne question. Cette
> ligne télécharge [install.ps1](install.ps1) depuis ce projet et l'exécute. Tu peux
> lire le script d'abord : c'est du texte simple, avec des commentaires (en anglais).
> Si tu préfères ne pas l'exécuter directement depuis internet, utilise la méthode
> suivante.

## Installer depuis un téléchargement

1. Télécharge [kindred.zip](https://github.com/MrSharpBones/kindred/releases/latest/download/kindred.zip). C'est la dernière version publiée ; la
   [page des versions](https://github.com/MrSharpBones/kindred/releases/latest) indique ce qui est nouveau (en anglais).
2. Trouve le ZIP dans ton dossier Téléchargements. Fais un clic droit dessus et choisis
   **Extraire tout…**. Choisis un endroit où tu vas le garder, par exemple ton dossier
   Documents.
3. Ouvre le dossier extrait et double-clique sur **Install Kindred.bat**.
4. Si Windows affiche **« Windows a protégé votre ordinateur »**, clique sur
   **Informations complémentaires**, puis sur **Exécuter quand même**. Windows affiche
   ce message pour tout script téléchargé sur internet qui ne vient pas d'un grand
   éditeur.
5. Suis les étapes 3 à 5 de [la méthode facile](#installer--la-méthode-facile).

Si tu utilises git, tu peux aussi faire
`git clone https://github.com/MrSharpBones/kindred.git` et lancer
**Install Kindred.bat** dans la copie.

Ne déplace pas le dossier après l'installation. Si tu le déplaces, relance
**Install Kindred.bat** pour que les raccourcis pointent vers le nouvel endroit.

## Ce que fait l'installateur

L'installateur explique son plan et demande une seule fois avant de changer quoi que ce
soit. Chaque étape est sautée si elle est déjà faite, donc tu peux le relancer quand tu
veux pour réparer une installation.

1. **Il vérifie ton ordinateur :** version de Windows, mémoire, carte graphique et
   espace disque.
2. **Python 3.12**, le langage dans lequel Kindred est écrit. Si tu n'as pas Python
   3.11, 3.12 ou 3.13, l'installateur installe la 3.12 avec
   [winget](https://learn.microsoft.com/windows/package-manager/winget/), l'installateur
   d'applications de Windows.
3. **Un environnement Python privé.** Les paquets de Kindred vont dans un dossier
   `.venv` à l'intérieur du dossier de Kindred, donc ils ne touchent à rien d'autre sur
   ton ordinateur.
4. **[LM Studio](https://lmstudio.ai)**, le logiciel gratuit qui fait tourner le modèle
   d'IA. Il est installé avec winget si tu ne l'as pas.
5. **Le modèle d'IA**, [Gemma 4 E4B](https://huggingface.co/google/gemma-4-e4b),
   environ 6 Go, téléchargé via LM Studio.
6. **Le modèle de reconnaissance vocale**, Whisper « small », environ 0,5 Go. Il
   transforme ta voix en texte sur ton ordinateur.
7. **Des raccourcis** sur ton bureau et dans le menu Démarrer.

Installer Python et LM Studio avec winget veut dire accepter leurs conditions de
licence ; l'installateur te le dit avant de continuer.

**Options d'Install Kindred.bat.** Tu peux les ajouter en le lançant depuis une invite
de commandes, par exemple `"Install Kindred.bat" -DryRun`. Avec la ligne PowerShell,
utilise plutôt cette forme :

```powershell
& ([scriptblock]::Create((irm https://raw.githubusercontent.com/MrSharpBones/kindred/main/install.ps1))) -DryRun
```

Les options sont :

| Option | Ce qu'elle fait |
| --- | --- |
| `-DryRun` | Vérifie ton ordinateur et montre le plan, sans rien changer |
| `-Yes` | Ne demande pas avant de continuer |
| `-SkipModels` | Ne télécharge pas les modèles d'IA et de voix maintenant |
| `-NoShortcuts` | Ne crée pas de raccourcis |
| `-Headless` | Installe le service en arrière-plan de LM Studio (llmster) au lieu de l'application LM Studio. Utilise-la si tu ne veux jamais voir la fenêtre de LM Studio. |
| `-NoLaunch` | Ne propose pas de lancer Kindred à la fin |

## Lancer Kindred

Double-clique sur l'icône **Kindred** de ton bureau, ou trouve Kindred dans le menu
Démarrer.

1. Une fenêtre noire s'ouvre. C'est le moteur de Kindred. **Laisse-la ouverte pendant
   que tu parles ; si tu la fermes, Kindred se ferme.** Tu peux la réduire.
2. L'application s'ouvre dans sa propre fenêtre. La première fois, elle met environ une
   minute à charger le modèle.
3. Si ton ordinateur est en français, l'application s'ouvre en français. Sinon, dans
   **Your language** (« ta langue »), choisis **Français** et l'application passe en
   français. Si tu pratiques l'anglais ou l'espagnol, tu verras les corrections et les
   explications en français.
4. Choisis la langue que tu veux pratiquer, quelqu'un à qui parler, ton niveau et un
   sujet, puis appuie sur **Commencer**.
5. Autorise le micro quand le navigateur le demande.
6. Parle. Quand tu fais une pause, on te répond.

**Conseils :**

- **Utilise un casque ou des écouteurs** si tu peux. Sinon, le micro peut entendre la
  voix qui sort de tes haut-parleurs.
- Si on te répond avant que tu aies fini, choisis une valeur plus longue dans
  **Pause avant la réponse**.
- Tu peux écrire au lieu de parler, en bas de la conversation.
- Clique sur n'importe quel mot ou phrase qu'on te dit pour en voir la traduction.
- Tu peux aussi parler depuis ton téléphone : voir [Utiliser Kindred sur ton téléphone](#utiliser-kindred-sur-ton-téléphone).

## Mettre à jour

- **Si tu as utilisé la méthode facile :** relance la même ligne PowerShell. Elle
  télécharge la dernière version de Kindred par-dessus l'ancienne. Tes conversations,
  souvenirs et réglages sont conservés.
- **Si tu as téléchargé le ZIP :** télécharge et extrais le nouveau ZIP. Copie tes
  dossiers `memories` et `sessions` (et `config.json`, si tu en as créé un) de l'ancien
  dossier vers le nouveau. Puis lance **Install Kindred.bat** dans le nouveau dossier.
- **Si tu as utilisé git :** lance `git pull`, puis **Install Kindred.bat**.

## Désinstaller

Double-clique sur **Uninstall Kindred.bat** dans le dossier de Kindred, ou choisis
**Uninstall Kindred** dans le dossier Kindred du menu Démarrer.

1. Il supprime les raccourcis et l'environnement Python de Kindred.
2. Il demande avant de supprimer tes conversations, souvenirs et réglages.
3. Il demande avant de supprimer le modèle de reconnaissance vocale.

Il laisse Python, LM Studio et le modèle d'IA en place, parce que d'autres programmes
peuvent les utiliser. Pour les supprimer :

- **Le modèle d'IA :** dans LM Studio, ouvre **My Models** (« mes modèles ») et
  supprime `google/gemma-4-e4b`.
- **LM Studio et Python :** dans Windows, ouvre **Paramètres > Applications >
  Applications installées** et désinstalle-les.

## En cas de problème

L'installateur écrit ses messages en anglais. Voici les plus courants, avec ce qu'ils
veulent dire.

**"winget isn't available."** (« winget n'est pas disponible »). winget est fourni avec
Windows 11 et les versions récentes de Windows 10, sous le nom **Programme
d'installation d'application**. Installe ou mets à jour le
[Programme d'installation d'application depuis le Microsoft Store](https://apps.microsoft.com/detail/9nblggh4nns1),
puis relance l'installateur. Ou installe toi-même
[Python 3.12](https://www.python.org/downloads/) et [LM Studio](https://lmstudio.ai) ;
l'installateur les utilisera.

**"Python was installed but can't be found yet."** (« Python a été installé, mais il
est encore introuvable »). Ferme la fenêtre PowerShell, ouvres-en une nouvelle et
relance l'installateur.

**"LM Studio's 'lms' tool isn't set up yet."** (« l'outil 'lms' de LM Studio n'est pas
encore configuré »). Ouvre LM Studio. S'il le demande, termine ses écrans d'accueil.
Puis relance l'installateur. S'il affiche toujours ce message, dans LM Studio ouvre
**Settings > Developer** (« Réglages > Développeur ») et choisis d'installer l'outil en
ligne de commande **lms**.

**Le téléchargement du modèle s'est arrêté.** Relance l'installateur ; il reprend où il
s'était arrêté. Tu peux aussi le télécharger toi-même dans LM Studio : ouvre
**Discover** (« découvrir »), cherche `gemma-4-e4b` et télécharge
**google/gemma-4-e4b**.

**La fenêtre de Kindred dit que le modèle n'est pas prêt, ou les réponses sont très
lentes.**

- Vérifie que rien d'autre n'utilise beaucoup la carte graphique, comme un jeu.
- Dans LM Studio, vérifie que **google/gemma-4-e4b** est bien téléchargé.
- Sur un ordinateur sans carte graphique adaptée, des réponses lentes sont normales.
- Avec une carte graphique de moins de 6 Go, essaie un contexte plus petit : crée
  `config.json` (voir [Configuration](README.md#configuration), en anglais) et mets
  `context_length` à `8192`.

**Il ne m'entend pas.** Appuie sur **Tester mon micro** sur l'écran d'accueil : il te
dit ce qui ne va pas avec des mots simples. Si ça ne règle pas le problème :

- Vérifie que le navigateur a le droit d'utiliser le micro : clique sur l'icône à
  gauche de la barre d'adresse.
- Choisis le bon micro dans **Micro**, en bas de l'application.
- Dans Windows, ouvre **Paramètres > Confidentialité et sécurité > Microphone** et
  vérifie que les applications peuvent l'utiliser.

**Il n'y a pas de voix.** Les voix viennent du service de synthèse vocale en ligne de
Microsoft, donc elles ont besoin d'une connexion internet. Vérifie que tu es connecté.

**« Windows a protégé votre ordinateur ».** Clique sur **Informations
complémentaires**, puis sur **Exécuter quand même**. Voir
[Installer depuis un téléchargement](#installer-depuis-un-téléchargement).

**PowerShell dit que l'exécution de scripts est désactivée.** Utilise plutôt
**Install Kindred.bat** ; il permet à l'installateur de tourner sans changer les
réglages de ton système.

**Autre chose.** Relance l'installateur avec `-DryRun` et regarde ce qu'il indique.
Kindred écrit aussi des informations de diagnostic dans le dossier `logs`. Si tu es
bloqué, [ouvre une issue](https://github.com/MrSharpBones/kindred/issues) et décris ce
que tu vois ; tu peux écrire en français. N'y mets rien de personnel tiré de tes
conversations.

## Mac et Linux

### Ce qu'il te faut

| | Minimum | Recommandé |
| --- | --- | --- |
| Mac | n'importe quel Mac avec macOS 11 ou plus récent | un Mac Apple Silicon (M1 ou plus récent) avec 16 Go de mémoire |
| Linux | 64 bits, Intel/AMD ou ARM ; Ubuntu, Debian, Fedora, Arch et similaires | une carte graphique NVIDIA ou AMD avec 6 Go de mémoire vidéo ou plus |
| Mémoire (RAM) | 8 Go | 16 Go |
| Espace disque libre | 10 Go | 15 Go |
| Autre | un micro, une connexion internet pour l'installation, et Chrome, Edge, Chromium ou Brave | un casque ou des écouteurs |

**Sur un Mac,** Apple Silicon (M1, M2, M3 ou plus récent) fait bien tourner le modèle,
parce que le processeur et la partie graphique partagent la mémoire. Pour savoir ce que
tu as, ouvre le menu Pomme et choisis **À propos de ce Mac** : il indique **Puce :
Apple M…** ou **Processeur : Intel…**. Les Mac Intel fonctionnent, mais chaque réponse
peut prendre de 10 à 30 secondes.

**Sous Linux,** une carte graphique NVIDIA marche le mieux. Vérifie que son pilote est
installé (`nvidia-smi` doit afficher ta carte). Les cartes AMD fonctionnent via Vulkan.
Sans carte graphique, ça tourne sur le processeur, lentement.

**Tu n'as pas besoin du mot de passe administrateur,** à une exception près : sous
Linux, LM Studio a besoin d'une bibliothèque système appelée libatomic. La plupart des
systèmes l'ont déjà. Si ce n'est pas le cas du tien, l'installateur te le dit et te
demande avant de l'installer, ce qui demande ton mot de passe.

### Installer

1. Ouvre le **Terminal**. Sur un Mac, appuie sur `Cmd` + `Espace`, tape `Terminal` et
   appuie sur `Entrée`. Sous Linux, il est dans le menu des applications, ou appuie sur
   `Ctrl` + `Alt` + `T` sur la plupart des systèmes.
2. Copie cette ligne, colle-la dans le Terminal et appuie sur `Entrée` :

   ```bash
   curl -fsSL https://raw.githubusercontent.com/MrSharpBones/kindred/main/install.sh | bash
   ```

3. L'installateur vérifie ton ordinateur et te montre son plan. Appuie sur `Entrée` pour
   continuer.
4. Patiente pendant qu'il télécharge tout ; le modèle d'IA fait environ 6 Go.
5. Quand il affiche **Kindred is installed** (« Kindred est installé »), appuie sur
   `Entrée` pour le lancer.

Kindred s'installe dans `~/Library/Application Support/Kindred` sur un Mac, ou dans
`~/.local/share/kindred` sous Linux.

Pour voir le plan sans rien changer, ajoute `-s -- --dry-run` après `bash` :

```bash
curl -fsSL https://raw.githubusercontent.com/MrSharpBones/kindred/main/install.sh | bash -s -- --dry-run
```

> Comme sous Windows, tu peux [lire install.sh](install.sh) avant de l'exécuter. Pour ne
> pas l'exécuter directement depuis internet, télécharge [kindred.tar.gz](https://github.com/MrSharpBones/kindred/releases/latest/download/kindred.tar.gz),
> ouvre-le pour l'extraire et, dans le Terminal, lance `bash install.sh` dans le dossier extrait. Sur un Mac, utilise le
> Terminal plutôt qu'un double-clic : macOS empêche d'ouvrir par double-clic les scripts
> téléchargés dans un ZIP.

**Options**, à ajouter après `bash -s --` (avec la ligne) ou après `bash install.sh`
(avec le téléchargement) :

| Option | Ce qu'elle fait |
| --- | --- |
| `--dry-run` | Vérifie ton ordinateur et montre le plan, sans rien changer |
| `--yes` | Ne demande pas avant de continuer |
| `--skip-models` | Ne télécharge pas les modèles d'IA et de voix maintenant |
| `--skip-lmstudio` | N'installe ni ne configure LM Studio, par exemple si tu le fais tourner sur un autre ordinateur |
| `--no-shortcuts` | N'ajoute pas Kindred aux Applications ni au menu des applications |
| `--no-launch` | Ne propose pas de lancer Kindred à la fin |

### Ce que fait l'installateur

1. **Il vérifie ton ordinateur :** système, mémoire, partie graphique et espace disque.
2. **[uv](https://docs.astral.sh/uv/)**, un petit outil gratuit qui télécharge une copie
   privée de Python 3.12 pour Kindred. Il ne change ni le Python de ton système, ni les
   réglages de ton terminal. Il va dans `~/.local/bin`.
3. **Un environnement Python privé** dans le dossier `.venv` de Kindred, avec les
   paquets de Kindred.
4. **LM Studio.** Si tu as déjà l'application LM Studio, Kindred l'utilise. Sinon,
   l'installateur installe **llmster**, le service officiel en arrière-plan de LM
   Studio : le même moteur, sans la fenêtre. Il va dans `~/.lmstudio`.
5. **Le modèle d'IA,** Gemma 4 E4B, environ 6 Go. Sur un Mac Apple Silicon, LM Studio
   choisit la version faite pour Mac.
6. **Le modèle de reconnaissance vocale,** Whisper « small », environ 0,5 Go.
7. **Un raccourci.** Sur un Mac, une application **Kindred** dans le dossier
   Applications de ton dossier personnel, qui apparaît aussi dans Launchpad et
   Spotlight. Sous Linux, une entrée dans le menu des applications.

### Lancer Kindred

Ouvre **Kindred** depuis Applications, Launchpad ou Spotlight (Mac) ou depuis le menu
des applications (Linux). Ou, dans le Terminal, lance `start-kindred.sh` dans le
dossier de Kindred.

Une fenêtre de Terminal s'ouvre. C'est le moteur de Kindred : **laisse-la ouverte
pendant que tu parles ; si tu la fermes, Kindred se ferme.** L'application s'ouvre
dans sa propre fenêtre Chrome, Edge, Chromium ou Brave. Si tu n'en as aucun, elle
s'ouvre dans ton navigateur habituel ; Kindred est testé dans Chrome et Edge. Le reste
est comme sous Windows : voir [Lancer Kindred](#lancer-kindred), qui explique comment
mettre l'application en français.

### Mettre à jour

Relance la ligne d'installation. Elle télécharge la dernière version de Kindred
par-dessus l'ancienne et garde tes conversations, souvenirs et réglages. Si tu as
installé depuis un ZIP ou avec git, mets à jour le dossier (copie tes `memories` et
`sessions`, ou fais `git pull`) et lance `bash install.sh` dedans.

### Désinstaller

Dans le Terminal, lance le désinstallateur de Kindred :

```bash
bash ~/Library/Application\ Support/Kindred/uninstall.sh     # Mac
bash ~/.local/share/kindred/uninstall.sh                     # Linux
```

Il supprime le raccourci et l'environnement Python de Kindred. Il demande avant de
supprimer tes conversations et souvenirs, le modèle de voix et le dossier de Kindred.
Il ne touche pas à LM Studio, au modèle d'IA ni à uv, et à la fin il explique (en
anglais) comment les supprimer.

### En cas de problème

**"LM Studio needs the system library libatomic."** (« LM Studio a besoin de la
bibliothèque système libatomic »). Laisse l'installateur l'installer, ou lance la
commande qu'il t'indique, puis relance l'installateur.

**"LM Studio's 'lms' tool isn't set up yet."** (« l'outil 'lms' de LM Studio n'est pas
encore configuré »). Si tu as l'application LM Studio, ouvre-la une fois et termine ses
écrans d'accueil, puis relance l'installateur.

**Les réponses sont très lentes.** Sous Linux, vérifie que le pilote de ta carte
graphique fonctionne (`nvidia-smi` pour NVIDIA). Sur un Mac Intel ou sans carte
graphique, des réponses lentes sont normales. Tu peux aussi essayer un contexte plus
petit : mets `context_length` à `8192` dans `config.json` (voir
[Configuration](README.md#configuration), en anglais).

**Il ne m'entend pas.** Appuie d'abord sur **Tester mon micro** sur l'écran d'accueil.
Sur un Mac, ouvre **Réglages Système > Confidentialité et sécurité > Microphone** et
vérifie que ton navigateur est autorisé. Vérifie ensuite l'autorisation du micro dans
le navigateur lui-même, pour la page.

**Autre chose.** Lance l'installateur avec `--dry-run` et regarde ce qu'il indique. Les
informations de diagnostic de Kindred sont dans son dossier `logs`. Si tu es bloqué,
[ouvre une issue](https://github.com/MrSharpBones/kindred/issues) ; tu peux écrire en
français.

## Utiliser Kindred sur ton téléphone

Kindred a un compagnon facultatif pour le téléphone : parle depuis ton téléphone,
n'importe où chez toi, pendant que ton ordinateur fait le travail. La batterie du
téléphone le remarque à peine. Ça marche sur Android et sur iPhone, dans le navigateur
du téléphone, sans rien installer dessus.

1. Lance Kindred sur ton ordinateur comme d'habitude.
2. En bas de l'écran d'accueil, choisis **📱 Utiliser sur ton téléphone** et active
   **Compagnon sur le téléphone**.
3. Si Windows demande s'il faut laisser Python utiliser tes réseaux, choisis
   **Autoriser l'accès**.
4. Scanne le code QR avec l'appareil photo du téléphone et ouvre le lien. Le téléphone et
   l'ordinateur doivent être sur le même wifi.
5. Le téléphone prévient que la connexion n'est pas privée. C'est normal : la page vient
   de ton propre ordinateur, pas d'internet, et aucune autorité publique ne se porte
   garante d'un ordinateur à la maison. Touche **Paramètres avancés** puis **Continuer**
   (Android), ou **Afficher les détails** puis **visiter ce site web** (iPhone).
6. Autorise le micro, indique ton prénom et ta langue, et commence à parler.

Pour avoir une icône Kindred sur le téléphone, choisis **Ajouter à l'écran d'accueil**
dans le menu du navigateur. Laisse Kindred ouvert sur l'ordinateur pendant que tu
utilises le téléphone. Le compagnon reste activé, même après un redémarrage, jusqu'à ce
que tu le désactives au même endroit.

**Sur un iPhone :**

- Ouvre le lien du code dans **Safari**. Pour ajouter l'icône, touche le bouton
  **Partager**, puis **Sur l'écran d'accueil**, et laisse **Ouvrir comme app web** activé
  s'il est proposé. L'icône ouvre alors Kindred en plein écran, comme une application, et
  reste associée.
- Autorise le micro quand on te le demande. Kindred joue la voix sur le haut-parleur :
  pendant qu'elle parle, il met le micro au repos, parce qu'un iPhone joue le son d'une
  page dans l'écouteur des appels, très bas, tant que le micro est ouvert. Avec
  **Interrompre en parlant** activé, le micro reste ouvert : utilise des écouteurs.
- Un iPhone arrête l'écoute d'une page web quand l'écran se verrouille ou que tu passes à
  une autre application. Garde Kindred au premier plan pendant que tu parles.
- Si l'icône de l'écran d'accueil n'affiche qu'une erreur de connexion, utilise le
  certificat de confiance de **Hors de chez toi** (voir
  [Utiliser Kindred hors de chez toi](#utiliser-kindred-hors-de-chez-toi)), avec Tailscale
  sur l'iPhone : la page s'ouvre alors sans aucun avertissement, chez toi aussi.

**Qui peut l'utiliser :** seulement les téléphones qui ont scanné le code. Les autres
personnes sur ton wifi voient une page qui leur demande de le scanner. Pour déconnecter
tous les téléphones, choisis **Déconnecter tous les téléphones**, puis scanne le nouveau
code pour associer le tien de nouveau. Tant que le compagnon est désactivé, Kindred ne
s'utilise que sur ton ordinateur.

**Si le téléphone n'ouvre pas la page :**

- Vérifie que les deux sont sur le même wifi : pas un réseau invité, ni les données
  mobiles.
- **Windows :** ton wifi est peut-être réglé comme réseau public, ou Python a été bloqué.
  Dans **Paramètres > Réseau et Internet > Wi-Fi**, ouvre ton réseau et choisis **Réseau
  privé**. Puis, dans **Sécurité Windows > Pare-feu et protection du réseau > Autoriser
  une application via le pare-feu**, coche **Privé** pour Python.
- **Mac :** si le coupe-feu est activé (**Réglages Système > Réseau > Coupe-feu**),
  autorise les connexions entrantes pour Python.
- **Linux :** si tu utilises un pare-feu comme ufw, autorise le port :
  `sudo ufw allow 8766/tcp`.
- Si le panneau dit que le compagnon a besoin d'une installation plus récente, relance
  l'installateur (voir [Mettre à jour](#mettre-à-jour)).
- Si ta box donne une nouvelle adresse à ton ordinateur, l'ancien lien ne marche plus :
  scanne le code de nouveau.

## Utiliser Kindred hors de chez toi

Le compagnon sur le téléphone fonctionne aussi hors de chez toi : en données mobiles, au
travail, chez un ami. Il utilise [Tailscale](https://tailscale.com), une application
gratuite (pour un usage personnel).

**Pourquoi Tailscale va sur les deux appareils.** Chez toi, ton téléphone joint ton
ordinateur par ton wifi. Hors de chez toi, il ne peut pas : ta box ne laisse pas entrer
internet, et c'est ce qui protège ton ordinateur. Tailscale relie tes propres appareils
dans un petit réseau privé à eux, et **chaque appareil doit en faire partie** : ton
ordinateur, pour être joignable, et ton téléphone, pour le joindre. Se connecter sur les
deux avec le même compte, c'est ce qui les met dans le même réseau. Tes conversations
vont directement entre eux, chiffrées de bout en bout. Les serveurs de Tailscale les
aident seulement à se trouver, et Kindred n'a aucun serveur à lui entre les deux. Rien à
changer sur ta box.

### La mise en place (une dizaine de minutes, une seule fois)

Fais-la chez toi, avec ton téléphone sur ton wifi, et dans cet ordre :

1. **Sur ton ordinateur, dans Kindred :** ouvre **📱 Utiliser sur ton téléphone**, active
   **Compagnon sur le téléphone** et regarde sous **Hors de chez toi**. Chaque étape est
   cochée dès qu'elle marche.
   - **Installer Tailscale.** Sous Windows, Kindred l'installe avec winget dans une
     fenêtre que tu peux suivre ; Windows te demande de confirmer. Sinon, il ouvre la
     page de téléchargement (Mac) ou affiche une ligne à lancer dans un terminal (Linux).
   - **Se connecter.** Choisis **Se connecter** et connecte-toi avec Google, Microsoft,
     Apple ou GitHub. (Sous Linux, lance `sudo tailscale up` et ouvre le lien affiché.)
     Retiens quel compte tu as utilisé : le téléphone a besoin du même.
2. **Sur ton téléphone :** installe **Tailscale** depuis le Play Store ou l'App Store,
   ouvre-le, connecte-toi avec **le même compte** et active-le. Android demande si tu
   autorises une connexion VPN, et l'iPhone demande d'ajouter une configuration VPN :
   accepte. C'est le réseau privé de Tailscale, pas un service qui voit ta navigation.
   Une fois activé, ton ordinateur apparaît dans la liste des appareils de l'application
   Tailscale.
3. **Associe, ou associe à nouveau :** une fois les deux connectés, le code QR de **📱
   Utiliser sur ton téléphone** contient aussi l'adresse Tailscale de ton ordinateur.
   Scanne-le **maintenant**, même si tu avais déjà associé ton téléphone : un code
   scanné avant la mise en place de Tailscale n'a pas cette adresse.
   - **L'application Kindred pour Android :** scanne le code depuis l'application. Si elle
     était déjà associée et dit ne pas trouver ton ordinateur, choisis **Scanner à
     nouveau le code**. **Saisir l'adresse** marche aussi : tape l'adresse Tailscale
     affichée sous le code.
   - **Le navigateur d'un téléphone (iPhone aussi) :** scanne le deuxième code, sous
     **Hors de chez toi**, puis ajoute la page à tes favoris ou à ton écran d'accueil. Le
     navigateur affiche le même avertissement unique qu'à la maison.
4. **Essaie :** coupe le wifi du téléphone, laisse Tailscale activé et ouvre Kindred. La
   troisième vérification sur ton ordinateur, **Ton téléphone se connecte**, passe au
   vert la première fois que ton téléphone joint Kindred par Tailscale.

### À chaque fois que tu es dehors

- **Ton ordinateur** doit être allumé, pas en veille, avec Kindred ouvert et Tailscale
  activé. Kindred l'empêche de se mettre en veille tant que le compagnon est activé
  (voir plus bas).
- **Ton téléphone** a besoin de Tailscale activé. Si Kindred était ouvert avant que tu
  l'actives, ferme Kindred et rouvre-le.
- **L'application Android** essaie d'abord l'adresse de la maison, puis celle de
  Tailscale : tu n'as rien à choisir. Hors de chez toi, la connexion peut prendre
  quelques secondes.

### Si quelque chose ne marche pas

- **L'application dit ne pas trouver ton ordinateur, chez toi ou dehors.** Tu l'as sans
  doute associée avant de mettre en place Tailscale : scanne à nouveau le code (étape
  3). Vérifie ensuite que Tailscale est activé sur les deux appareils.
- **Ça marche chez toi mais pas dehors.** Ouvre l'application Tailscale sur ton
  téléphone : est-elle activée, et ton ordinateur est-il dans sa liste d'appareils ?
  S'il n'y est pas, il est connecté avec un autre compte : déconnecte l'un et
  reconnecte-le avec le compte de l'autre.
- **Ça marchait, puis plus rien.** Les téléphones coupent parfois Tailscale pour
  économiser la batterie. Réactive-le et, sous Android, mets l'utilisation de la
  batterie de Tailscale sur **Non restreinte** dans ses infos d'application. Vérifie
  aussi que ton ordinateur ne s'est pas mis en veille ou n'a pas fermé Kindred.
- **Windows :** Windows peut traiter le réseau Tailscale comme public et le bloquer. Si
  la troisième vérification affiche **!**, choisis **Autoriser dans le pare-feu
  Windows**. Kindred ajoute une seule règle qui ne laisse entrer que les appareils
  Tailscale, et seulement sur le port de Kindred, après que Windows t'a demandé de
  confirmer.
- **Linux avec ufw :** `sudo ufw allow in on tailscale0 to any port 8766 proto tcp`.
- **Chez toi, le téléphone ne joint plus ton ordinateur par le wifi une fois Tailscale
  activé.** Dans l'application Tailscale du téléphone, vérifie que **Exit node** (nœud
  de sortie) est sur aucun, ou active **Allow LAN access**. En attendant, Kindred se
  connecte toujours par Tailscale.

### Réglages facultatifs

**Sans l'avertissement dans les navigateurs :** si tu actives les certificats HTTPS dans
la [console d'administration de Tailscale](https://login.tailscale.com/admin/dns) (page
DNS), tu peux activer **Certificat de confiance pour les navigateurs** dans Kindred. Les
navigateurs ouvrent alors l'adresse `…ts.net` sans avertissement. Le revers : ces
certificats figurent dans des journaux publics de transparence des certificats, donc le
nom Tailscale de ton ordinateur (comme `mon-pc.tail1234.ts.net`) devient public. Ça ne
laisse entrer personne, puisque seuls tes propres appareils peuvent le joindre, mais
c'est désactivé tant que tu ne l'actives pas. L'application Android marche dans les deux
cas.

**Garder cet ordinateur éveillé :** un ordinateur en veille ne peut pas répondre à ton
téléphone. Tant que le compagnon est activé, Kindred empêche l'ordinateur de se mettre en
veille (l'écran peut quand même s'éteindre). Désactive-le sous **Hors de chez toi** si tu
préfères. Ça s'arrête quand tu désactives le compagnon ou fermes Kindred.

## Installer à la main

Si tu préfères le faire toi-même, sur n'importe quel système :

1. Installe [LM Studio](https://lmstudio.ai). Télécharge le modèle
   `google/gemma-4-e4b` (dans l'onglet **Discover** de LM Studio, ou avec
   `lms get google/gemma-4-e4b`). Vérifie que l'outil en ligne de commande `lms` est
   configuré ; LM Studio le fait la première fois qu'il s'ouvre.
2. Installe Python 3.11, 3.12 ou 3.13.
3. Dans le dossier de Kindred, crée un environnement et installe les paquets :

   ```
   python -m venv .venv
   .venv/bin/pip install -r requirements.txt      # Windows : .venv\Scripts\pip
   ```

4. Lance Kindred :

   ```
   .venv/bin/python server.py                     # Windows : .venv\Scripts\python server.py
   ```

   Il démarre le serveur de LM Studio, charge le modèle et ouvre l'application. Si rien
   ne s'ouvre, va sur http://127.0.0.1:8765.

Kindred est développé sous Windows. L'installateur Mac et Linux est testé
automatiquement sur des machines macOS et Ubuntu toutes neuves, sans le modèle d'IA.
Les retours depuis de vrais Mac et PC sous Linux, et les corrections, sont les
bienvenus.
