# Kindred for Android: plan

Status: approved 5 Dec 2026, with distribution through GitHub Releases. The first build is
in progress (see "Built so far" at the end). It builds on the phone companion from PR #2
(`companion.py` and the "Companion app" section of `server.py`).

## Goal

A phone app that finds Kindred on the home Wi-Fi by itself, pairs once, and opens the
conversation, with no "not private" warning, no address to type, and no hosted compute.
Kindred keeps running on the computer, and the phone is only a microphone, speaker and screen.

## Direction: a thin native shell (agreed, with one change)

- **A Kotlin app with one WebView** that loads the Kindred page from the computer. There is
  one UI to maintain, and every fix to `static/` reaches the app without an app update.
  The native part handles what a browser tab does badly: finding the computer, pairing,
  the microphone permission, keeping the screen on, and trusting Kindred's own certificate.
- **The change: pin the key, not the certificate.** `ensure_cert()` makes a new key and
  certificate whenever the computer's IP address changes, and home routers change it often.
  Pinning the certificate would force a re-pair each time. The server should keep one key
  and only reissue the certificate around it, and the app pins the SHA-256 of the public
  key (SPKI). Then the pin stays valid across address changes and renewals.
- **Rejected alternatives:** a native Compose UI would mean two UIs. A Trusted Web Activity
  needs a publicly trusted certificate, which a computer at home can't get. Flutter or React
  Native add a toolchain and gain nothing over a WebView here.

## Server changes (Python, all in the companion code)

1. **mDNS advertising** with the `zeroconf` package (pure Python, MIT, small), only while the
   companion is on. It is registered in `start_phone()` and removed in `stop_phone()`, and
   re-registered when the IP changes.
   - Service: `_kindred._tcp.local.`, port `phone_port` (8766), instance name
     "Kindred on <computer name>".
   - TXT record: `v=1` (protocol version), `id=<random server id>` (stored in
     `companion/settings.json`, not secret, used to tell two computers apart), `kp=<first
     16 hex chars of the key pin>`. It never holds the pairing token.
   - `zeroconf` is added to `requirements.txt` and to the `available()` check. If it is
     missing, the companion still works through the QR code.
2. **A stable key.** `ensure_cert()` reuses `key.pem` when it exists and only reissues the
   certificate (new IP in the SAN, or near expiry). A new function `key_pin()` returns the
   base64 SHA-256 of the public key.
3. **The QR code carries the pin and id:**
   `https://<ip>:8766/?pair=<token>&kp=<pin>&id=<server id>`. A phone camera still opens it
   in the browser as today (the server ignores the extra parameters), and the app reads
   all three.
4. **A short pairing code** as an alternative to scanning. "Pair a phone" on the computer
   shows a 6-digit code that lasts 5 minutes and allows 5 wrong tries (then a new code).
   `POST /api/companion/pair {"code": "123456"}` on the phone port returns
   `{"token", "id"}`. With a code there is no pin from the QR, so the app trusts the key
   it sees on first connection, checks it against `kp` in the TXT record, and shows
   "Paired with Kindred on <computer name>". The QR remains the recommended route.
5. **`GET /api/companion/hello`**, open without pairing: `{"app": "kindred", "v": 1,
   "id", "name", "version"}`. The app uses it to confirm it reached Kindred, the right
   computer, and a compatible version. It reveals nothing personal.
6. **Recognising the app:** the app adds `KindredApp/<version>` to the WebView's user agent,
   and `/api/options` adds `"in_app": true`. The page then hides browser-only hints such as
   "add to home screen" and the certificate explanation.
7. "Unpair phones" (`new_token()`) already disconnects the app as well, so nothing changes there.

Estimated size: about 150 lines of Python plus a small change to the companion panel.

## The app's screens

1. **Finding Kindred:** shown at launch. It first tries the last address that worked (with
   `hello`), then browses `_kindred._tcp` with Android's `NsdManager`. It connects
   automatically to the paired computer (same `id`). If several unpaired ones are found,
   it lists them by name. A spinner with "Looking for Kindred on this Wi-Fi…" times out
   after about 8 seconds to screen 4.
2. **Pairing:** shown once, or after "Unpair phones". It has two buttons:
   - **Scan the code on your computer** uses Google's code scanner
     (`play-services-code-scanner`). That needs no camera permission and no camera code in
     the app. The QR also gives the IP, so this route works even where mDNS is blocked.
   - **Enter a code** uses the 6-digit code, for a computer that is found but where
     scanning is awkward.
   It saves the token, id, key pin and last address in app-private storage.
3. **Conversation:** a full-screen WebView that loads `https://<ip>:8766/?pair=<token>`.
   - Certificate: `onReceivedSslError` calls `proceed()` only if the server's public-key
     hash equals the pin, and cancels otherwise. This is why the warning disappears.
   - Microphone: the app requests `RECORD_AUDIO` the first time, then grants
     `RESOURCE_AUDIO_CAPTURE` in `onPermissionRequest`, only for the paired origin.
   - Sound: `mediaPlaybackRequiresUserGesture = false`, so replies play without a tap.
   - Screen: `FLAG_KEEP_SCREEN_ON` while the conversation is in front, released when the
     app goes to the background.
   - Back button: goes back inside the page first, then leaves the app. If the connection
     drops, the app goes back to screen 1 instead of showing a WebView error page.
4. **Can't find your computer:** a short checklist:
   - Kindred is running and **Phone companion** is on.
   - The phone and the computer are on the same Wi-Fi (not a guest network, and not mobile data).
   - Windows allowed Kindred through the firewall on private networks.
   It also offers **Try again**, **Scan the code instead** (which works without discovery),
   and a small **Enter the address** link for odd networks.

Settings stay minimal: an overflow menu with "Forget this computer" and an About page
(version and licence). Interface languages: the app's own few strings in English, Spanish
and French to match the installers, and the WebView page keeps its own language handling.

## What stays in the browser version

Everything. The QR code still opens the page in any phone browser, which is the path for
iPhones and for anyone who doesn't install the app. The browser keeps the one-time
certificate warning, explained on the pairing page. The pairing page can add a line:
"On Android? Get the Kindred app for an easier connection" with a link to the release.
No feature is moved into the app only.

## Build and test without Android Studio

- **Code:** a new `android/` folder in this repo with a Gradle wrapper, Kotlin, one
  module, `minSdk 26` (Android 8), and `targetSdk` at the current level. Dependencies:
  AndroidX core, WebKit and Play services code scanner. There is no Compose, because the
  native screens are simple layouts.
- **CI:** `.github/workflows/android.yml` runs on changes under `android/**`. It uses
  `setup-java` (JDK 17) and `gradle/actions/setup-gradle`, runs `./gradlew lint assembleDebug`,
  and uploads `kindred-debug.apk` as a build artifact. Actions minutes are free for public repos.
- **Release signing:** one upload or release keystore, kept as GitHub secrets
  (base64 keystore and passwords). A tag like `android-v0.1.0` builds a signed release APK and
  attaches it to a GitHub Release, in the same way `release.yml` already works. The user makes
  the keystore once and must back it up, because losing it means users have to uninstall to update.
- **Installing on the Pixel:** either download the artifact or release APK on the phone and
  allow "install unknown apps" for the browser, or use `adb install` over USB. That needs
  only Google's small platform-tools download (about 10 MB, no Android Studio or emulator).
  Nothing heavy runs on the PC.
- **Test pass** on the Pixel 8, Galaxy Z Flip7 and S25 Ultra: first pairing by QR and by
  code; reconnecting after the computer's IP changes; the companion turned off and on;
  "Unpair phones"; a 10-minute conversation with the screen on; switching apps mid-reply;
  Bluetooth earbuds; a Wi-Fi network with no mDNS (QR fallback). The Python side gets unit
  tests for the pin, the code limits and `hello`, plus a check in `install-test.yml`
  that the service registers.

## Distribution

The current rules (searched 5 December 2026; check again before starting):

| | GitHub Releases (APK built by Actions) | Google Play |
|---|---|---|
| Cost | Free | $25 once (developer account) |
| Before the first public release | Nothing | Personal accounts created after 13 Nov 2023 need a closed test with **at least 12 testers opted in for 14 days in a row**, then must apply for production access. Third-party reports say Google now also rejects tests with too little engagement. |
| Also needed | Release signing | Privacy policy page, Data safety form, store listing and screenshots, identity verification, and reviews on each update |
| Installing | "Install unknown apps" warning, or ADB | One tap, with automatic updates |
| Updates | Manual (the app could check the latest release and offer it) | Automatic |

**A rule coming for both routes:** Google's Android developer verification. From
30 Sept 2026, certified phones in Brazil, Indonesia, Singapore and Thailand only install
apps from developers who registered with Google, and it extends **worldwide in 2027**.
Unregistered apps can still be installed through a new "advanced" flow (warnings, a restart
and a waiting period), and `adb install` stays exempt according to reports. Google also
announced a free limited-distribution account for hobbyists. So by 2027 an APK on GitHub
will probably need the developer either to register (the same $25 Developer Console) or to use
the free hobbyist account. Otherwise learners face the advanced flow.

**Recommendation:** start with **GitHub Releases**. It is free, there's no waiting, it suits
an MIT project, and it lets the three test phones prove the app first. Register for
developer verification (free tier if it fits, otherwise $25) before the 2027 worldwide
enforcement. Move to Play only if non-technical learners find sideloading too hard, and then
plan for the 12-tester, 14-day closed test. (F-Droid is a free possibility later. It builds
from source, so the app needs no proprietary dependencies, and that rules out the Play
services scanner unless a fallback scanner is added.)

## Effort (rough)

| Piece | Effort |
|---|---|
| Server: mDNS, stable key and pin, QR parameters, `hello`, pairing code, `in_app` | ~0.5–1 day |
| App: project, CI, discovery, pairing, WebView with pin, mic and screen | ~2–3 days |
| Testing on the three phones and fixing quirks | ~1–2 days |
| Signed GitHub Releases and an in-app "new version" notice | ~0.5 day |
| If Play: listing, privacy policy, Data safety, 14-day test | +1 day of work, and at least 2–3 weeks of waiting |

## Risks

- **WebView audio and microphone:** `getUserMedia` needs a secure origin. Proceeding past
  a pinned SSL error should give one, but this must be checked on a real phone first,
  because it is the riskiest assumption. The fallback is a real certificate chain: the
  app trusts a small Kindred CA whose key lives on the computer, through a custom
  TrustManager and a WebView proxy, which is more work. Other risks: echo cancellation
  and Bluetooth routing differ from Chrome, and autoplay rules (handled by the setting above).
- **Play policy:** Google flags apps whose `onReceivedSslError` calls `proceed()`. Ours
  proceeds only on a pin match, but an automated review could still flag it. That matters
  only for the Play route.
- **Samsung battery savers:** One UI may put the app to sleep or cut Wi-Fi when the screen
  is off. The app keeps the screen on during a conversation and doesn't try to run in
  the background, which avoids most of this. It can link to Samsung's "Never sleeping apps"
  setting if testers hit it.
- **Networks that block mDNS:** guest networks, mesh routers with "AP isolation" or
  multicast filtering, and some ISP routers. The fallback is the remembered last address,
  then the QR, which holds the IP. Windows Firewall may also block UDP 5353 for Python, so
  the installer's existing firewall rule may need a UDP entry.
- **Windows mDNS port sharing:** Windows' own mDNS responder also uses 5353. `zeroconf`
  normally shares it, but this needs testing on the user's PC.
- **New Android local-network permission:** newer Android versions are adding a permission
  for reaching local devices. The app should declare whatever the current target SDK
  requires (`NEARBY_WIFI_DEVICES` or its successor) and ask with a clear reason.
- **Developer verification** (see Distribution) could add a step for learners from 2027
  unless the developer registers.
- **IP changes:** solved by pinning the key and rediscovering. It needs a test.

## Built so far (first build)

- **Server:** `companion.py` keeps one key across certificate renewals and adds
  `key_pin()`, `pair_url()` (the QR code now carries `kp` and `id`) and `Announcer`, which
  announces `_kindred._tcp` with `zeroconf` on the home network's interface only, re-checking
  the address every 30 s. `server.py` adds `GET /api/companion/hello` (open to unpaired
  phones) and `in_app` in `/api/options`. Checked on the user's PC: the pin is the same
  after the certificate is remade for a new address, and the announcement resolves.
- **App:** `android/` is one Kotlin activity with no AndroidX. It has the four screens,
  NsdManager discovery, Google's code scanner, a WebView that proceeds only on the pinned
  key, microphone hand-off, keep-screen-on, and English, Spanish and French strings.
  Its version is in `android/VERSION`.
- **CI:** `.github/workflows/android.yml` builds `kindred-debug.apk` on every change under
  `android/`, and a signed release on an `android-vX.Y.Z` tag (`--latest=false`, so the
  installers' `releases/latest` stays on Kindred itself).
- **Not yet:** the 6-digit pairing code (the QR covers pairing, and has the
  advantage of carrying the pin), the "Get the Android app" line on the pairing page (after
  a first release exists), an in-app update notice, and the release keystore secrets.
