# Installing Kindred

This guide walks you through every step. You don't need to know anything about
programming. Allow about 30 minutes, most of it waiting for downloads.

- [Before you start](#before-you-start)
- [Install: the easy way](#install-the-easy-way)
- [Install from a download](#install-from-a-download)
- [What the installer does](#what-the-installer-does)
- [Starting Kindred](#starting-kindred)
- [Updating](#updating)
- [Uninstalling](#uninstalling)
- [Troubleshooting](#troubleshooting)
- [Installing by hand (Mac, Linux, or if you prefer)](#installing-by-hand)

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

1. On the [project page](https://github.com/MrSharpBones/kindred), click the green
   **Code** button, then **Download ZIP**.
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
prompt, for example `"Install Kindred.bat" -DryRun`:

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
3. On the start screen, choose your own language and the one you want to practise.
   Then pick someone to talk to, a level and a topic, and press **Start**.
4. Allow the microphone when your browser asks.
5. Talk. When you pause, they answer.

**Tips:**

- **Use headphones** if you can. Otherwise, the microphone can hear the voice from your
  speakers.
- If they answer before you've finished, set **Pause** to a longer value.
- You can type instead of talking, at the bottom of the conversation.
- Click any word or sentence they say to see a translation.

## Updating

- **If you used the easy way:** run the same PowerShell line again. It downloads the
  latest Kindred over your old one. Your conversations, memories and settings are
  kept.
- **If you downloaded the ZIP:** download and extract the new ZIP. Copy your `memories`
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

**It doesn't hear me.**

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

## Installing by hand

On a Mac or Linux, or if you'd rather do it yourself:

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

   It starts LM Studio's server, loads the model and opens the app. On a Mac or Linux,
   it opens in your default browser. If nothing opens, go to http://127.0.0.1:8765.

Kindred is mostly tested on Windows. Reports and fixes for other systems are welcome.
