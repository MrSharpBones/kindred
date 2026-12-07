# Kindred: practise Spanish, English or French by talking to people who remember you

A hands-free, voice-first app for practising a language out loud with a local AI model.
You talk, and when you pause, your conversation partner answers out loud. Your
mistakes show up quietly in a side panel instead of interrupting the conversation.

It's made for people learning a language who want to practise speaking without
pressure. It's also for anyone who'd simply like someone to talk to.

Everything runs on your own computer. The only parts that go online are the voices
and a small library that loads in the page (see [Privacy](#privacy)).

![A conversation in Spanish with Elena. Her replies and the learner's messages are on the left; on the right, the corrections panel shows each sentence corrected, with a short explanation in English.](docs/images/conversation.png)

## Get Kindred

**You don't need a GitHub account, and you don't need to know how GitHub works.**
Skip the green **Code** button. The easiest way is the
**[download page](https://mrsharpbones.github.io/kindred/)**, which walks you through it.
Or do it from here, in two steps:

**On Windows:**

1. Open the **Start** menu, type `PowerShell` and press `Enter`.
2. Paste this line into the blue window and press `Enter`:

   ```powershell
   irm https://raw.githubusercontent.com/MrSharpBones/kindred/main/install.ps1 | iex
   ```

**On a Mac:**

1. Press `⌘ Cmd` + `Space`, type `Terminal` and press `Return`.
2. Paste this line and press `Return`:

   ```bash
   curl -fsSL https://raw.githubusercontent.com/MrSharpBones/kindred/main/install.sh | bash
   ```

**On Linux,** paste the same line into a terminal.

The installer sets up everything else for you, then puts a **Kindred** icon on your
desktop. It's a large download (about 6 GB), so it can take a while. If anything goes
wrong, see the [full install guide](INSTALL.md).

¿Hablas español? Lee la [guía de instalación en español](INSTALL.es.md). ·
Vous parlez français ? Lisez le [guide d'installation en français](INSTALL.fr.md).

[What it does](#what-it-does) · [What to expect](#what-to-expect) · [Known limitations](#known-limitations) · [Install in detail](#install) · [What's new](CHANGELOG.md)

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
  and more. Or write your own topic.
- **Shorter or longer replies.** Choose how much they say each turn, from one or two
  sentences up to six. You can change it in the middle of a conversation.
- **Smart waiting.** If you trail off mid-sentence ("and then…"), it waits for you to
  finish instead of jumping in.
- **Session review.** At the end, you get a full breakdown of the conversation: a
  summary, what you did well, your mistakes grouped into patterns with fixes and tips,
  new vocabulary and what to work on next time. Every review is saved in your history.
- **Self-healing.** If LM Studio closes, drops the model or the model stops responding,
  the app reloads it and carries on with what you last said. If speech recognition
  fails (say, the graphics driver resets), it reloads that too, and a dropped
  connection to the voice service is retried.
- **Phone companion (optional).** Scan a QR code and talk from your phone, Android or
  iPhone, anywhere at home. Your computer still does the work. See
  [Using Kindred on your phone](INSTALL.md#using-kindred-on-your-phone).
- **More than one learner (optional).** Someone else in your home can practise from
  their own phone, with their own conversations and memories, kept apart from yours.
- **Away from home (optional).** With the free Tailscale app on your computer and phone,
  the companion works anywhere, with no server in between. Kindred guides each step.
  See [Using Kindred away from home](INSTALL.md#using-kindred-away-from-home).

## What to expect

The pictures below are from a test conversation, with a made-up learner called Alex.

**1. Choose who to talk to.** Tell Kindred your name and your own language, then test
your microphone: it tells you in plain words if it can't hear you, and why. Then pick
the language you want to practise, a person, your level and a topic.

![The start screen: name and language at the top, a microphone test saying "I can hear you clearly", then the seven Spanish-speaking people to choose from, with a Start button.](docs/images/start-screen.png)

**2. Just talk.** Press **Start** and say hello. When you pause, they answer out loud,
in their own accent. You don't need to press anything while you talk. Each thing you
say gets a small mark: **✓** correct, **~** could sound more natural, **!** a mistake.
The corrections panel on the right shows the fix and explains it in your language,
like in the picture at the top. You can also type instead of talking.

**3. Tap any word you don't know.** Click a word or a sentence they said to see what it
means. Each reply also has buttons to hear it again, more slowly, or translated.

![Clicking the slang word "chido" in Elena's reply shows a small box: "cool, neat, or awesome".](docs/images/tap-to-translate.png)

**4. Finish and review.** When you're done, press **Finish & review**. Kindred reads
back through the whole conversation and gives you a full breakdown, in your own
language:

- **Summary:** how it went and what you talked about.
- **What you did well:** the things to keep doing.
- **Frequent mistakes:** grouped into patterns, each with what you said, the fix and a
  short tip. Press 🔊 to hear the fix.
- **Vocabulary:** useful words from the conversation with their meaning. Press 🔊 to
  hear each one.
- **Next time:** what to work on in your next conversation.

![The top of a session review: a summary of the conversation, three things the learner did well, and their frequent mistakes, each with the wrong phrase crossed out, the fix in green and a short tip.](docs/images/session-review.png)

![The rest of the review: four mistake patterns with fixes, five vocabulary cards such as "tacos de canasta: steamed 'basket' tacos", three suggestions for next time, and a link to see the whole conversation.](docs/images/session-review-2.png)

Every review is saved. Open **History** to read past reviews, with the whole
conversation under each one, or to make a review of an earlier conversation.

**5. Next time, they remember you.** After each conversation, the person updates what
they know about you, what they've told you and what to ask you about next time. Their
notes are written in the language you're practising. You can read them from the start
screen, and **Forget everything** at the bottom of that window clears them.

![What Elena remembers about Alex: the name Alex, that Alex is from Toronto, likes mangoes and is travelling to Mexico in December, what Elena has shared, and a summary of their talk.](docs/images/memory.png)

## A note on honesty

The characters stay in character and talk like real people. If you sincerely ask
whether you're talking to an AI, they will tell you the truth.

This app can be good company. It isn't a substitute for people, or for professional
support. If you're going through a hard time, please reach out to someone you trust
or a local helpline.

## Known limitations

Kindred runs a small AI model on your own computer. That keeps your conversations
private, but it has limits worth knowing about:

- **It's a practice partner, not a teacher.** Corrections and explanations are usually
  right, but not always. Sometimes an explanation names the wrong grammar term, flags
  something that was fine, or misses a mistake. If something looks off, check it in a
  dictionary or grammar guide.
- **The people can slip.** In long conversations they sometimes repeat themselves,
  contradict an earlier detail, or forget something they knew.
- **Speech recognition can mishear you,** especially with background noise, a quiet
  microphone or a strong accent. What it heard appears as your message, so you can see
  when it got it wrong.
- **It's slow without a graphics card.** With a graphics card with 6 GB of video memory,
  or an Apple Silicon Mac, replies start in a second or two. On the processor alone,
  each reply can take 10 to 30 seconds.
- **It needs the internet for the voices** (Microsoft's online voices) and to load voice
  detection in the page. The model and speech recognition work offline.
- **Three languages to practise:** Spanish, English and French. Feedback comes in 16
  languages.
- **The phone companion is new.** It hasn't had much use on real phones yet,
  especially iPhones. Phones show a security warning the first time, because the
  connection's certificate comes from your own computer.
- **It's mostly tested on Windows.** The Mac and Linux installer is tested automatically
  on clean machines, but has had less real use.

## Install

**On Windows,** open PowerShell, paste this line and press `Enter`:

```powershell
irm https://raw.githubusercontent.com/MrSharpBones/kindred/main/install.ps1 | iex
```

Or download [kindred.zip](https://github.com/MrSharpBones/kindred/releases/latest/download/kindred.zip) from the [latest release](https://github.com/MrSharpBones/kindred/releases/latest), extract it, and
double-click **Install Kindred.bat**.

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
It's also available [en español](INSTALL.es.md) and [en français](INSTALL.fr.md).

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
| `lmstudio.first_words_seconds` | How long a reply may take to start before the model counts as stuck and is reloaded. 120 is the default; raise it on a slow computer |
| `lmstudio.next_words_seconds` | How long a reply may pause partway before the model counts as stuck. 45 is the default |
| `whisper.model` | Speech-recognition size: `base`, `small` or `medium`. Bigger is more accurate but slower |
| `whisper.device` | `cpu`, or `cuda` if you have spare GPU memory |
| `student_gender` | `masculino` or `femenino`, for how Spanish and French speakers address you. You can also change this on the start screen |
| `port` | Where the app's local server runs |
| `phone_port` | Where the phone companion listens on your home network, when it's turned on. 8766 is the default |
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
- `logs/` holds diagnostics: `server.log` records when the model and speech
  recognition start, fail and recover (never what anyone said), and `client.log`
  records microphone problems.

## Privacy

- **The model and speech recognition run locally.** Your voice is turned into text on
  your own computer by faster-whisper.
- **The voices use Microsoft's online text-to-speech service** (via
  [edge-tts](https://github.com/rany2/edge-tts)), so what the characters say is sent
  to Microsoft to be spoken. Your own voice and words are not sent.
- **Voice detection** ([vad-web](https://github.com/ricky0123/vad)) runs in the page,
  but its code is loaded from the jsDelivr CDN.
- **The phone companion is off unless you turn it on.** When it's on, Kindred also
  listens on your home network, over an encrypted connection, and only phones that
  scanned its QR code can use it. Nothing goes through the internet on the way.
- **Away from home, through Tailscale (optional).** Traffic between your phone and
  your computer is encrypted end to end between your own devices. Tailscale's servers
  only coordinate (they help the devices find each other) and can't read it. Kindred
  has no server of its own. If you turn on the trusted certificate for browsers, your
  computer's `ts.net` name appears in public certificate logs.
- **Keeping the computer awake.** While the phone companion is on, Kindred asks the
  system not to sleep (unless you turn that off). Nothing else changes.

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
