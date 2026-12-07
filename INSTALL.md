# Installing Kindred

**English** · [Español](INSTALL.es.md) · [Français](INSTALL.fr.md)

This guide walks you through every step. You don't need to know anything about
programming. Allow about 30 minutes, most of it waiting for downloads.

**Windows:**

- [Before you start](#before-you-start)
- [Install: the easy way](#install-the-easy-way)
- [Install from a download](#install-from-a-download)
- [What the installer does](#what-the-installer-does)
- [Starting Kindred](#starting-kindred)
- [Updating](#updating)
- [Uninstalling](#uninstalling)
- [Troubleshooting](#troubleshooting)

**Mac and Linux:** [all in one section](#mac-and-linux)

**Any system:** [using Kindred on your phone](#using-kindred-on-your-phone) · [installing by hand](#installing-by-hand)

## Before you start

**Your computer needs:**

| | Minimum | Recommended |
| --- | --- | --- |
| System | Windows 10 or 11, 64-bit | Windows 11 |
| Memory (RAM) | 8 GB | 16 GB |
| Graphics card | none: it runs on the processor, but slowly | NVIDIA, AMD or Intel with 6 GB of video memory or more |
| Free disk space | 10 GB | 15 GB |
| Other | a microphone, an internet connection for the install | headphones |

**Not sure what your computer has?** Press `Ctrl` + `Shift` + `Esc` to open Task
Manager, then click **Performance**. **Memory** shows your RAM. **GPU** shows your
graphics card; its "Dedicated GPU memory" is the video memory. The installer also
checks all of this for you and tells you if anything is short.

**About the graphics card.** Kindred's AI model runs on your own computer. With a
graphics card that has 6 GB of video memory or more, replies start in a second or
two. Without one, it still works, but each reply can take 10 to 30 seconds.

**You don't need administrator rights.** Everything is installed for your Windows user
only.

## Install: the easy way

1. Open the **Start** menu, type `PowerShell`, and open **Windows PowerShell**. A
   window with a blue or black background opens.
2. Copy this line, paste it into that window (right-click pastes), and press `Enter`:

   ```powershell
   irm https://raw.githubusercontent.com/MrSharpBones/kindred/main/install.ps1 | iex
   ```

3. The installer checks your computer and shows you its plan. Press `Enter` to go
   ahead.
4. Wait. The AI model is about 6 GB, so this part can take a while on a slow
   connection. If LM Studio opens a window during the install, you can skip its
   welcome screens and leave it open.
5. When it says **Kindred is installed**, press `Enter` to start it.

Kindred is installed in `%LOCALAPPDATA%\Kindred` (for example,
`C:\Users\you\AppData\Local\Kindred`). A **Kindred** icon is added to your desktop and
Start menu.

> **Is it safe to paste a command like that?** It's a good question to ask. That line
> downloads [install.ps1](install.ps1) from this project and runs it. You can read the
> script first: it's plain text with comments. If you'd rather not run it straight
> from the internet, use the next method instead.

## Install from a download

1. Download [kindred.zip](https://github.com/MrSharpBones/kindred/releases/latest/download/kindred.zip). It's the latest release; the
   [Releases page](https://github.com/MrSharpBones/kindred/releases/latest) lists what's new in it.
2. Find the ZIP in your Downloads folder. Right-click it and choose **Extract All…**.
   Pick a place you'll keep it, for example your Documents folder.
3. Open the extracted folder and double-click **Install Kindred.bat**.
4. If Windows shows **"Windows protected your PC"**, click **More info**, then
   **Run anyway**. Windows shows this for any script downloaded from the internet that
   isn't from a big publisher.
5. Follow steps 3 to 5 of [the easy way](#install-the-easy-way).

If you use git, `git clone https://github.com/MrSharpBones/kindred.git` and running
**Install Kindred.bat** in the clone works too.

Don't move the folder after installing. If you do, run **Install Kindred.bat** again
so the shortcuts point to the new place.

## What the installer does

The installer explains its plan and asks once before changing anything. Each step is
skipped if it's already done, so you can run it again at any time to repair an install.

1. **Checks your computer:** Windows version, memory, graphics card and disk space.
2. **Python 3.12**, which Kindred is written in. If you don't have Python 3.11, 3.12
   or 3.13, the installer installs 3.12 with
   [winget](https://learn.microsoft.com/windows/package-manager/winget/), Windows' own
   app installer.
3. **A private Python environment.** Kindred's packages go in a `.venv` folder inside
   Kindred's folder, so they don't affect anything else on your computer.
4. **[LM Studio](https://lmstudio.ai)**, the free app that runs the AI model. It's
   installed with winget if you don't have it.
5. **The AI model**, [Gemma 4 E4B](https://huggingface.co/google/gemma-4-e4b), about
   6 GB, downloaded through LM Studio.
6. **The speech-recognition model**, Whisper "small", about 0.5 GB. It turns your
   voice into text on your computer.
7. **Shortcuts** on your desktop and in the Start menu.

Installing Python and LM Studio with winget means accepting their licence terms, which
the installer tells you before you go ahead.

**Options for Install Kindred.bat.** You can add these when running it from a command
prompt, for example `"Install Kindred.bat" -DryRun`. With the PowerShell line, use this
form instead:

```powershell
& ([scriptblock]::Create((irm https://raw.githubusercontent.com/MrSharpBones/kindred/main/install.ps1))) -DryRun
```

The options are:

| Option | What it does |
| --- | --- |
| `-DryRun` | Checks your computer and shows the plan, without changing anything |
| `-Yes` | Doesn't ask before going ahead |
| `-SkipModels` | Doesn't download the AI and speech models now |
| `-NoShortcuts` | Doesn't create shortcuts |
| `-Headless` | Installs LM Studio's background service (llmster) instead of the LM Studio app. Use this if you never want to see LM Studio's window. |
| `-NoLaunch` | Doesn't offer to start Kindred at the end |

## Starting Kindred

Double-click the **Kindred** icon on your desktop, or find Kindred in the Start menu.

1. A black window opens. That's Kindred's engine. **Leave it open while you talk;
   closing it closes Kindred.** You can minimise it.
2. The app opens in its own window. The first time, it takes about a minute to load the
   model.
3. On the start screen, check **Your language**: Kindred fills it in from your
   computer's language, and explains your mistakes in it. Choose the language you want
   to practise, someone to talk to, a level and a topic, and press **Start**.
4. Allow the microphone when your browser asks.
5. Talk. When you pause, they answer.

**Tips:**

- **Use headphones** if you can. Otherwise, the microphone can hear the voice from your
  speakers.
- If they answer before you've finished, set **Pause** to a longer value.
- You can type instead of talking, at the bottom of the conversation.
- Click any word or sentence they say to see a translation.
- You can also talk from your phone: see [Using Kindred on your phone](#using-kindred-on-your-phone).

## Updating

- **If you used the easy way:** run the same PowerShell line again. It downloads the
  latest Kindred over your old one. Your conversations, memories and settings are
  kept.
- **If you downloaded the ZIP:** download and extract the new
  [kindred.zip](https://github.com/MrSharpBones/kindred/releases/latest/download/kindred.zip). Copy your `memories`
  and `sessions` folders (and `config.json`, if you made one) from the old folder into
  the new one. Then run **Install Kindred.bat** in the new folder.
- **If you used git:** run `git pull`, then **Install Kindred.bat**.

## Uninstalling

Double-click **Uninstall Kindred.bat** in Kindred's folder, or choose **Uninstall
Kindred** in the Start menu's Kindred folder.

1. It removes the shortcuts and Kindred's Python environment.
2. It asks before deleting your conversations, memories and settings.
3. It asks before deleting the speech-recognition model.

It leaves Python, LM Studio and the AI model in place, because other programs may use
them. To remove those:

- **The AI model:** in LM Studio, open **My Models** and delete `google/gemma-4-e4b`.
- **LM Studio and Python:** open **Settings > Apps > Installed apps** in Windows and
  uninstall them.

## Troubleshooting

**"winget isn't available."** winget comes with Windows 10 (recent versions) and 11
as **App Installer**. Install or update
[App Installer from the Microsoft Store](https://apps.microsoft.com/detail/9nblggh4nns1),
then run the installer again. Or install
[Python 3.12](https://www.python.org/downloads/) and [LM Studio](https://lmstudio.ai)
yourself; the installer then uses those.

**"Python was installed but can't be found yet."** Close the PowerShell window, open a
new one, and run the installer again.

**"LM Studio's 'lms' tool isn't set up yet."** Open LM Studio. If it asks, finish its
welcome screens. Then run the installer again. If it still says this, in LM Studio
open **Settings > Developer** and choose to install the **lms** command-line tool.

**The model download stopped.** Run the installer again; it carries on. You can also
download it yourself in LM Studio: open **Discover**, search for `gemma-4-e4b`, and
download **google/gemma-4-e4b**.

**Kindred's window says the model isn't ready, or replies are very slow.**

- Make sure nothing else is using your graphics card heavily, such as a game.
- In LM Studio, check that **google/gemma-4-e4b** is downloaded.
- On a computer without a suitable graphics card, slow replies are expected.
- On a graphics card with less than 6 GB, try a smaller context: create `config.json`
  (see [Configuration](README.md#configuration)) and set `context_length` to `8192`.

**It doesn't hear me.** Press **Test my microphone** on the start screen: it tells you
what's wrong in plain words. If that doesn't solve it:

- Check that your browser has microphone permission: click the icon to the left of
  the address bar.
- Choose the right microphone under **Mic** at the bottom of the app.
- In Windows, open **Settings > Privacy & security > Microphone** and make sure apps
  can use it.

**There's no voice.** The voices come from Microsoft's online text-to-speech service,
so they need an internet connection. Check that you're online.

**"Windows protected your PC."** Click **More info**, then **Run anyway**. See
[Install from a download](#install-from-a-download).

**PowerShell says running scripts is disabled.** Use **Install Kindred.bat** instead;
it allows the installer to run without changing your system's settings.

**Something else.** Run the installer again with `-DryRun` and look at what it reports.
Kindred also writes diagnostics to the `logs` folder. If you're stuck,
[open an issue](https://github.com/MrSharpBones/kindred/issues) and say what you see.
Leave out anything personal from your conversations.

## Mac and Linux

### What you need

| | Minimum | Recommended |
| --- | --- | --- |
| Mac | any Mac with macOS 11 or newer | an Apple Silicon Mac (M1 or newer) with 16 GB of memory |
| Linux | 64-bit Intel/AMD or ARM; Ubuntu, Debian, Fedora, Arch and similar | an NVIDIA or AMD graphics card with 6 GB of video memory or more |
| Memory (RAM) | 8 GB | 16 GB |
| Free disk space | 10 GB | 15 GB |
| Other | a microphone, an internet connection for the install, and Chrome, Edge, Chromium or Brave | headphones |

**On a Mac,** Apple Silicon (M1, M2, M3 or newer) runs the model well, because the
processor and graphics share the computer's memory. To check which you have, open the
Apple menu and choose **About This Mac**: it says **Chip: Apple M…** or **Processor:
Intel…**. Intel Macs work, but each reply can take 10 to 30 seconds.

**On Linux,** an NVIDIA graphics card works best. Make sure its driver is installed
(`nvidia-smi` should show your card). AMD cards work through Vulkan. Without a
graphics card, it runs on the processor, slowly.

**You don't need an administrator password,** with one exception: on Linux, LM Studio
needs a system library called libatomic. Most systems have it already. If yours
doesn't, the installer tells you and asks before installing it, which needs your
password.

### Install

1. Open **Terminal**. On a Mac, press `Cmd` + `Space`, type `Terminal` and press
   `Return`. On Linux, it's in your apps menu, or press `Ctrl` + `Alt` + `T` on most
   systems.
2. Copy this line, paste it into Terminal, and press `Return`:

   ```bash
   curl -fsSL https://raw.githubusercontent.com/MrSharpBones/kindred/main/install.sh | bash
   ```

3. The installer checks your computer and shows you its plan. Press `Return` to go
   ahead.
4. Wait while it downloads everything; the AI model is about 6 GB.
5. When it says **Kindred is installed**, press `Return` to start it.

Kindred is installed in `~/Library/Application Support/Kindred` on a Mac, or
`~/.local/share/kindred` on Linux.

To see the plan without changing anything, add `-s -- --dry-run` after `bash`:

```bash
curl -fsSL https://raw.githubusercontent.com/MrSharpBones/kindred/main/install.sh | bash -s -- --dry-run
```

> As on Windows, you can [read install.sh](install.sh) before running it. To avoid
> running it straight from the internet, download [kindred.tar.gz](https://github.com/MrSharpBones/kindred/releases/latest/download/kindred.tar.gz) from the
> latest release, open it to extract it, and in Terminal run `bash install.sh` inside the
> extracted folder. On a Mac, use Terminal for this
> rather than double-clicking: macOS blocks scripts downloaded in a ZIP from opening
> by double-click.

**Options**, added after `bash -s --` (one-liner) or `bash install.sh` (download):

| Option | What it does |
| --- | --- |
| `--dry-run` | Checks your computer and shows the plan, without changing anything |
| `--yes` | Doesn't ask before going ahead |
| `--skip-models` | Doesn't download the AI and speech models now |
| `--skip-lmstudio` | Doesn't install or set up LM Studio, for example if you run it on another computer |
| `--no-shortcuts` | Doesn't add Kindred to Applications or the apps menu |
| `--no-launch` | Doesn't offer to start Kindred at the end |

### What the installer does

1. **Checks your computer:** system, memory, graphics and disk space.
2. **[uv](https://docs.astral.sh/uv/)**, a small, free tool that downloads a private
   copy of Python 3.12 for Kindred. It doesn't change the Python your system uses, or
   your shell settings. It goes in `~/.local/bin`.
3. **A private Python environment** in Kindred's `.venv` folder, with Kindred's
   packages.
4. **LM Studio.** If you already have the LM Studio app, Kindred uses it. Otherwise,
   the installer installs **llmster**, LM Studio's official background service: the
   same engine, without the window. It goes in `~/.lmstudio`.
5. **The AI model,** Gemma 4 E4B, about 6 GB. On an Apple Silicon Mac, LM Studio picks
   the version built for Macs.
6. **The speech-recognition model,** Whisper "small", about 0.5 GB.
7. **A shortcut.** On a Mac, a **Kindred** app in the Applications folder in your home
   folder, which also shows in Launchpad and Spotlight. On Linux, an entry in your apps
   menu.

### Starting Kindred

Open **Kindred** from Applications, Launchpad or Spotlight (Mac) or your apps menu
(Linux). Or, in Terminal, run `start-kindred.sh` in Kindred's folder.

A Terminal window opens. That's Kindred's engine: **leave it open while you talk;
closing it closes Kindred.** The app opens in its own Chrome, Edge, Chromium or Brave
window. Without one of those, it opens in your usual browser; Kindred is tested in
Chrome and Edge. The rest is the same as on
Windows: see [Starting Kindred](#starting-kindred).

### Updating

Run the install line again. It downloads the latest Kindred over your old one, and
keeps your conversations, memories and settings. If you installed from a ZIP or with
git, update the folder (copy your `memories` and `sessions` across, or `git pull`) and
run `bash install.sh` in it.

### Uninstalling

In Terminal, run Kindred's uninstaller:

```bash
bash ~/Library/Application\ Support/Kindred/uninstall.sh     # Mac
bash ~/.local/share/kindred/uninstall.sh                     # Linux
```

It removes Kindred's shortcut and Python environment. It asks before deleting your
conversations and memories, the speech model and Kindred's folder. It leaves LM
Studio, the AI model and uv alone, and at the end it explains how to remove those.

### Troubleshooting

**"LM Studio needs the system library libatomic."** Let the installer install it, or
run the command it shows you, then run the installer again.

**"LM Studio's 'lms' tool isn't set up yet."** If you have the LM Studio app, open it
once and finish its welcome screens, then run the installer again.

**Replies are very slow.** On Linux, check that your graphics driver works
(`nvidia-smi` for NVIDIA). On an Intel Mac or without a graphics card, slow replies
are expected. You can also try a smaller context: set `context_length` to `8192` in
`config.json` (see [Configuration](README.md#configuration)).

**It doesn't hear me.** Press **Test my microphone** on the start screen first. On a Mac, open **System Settings > Privacy & Security >
Microphone** and make sure your browser is allowed. Then check the browser's own
microphone permission for the page.

**Something else.** Run the installer with `--dry-run` and look at what it reports.
Kindred's diagnostics are in its `logs` folder. If you're stuck,
[open an issue](https://github.com/MrSharpBones/kindred/issues).

## Using Kindred on your phone

Kindred has an optional companion app: talk from your phone anywhere at home while
your computer does the work, so the phone's battery barely notices. It works on
Android phones and iPhones, in the phone's browser, with nothing to install on the
phone.

1. Start Kindred on your computer as usual.
2. At the bottom of the start screen, choose **📱 Use on your phone**, and turn on
   **Phone companion**.
3. If Windows asks whether to let Python use your networks, choose **Allow**.
4. Scan the QR code with your phone's camera and open the link. Your phone and your
   computer need to be on the same Wi-Fi.
5. Your phone warns that the connection isn't private. That's expected: the page comes
   from your own computer, not the internet, and no public authority vouches for a
   computer at home. Tap **Advanced**, then **Proceed** (Android) or **Show Details**,
   then **visit this website** (iPhone).
6. Allow the microphone, fill in your name and language, and start talking.

To get a Kindred icon on your phone, choose **Add to Home Screen** in the browser's
menu. Keep Kindred open on your computer while you use your phone. The companion stays
on, even after a restart, until you turn it off in the same place.

**On an iPhone:**

- Open the code's link in **Safari**. To add the icon, tap the **Share** button, then
  **Add to Home Screen**, and keep **Open as Web App** on if it's offered. The icon then
  opens Kindred full-screen, like an app, and stays paired.
- Allow the microphone when asked. Kindred plays the voice from the loudspeaker: while
  they talk, it rests the microphone, because an iPhone plays a page's sound through the
  quiet earpiece while the microphone is open. With **Interrupt by talking** on, the
  microphone stays open, so use headphones.
- An iPhone stops a web page from listening when the screen locks or you switch to
  another app. Keep Kindred in front while you talk.
- If the home-screen icon only shows an error about the connection, use the trusted
  certificate under **Away from home** (see
  [Using Kindred away from home](#using-kindred-away-from-home)), with Tailscale on the
  iPhone: the page then opens with no warning at all, at home too.

**Who can use it:** only phones that scanned the code. Anyone else on your Wi-Fi gets a
page asking them to scan it. To lock out every phone, choose **Disconnect all phones**,
then scan the new code to pair yours again. While the companion is off, Kindred can only
be used on your computer.

**If your phone can't open the page:**

- Check that both are on the same Wi-Fi: not a guest network, and not mobile data.
- **Windows:** your Wi-Fi may be set as a public network, or Python was blocked. In
  **Settings > Network & internet > Wi-Fi**, open your network and choose **Private
  network**. Then in **Windows Security > Firewall & network protection > Allow an app
  through firewall**, tick **Private** for Python.
- **Mac:** if the firewall is on (**System Settings > Network > Firewall**), allow
  incoming connections for Python.
- **Linux:** if you use a firewall such as ufw, allow the port:
  `sudo ufw allow 8766/tcp`. For the Android app to find the computer by itself, also
  allow `sudo ufw allow 5353/udp`.
- If the panel says the companion needs a newer setup, run the installer again (see
  [Updating](#updating)).
- If your router gives your computer a new address, the old link stops working: scan the
  code again.

## Using Kindred away from home

The phone companion can also work away from home: on mobile data, at work, at a
friend's. It uses [Tailscale](https://tailscale.com), a free app (for personal use).

**Why Tailscale goes on both devices.** At home, your phone reaches your computer
over your Wi-Fi. Away from home, it can't: your router doesn't let the internet in,
and that's what keeps your computer safe. Tailscale links your own devices into a
small private network of their own, and **each device has to be in it**: your
computer, so it can be reached, and your phone, so it can reach it. Signing in to both
with the same account is what puts them in the same network. Your conversations go
directly between them, encrypted end to end. Tailscale's servers only help the two
find each other, and Kindred has no server of its own in between. Nothing on your
router needs changing.

### Setting it up (about 10 minutes, once)

Do it at home, with your phone on your Wi-Fi, and in this order:

1. **On your computer, in Kindred:** open **📱 Use on your phone**, turn on **Phone
   companion**, and look under **Away from home**. Each step there gets a check mark
   once it works.
   - **Install Tailscale.** On Windows, Kindred installs it with winget in a window you
     can follow; Windows asks you to confirm. Otherwise it opens the download page (Mac)
     or shows one line to run in a terminal (Linux).
   - **Sign in.** Choose **Sign in** and sign in with Google, Microsoft, Apple or
     GitHub. (On Linux, run `sudo tailscale up` and open the link it shows.) Remember
     which account you used: the phone needs the same one.
2. **On your phone:** install **Tailscale** from the Play Store or the App Store, open
   it, sign in with **the same account**, and turn it on. Android asks whether to allow
   a VPN connection, and iPhone asks to add a VPN configuration: allow it. That's
   Tailscale's private network, not a service that sees your browsing. When it's on,
   your computer appears in the Tailscale app's list of devices.
3. **Pair, or pair again:** once both are signed in, the QR code in **📱 Use on your
   phone** also holds your computer's Tailscale address. Scan it **now**, even if you
   paired before: a code scanned before Tailscale was set up doesn't have that address.
   - **The Kindred app for Android:** scan the code from the app. If the app is already
     paired and says it can't find your computer, choose **Scan the code again** there.
     **Enter the address** works too: type the Tailscale address shown under the code.
   - **A phone's browser (iPhone too):** scan the second code under **Away from home**,
     then bookmark the page or add it to your home screen. The browser shows the same
     one-time warning as at home.
4. **Try it:** turn off Wi-Fi on your phone, keep Tailscale on, and open Kindred. The
   third check on your computer, **Your phone connects**, turns green the first time
   your phone reaches Kindred through Tailscale.

### Each time you're away

- **Your computer** must be on, awake, with Kindred open and Tailscale on. Kindred
  keeps the computer awake while the companion is on (see below).
- **Your phone** needs Tailscale turned on. If Kindred was open before you turned it
  on, close Kindred and open it again.
- **The Android app** tries your home address first, then the Tailscale address, so you
  don't have to choose. Away from home it can take a few seconds to connect.

### If something doesn't work

- **The app says it can't find your computer, at home or away.** You probably paired
  before setting up Tailscale: scan the code again (step 3). Then check that Tailscale
  is on, on both devices.
- **It works at home but not away.** Open the Tailscale app on your phone: is it on,
  and is your computer in its list of devices? If your computer isn't there, it's
  signed in to a different account: sign out of one and in with the other's account.
- **It worked, then stopped.** Phones sometimes turn Tailscale off to save battery. Turn
  it back on, and on Android, set Tailscale's battery use to **Unrestricted** in its
  app info. Also check that your computer didn't go to sleep or close Kindred.
- **Windows:** Windows may treat the Tailscale network as public and block it. If the
  third check shows **!**, choose **Allow through Windows Firewall**. Kindred adds one
  rule that lets in only Tailscale devices, and only to Kindred's port, after Windows
  asks you to confirm.
- **Linux with ufw:** `sudo ufw allow in on tailscale0 to any port 8766 proto tcp`.
- **At home, the phone stops reaching your computer over Wi-Fi once Tailscale is on.**
  In the Tailscale app on your phone, check that **Exit node** is set to none, or turn
  on **Allow LAN access**. Kindred still connects through Tailscale meanwhile.

### Optional settings

**Without the warning in browsers:** if you turn on HTTPS certificates in
[Tailscale's admin console](https://login.tailscale.com/admin/dns) (DNS page), you can
turn on **Trusted certificate for browsers** in Kindred. Browsers then open the
`…ts.net` address without a warning. The catch: such certificates are listed in public
certificate transparency logs, so your computer's Tailscale name (like
`my-pc.tail1234.ts.net`) becomes public. That doesn't let anyone in, because only your
own devices can reach it, but it's off unless you turn it on. The Android app works
either way.

**Keep this computer awake:** a sleeping computer can't answer your phone. While the
phone companion is on, Kindred stops the computer going to sleep (the screen can still
turn off). Turn it off under **Away from home** if you prefer. It ends when you turn the
companion off or close Kindred.

## Installing by hand

If you'd rather do it yourself, on any system:

1. Install [LM Studio](https://lmstudio.ai). Download the model `google/gemma-4-e4b`
   (in LM Studio's **Discover** tab, or `lms get google/gemma-4-e4b`). Make sure the
   `lms` command-line tool is set up; LM Studio does this the first time it opens.
2. Install Python 3.11, 3.12 or 3.13.
3. In Kindred's folder, create an environment and install the packages:

   ```
   python -m venv .venv
   .venv/bin/pip install -r requirements.txt      # Windows: .venv\Scripts\pip
   ```

4. Start Kindred:

   ```
   .venv/bin/python server.py                     # Windows: .venv\Scripts\python server.py
   ```

   It starts LM Studio's server, loads the model and opens the app. If nothing opens,
   go to http://127.0.0.1:8765.

Kindred is developed on Windows. The Mac and Linux installer is tested automatically
on clean macOS and Ubuntu machines, without the AI model. Reports from real Macs and
Linux PCs, and fixes, are welcome.
