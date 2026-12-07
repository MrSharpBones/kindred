# What's new in Kindred

Each version of Kindred is listed here, newest first. To update, run the install line
again: see [Updating](INSTALL.md#updating). Your conversations, memories and settings
are kept.

## Unreleased

- **Your own topic.** Under "What shall we talk about?", choose **Your own topic** and
  write anything: "my trip to Japan", "ordering at a bakery", "my new job". It can be
  a situation to act out, too. Your topic shows in the header and in your history.
- **Shorter replies.** A new **Replies** setting, next to the speed, sets how much they
  say each turn: short (one or two sentences), normal (up to four, as before) or
  longer (up to six). It takes effect from the next reply.

## 1.1.2 (2026-12-05)

Fixes for using Kindred on a phone.

- **No more false "no sound" warning on phones.** Phones make a quiet room almost
  silent, which Kindred took for a muted microphone as soon as a conversation started.
  It now waits until you've had a chance to speak, and on a phone it points to the
  browser's microphone permission instead of Windows settings.
- **Messages are easier to read.** They no longer squeeze into a narrow bubble on top
  of the microphone button: on phones they show under the tabs.

## 1.1.1 (2026-12-05)

Small fixes after 1.1.0.

- **No more mixed-up pages after an update.** Browsers could keep parts of the old
  version and mix them with the new one, so some buttons looked wrong or were empty
  until a forced refresh. Kindred now makes sure the browser loads the new files.
- **An easier-to-find phone button.** **📱 Use on your phone** is now a clear button
  just above **Start**.
- **A sturdier uninstaller on Windows.** If Windows briefly holds a shortcut open, the
  uninstaller now waits and carries on, instead of stopping halfway. It also offers to
  delete the phone companion's pairing details with your other data.

## 1.1.0 (2026-12-05)

Kindred on your phone.

- **Phone companion.** Talk to Kindred from your phone, Android or iPhone, anywhere at
  home, while your computer does the work. Turn it on with **Use on your phone** on the
  start screen and scan the QR code with your phone's camera. Only phones that scanned
  it can connect, and it's off until you turn it on. See
  [Using Kindred on your phone](https://github.com/MrSharpBones/kindred/blob/main/INSTALL.md#using-kindred-on-your-phone).
- **Fits on a phone screen.** On phones, the conversation and the corrections are two
  tabs, and the Corrections tab counts new mistakes you haven't looked at yet. Tap one
  of your messages to see its correction.
- **Updating** installs two small new packages that the phone companion needs. Run the
  install line again as usual.

## 1.0.0 (2026-12-04)

The first numbered release.

- **Fifteen people to talk to** in Spanish, English and French, each with their own
  life, accent, slang and voice. They remember you between conversations, and they live
  in the real present: their local time, weather, season and holidays.
- **Corrections and translations in your own language,** in any of sixteen languages.
  The app itself is in English, Spanish or French.
- **Corrections panel, tap to translate, and a review** at the end of each conversation.
- **Opens in your language.** The first time, Kindred takes your language from your
  computer's settings, and starts you with someone who speaks a different language.
- **Test my microphone** on the start screen, which explains in plain words what's
  wrong if Kindred can't hear you.
- **Installers for Windows, Mac and Linux** that check your computer, explain their
  plan, and install everything Kindred needs, including LM Studio and the AI model.
  They're tested automatically on clean Windows, macOS and Ubuntu machines.
- **Install guides in English, Spanish and French,** and a
  [download page](https://mrsharpbones.github.io/kindred/).
- **The version number** is shown on the start screen. Please include it when you
  [report a problem](https://github.com/MrSharpBones/kindred/issues/new/choose).
