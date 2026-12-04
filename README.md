# Kindred: practise Spanish, English or French by talking to people who remember you

A hands-free, voice-first app for practising a language out loud with a local AI model.
You talk, and when you pause, your conversation partner answers out loud. Your
mistakes show up quietly in a side panel instead of interrupting the conversation.

It's made for people learning a language who want to practise speaking without
pressure. It's also for anyone who'd simply like someone to talk to.

Everything runs on your own computer. The only parts that go online are the voices
and a small library that loads in the page (see [Privacy](#privacy)).

## What it does

- **Three languages, fifteen people.** Each person has their own life, opinions,
  accent, slang and voice. They open up gradually as you get to know them.
  - **Spanish:**
    - **Elena**, 32, Mexico City
    - **Mateo**, 41, Buenos Aires
    - **Vale**, 26, Medellín
    - **Paco**, 67, Seville
    - **Cata**, 34, Valparaíso
    - **Diego**, 29, San Juan
    - **Salomé**, 45, Bogotá
  - **English:**
    - **Sam**, 36, New York
    - **Priya**, 29, London
    - **Jack**, 44, Sydney
    - **Mo**, 63, Dublin
  - **French:**
    - **Camille**, 31, Paris
    - **Karim**, 48, Marseille
    - **Gab**, 27, Montréal
    - **Françoise**, 67, Brussels
- **They remember you.** After each conversation, the model updates what that person
  knows about you, what they've told you, and what they wanted to follow up on.
- **They live in the real present.** Each person knows their local time, season,
  weather and upcoming holidays: Día de Muertos, Thanksgiving, Bonfire Night, la
  Fête de la musique, the Québec moving day and more. They also have small things
  going on in their day.
- **Feedback in your own language.** Corrections, translations and reviews come back
  in the language you choose: English, Spanish, French, German, Italian, Portuguese,
  Dutch, Polish, Russian, Ukrainian, Turkish, Arabic, Hindi, Chinese, Japanese or
  Korean. The app's buttons and menus are in English, Spanish or French. They're
  either in your own language or in the one you're practising, as you prefer.
- **Corrections panel.** Each thing you say is checked, and a corrected version is
  shown with a short explanation. Regional usage counts as correct.
- **Tap to translate.** Click any word or sentence they say to see it in your language.
- **Levels and topics.** Free conversation, your day, deeper talks, debates and
  culture, plus role-plays: a café, a restaurant, a doctor's visit, a job interview
  and more.
- **Smart waiting.** If you trail off mid-sentence ("and then…"), it waits for you to
  finish instead of jumping in.
- **Session review.** At the end, you get a summary of your mistakes, new vocabulary
  and what to work on.
- **Self-healing.** If LM Studio drops the model, the app reloads it and carries on.

## A note on honesty

The characters stay in character and talk like real people. If you sincerely ask
whether you're talking to an AI, they will tell you the truth.

This app can be good company. It isn't a substitute for people, or for professional
support. If you're going through a hard time, please reach out to someone you trust
or a local helpline.

## Install

**On Windows,** open PowerShell, paste this line and press `Enter`:

```powershell
irm https://raw.githubusercontent.com/MrSharpBones/kindred/main/install.ps1 | iex
```

Or download the ZIP from the green **Code** button, extract it, and double-click
**Install Kindred.bat**.

**On a Mac or Linux,** open Terminal, paste this line and press `Return`:

```bash
curl -fsSL https://raw.githubusercontent.com/MrSharpBones/kindred/main/install.sh | bash
```

The installer checks your computer, then sets up everything Kindred needs: Python,
[LM Studio](https://lmstudio.ai), the AI model (about 6 GB) and speech recognition. It
then adds a **Kindred** icon to your desktop. It doesn't need administrator rights, and
it's safe to run again.

**[INSTALL.md](INSTALL.md) has the full guide:** what your computer needs, each step
explained, updating, uninstalling and troubleshooting, for Windows, Mac and Linux.

**In short, you need:**

- Windows 10 or 11, macOS 11 or newer, or a 64-bit Linux; 8 GB of memory; and 10 GB
  of free space
- Ideally, a graphics card with 6 GB of video memory, or an Apple Silicon Mac. It's
  developed on an 8 GB RTX 4060 laptop GPU. Without one, it works, but replies are
  slow.
- A microphone, and preferably headphones

## Configuration

All settings are optional. To change any, copy `config.example.json` to `config.json` in
Kindred's folder and edit it. Restart Kindred for changes to take effect. You need this if
you've turned on API-key authentication in LM Studio's server settings (put the key in
`api_key`), or want a different model, port or Whisper size. The settings are:

| Setting | What it does |
| --- | --- |
| `lmstudio.url` | LM Studio's OpenAI-compatible address |
| `lmstudio.api_key` | Only needed if you've turned on authentication in LM Studio |
| `lmstudio.model` | The model to load |
| `lmstudio.context_length` | How much conversation the model can see at once. 32768 is the default |
| `lmstudio.auto_start` | Start LM Studio's server and load the model automatically |
| `whisper.model` | Speech-recognition size: `base`, `small` or `medium`. Bigger is more accurate but slower |
| `whisper.device` | `cpu`, or `cuda` if you have spare GPU memory |
| `student_gender` | `masculino` or `femenino`, for how Spanish and French speakers address you. You can also change this on the start screen |
| `port` | Where the app's local server runs |
| `app_window` | Open as its own app window instead of a browser tab |

## Adding a language or a person

Each language is one file in `langs/`: `es.py`, `en.py` and `fr.py`. Each file holds
everything for that language:

- the conversation rules, levels, topics and role-plays, written in that language
- the phrases for memory, greetings and the local date and seasons
- the voices, and the people who speak it

**To add a person:** copy one in the `CHARACTERS` list of their language and change
it. Keep the profile concrete, with names, places, opinions and a current situation.
A small model plays a person well when it has specific details to draw on. Voices
come from `edge-tts --list-voices`.

**To add a language:**
1. Copy a pack and translate it.
2. Write its people.
3. Add it to `langs/__init__.py`.
4. Add its interface strings to `static/i18n.js`. This step is optional: without it,
   the interface falls back to English.

## Your data

Your data stays in the project folder and is excluded from git:

- `memories/` holds what each person remembers about you. "Forget everything" on
  the start screen clears it.
- `sessions/` holds your conversation transcripts.
- `logs/` holds diagnostics.

## Privacy

- **The model and speech recognition run locally.** Your voice is turned into text on
  your own computer by faster-whisper.
- **The voices use Microsoft's online text-to-speech service** (via
  [edge-tts](https://github.com/rany2/edge-tts)), so what the characters say is sent
  to Microsoft to be spoken. Your own voice and words are not sent.
- **Voice detection** ([vad-web](https://github.com/ricky0123/vad)) runs in the page,
  but its code is loaded from the jsDelivr CDN.

## How it's built

| File | What's in it |
| --- | --- |
| `server.py` | The FastAPI backend: chat streaming, speech recognition, text-to-speech, corrections, reviews, memory and the LM Studio watchdog |
| `langs/` | One pack per language: prompts, local calendar and the people |
| `prompts.py` | Builds the system prompt from a pack, plus the correction, translation and review prompts |
| `characters.py` | Gathers everyone from the language packs |
| `world.py` | Local time, seasons and holidays for each person's city |
| `static/` | The front end, in plain HTML, CSS and JavaScript, with interface translations in `i18n.js` |
| `install.ps1`, `Install Kindred.bat` | The Windows installer (see [INSTALL.md](INSTALL.md)) |
| `uninstall.ps1`, `Uninstall Kindred.bat` | The Windows uninstaller |
| `Start Kindred.bat` | The Windows launcher the shortcuts point to |
| `install.sh`, `uninstall.sh`, `start-kindred.sh` | The same three for macOS and Linux |
| `.github/` | An automatic test that installs Kindred on clean Mac and Ubuntu machines |
| `old/` | The original Gradio prototype, kept for reference |

## Licence

MIT: see [LICENSE](LICENSE).
