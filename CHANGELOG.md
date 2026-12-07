# What's new in Kindred

Each version of Kindred is listed here, newest first. To update, run the install line
again: see [Updating](INSTALL.md#updating). Your conversations, memories and settings
are kept.

## Not released yet

- **More than one learner.** Someone else can practise with your Kindred from their own
  phone: under **Other learners** in **📱 Use on your phone**, add their name and they
  scan their own code. Their conversations, reviews and memories are kept apart from
  yours, and neither of you can see the other's. Removing them disconnects their phone
  and keeps their data aside as a backup. **Disconnect all phones** now disconnects
  theirs too.

## 1.2.0 (2026-12-07)

Kindred away from home, a model that recovers by itself, your own topics and shorter replies.

- **Kindred away from home.** With Tailscale, a free app that privately links your own
  devices, the phone companion works anywhere: on mobile data, at work, at a friend's.
  **Use on your phone** has a new **Away from home** part that installs Tailscale, signs
  you in and checks each step with a ✓, including that your phone got through. Your
  conversations go straight between your devices, encrypted; there's no server in
  between. The Android app tries your computer's Tailscale address when the home one
  doesn't answer, and phone browsers (iPhone too) get their own code. See
  [Using Kindred away from home](INSTALL.md#using-kindred-away-from-home).
- **No browser warning on the Tailscale address (optional).** If HTTPS certificates are
  on for your tailnet, Kindred can use a trusted certificate for your computer's
  `ts.net` name.
- **Keeps the computer awake** while the phone companion is on, so it can answer your
  phone. You can turn this off.
- **Android app 0.2.0**: reaches your computer through Tailscale when you're away, says
  how to set it up when it can't, and keeps trying by itself.
- **A stuck model is noticed and reloaded.** If the model stops answering without
  closing, a reply used to hang for up to ten minutes. Now, if a reply doesn't start
  within two minutes or stops partway for 45 seconds, Kindred reloads the model and
  answers once it's back.
- **Everything recovers, not just replies.** Corrections, translations, the review
  and memories also bring the model back when it has closed or got stuck, and say
  to try again in a minute instead of showing an error.
- **Speech recognition recovers.** If Whisper fails (say, the graphics driver
  resets), it's reloaded straight away; if it fails again within ten minutes, it
  moves to the processor. If it can't load at all, Kindred tries again every five
  minutes.
- **The voice retries once.** A dropped connection to the voice service no longer
  skips a sentence.
- **A log to look at after a crash.** `logs/server.log` records when the model and
  speech recognition start, fail and recover. It never holds what anyone said.
- **Your own topic.** Under "What shall we talk about?", choose **Your own topic** and
  write anything: "my trip to Japan", "ordering at a bakery", "my new job". It can be
  a situation to act out, too. Your topic shows in the header and in your history.
- **Shorter replies.** A new **Replies** setting, next to the speed, sets how much they
  say each turn: short (one or two sentences), normal (up to four, as before) or
  longer (up to six). It takes effect from the next reply.
- **Tidier reviews.** The session review shows emphasis in italics instead of
  asterisks, and the README shows a whole review.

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
