"""Kindred: hands-free conversation practice in Spanish, English or French, with people
who remember you.

Run:  python server.py   (or double-click "Start Spanish Tutor.bat")

Starts LM Studio's server and loads Gemma if needed, loads Whisper, then
opens the conversation page in your browser.
"""

import asyncio
import contextlib
import json
import os
import random
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
import unicodedata
import webbrowser
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse

import edge_tts
import numpy as np
import uvicorn
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
import openai
from openai import AsyncOpenAI, OpenAI

import away
import characters
import companion
import langs
import prompts
import world

ROOT = Path(__file__).resolve().parent
# Kindred's version, from the VERSION file that each release is built with.
VERSION = (ROOT / "VERSION").read_text(encoding="utf-8").strip() if (ROOT / "VERSION").exists() else "dev"
STATIC = ROOT / "static"
SESSIONS = ROOT / "sessions"
SESSIONS.mkdir(exist_ok=True)
MEMORIES = ROOT / "memories"
MEMORIES.mkdir(exist_ok=True)
# Other learners (see companion.py) keep theirs apart: learners/<id>/sessions and
# learners/<id>/memories. The main learner's stay where they always were.
LEARNERS = ROOT / "learners"
# Changes whenever the Python code changes, so a relaunch can tell it should replace
# an older server that's still running.
CODE_VERSION = str(int(max(p.stat().st_mtime for p in ROOT.glob("*.py"))))

# ── Config ────────────────────────────────────────────────────────────────────

DEFAULT_CONFIG = {
    "lmstudio": {
        "url": "http://127.0.0.1:1234/v1/",
        "api_key": "lm-studio",
        "model": "google/gemma-4-e4b",
        "context_length": 32768,
        "auto_start": True,
    },
    "whisper": {"model": "small", "device": "cpu", "compute_type": "int8", "beam_size": 3},
    "student_gender": "masculino",  # masculino | femenino | "" (neutral)
    "port": 8765,
    "phone_port": 8766,  # the companion app's secure address on the home network
    "open_browser": True,
}


def load_config() -> dict:
    cfg = json.loads(json.dumps(DEFAULT_CONFIG))
    path = ROOT / "config.json"
    if path.exists():
        user = json.loads(path.read_text(encoding="utf-8"))
        for key, val in user.items():
            if isinstance(val, dict) and isinstance(cfg.get(key), dict):
                cfg[key].update(val)
            else:
                cfg[key] = val
    return cfg


CFG = load_config()
LM = CFG["lmstudio"]
llm = AsyncOpenAI(base_url=LM["url"], api_key=LM["api_key"], max_retries=1)
MODEL_ID = LM["model"]
NO_THINK = {"reasoning_effort": "none"}  # Gemma 4 otherwise "thinks" for seconds first

# How long a reply may take before the model counts as stuck (it's then reloaded).
# The first words can be slow (the model reads the whole conversation first, and may
# be finishing another request); after that, words come several times a second.
FIRST_WORDS_SECONDS = float(LM.get("first_words_seconds", 120))
NEXT_WORDS_SECONDS = float(LM.get("next_words_seconds", 45))


def answer_seconds(max_tokens: int) -> float:
    """The time allowed for a whole (not streamed) answer of up to max_tokens."""
    return FIRST_WORDS_SECONDS + max_tokens * 0.2


# ── Event log: logs/server.log ────────────────────────────────────────────────
# Model and speech-recognition events (starting, ready, errors, recoveries), so
# there's something to look at after a crash. Never what anyone said.

LOGS = ROOT / "logs"
_log_lock = threading.Lock()


def log(tag: str, msg: str):
    print(f"[{tag}] {msg}")
    try:
        with _log_lock:
            LOGS.mkdir(exist_ok=True)
            f = LOGS / "server.log"
            if f.exists() and f.stat().st_size > 1_000_000:
                f.replace(LOGS / "server.old.log")
            with f.open("a", encoding="utf-8") as fh:
                fh.write(f"{datetime.now():%Y-%m-%d %H:%M:%S} [{tag}] {msg}\n")
    except OSError:
        pass  # logging must never break the app

# Voices per language: the pack's list, plus each person's own regional voice.
VOICES = {code: list(pack.VOICES) for code, pack in langs.PACKS.items()}
for _c in characters.CHARACTERS.values():
    if _c["voice"] not in {v for _, v in VOICES[_c["lang"]]}:
        VOICES[_c["lang"]].append((f"{_c['short']} — {_c['country']}", _c["voice"]))
VOICE_CODES = {v for vs in VOICES.values() for _, v in vs}

# Status for the page: a state, plus a message code (and argument) that the page
# shows in its own language; *_detail is the same message in English, for logs.
STATUS_TEXT = {
    "waiting": "Waiting…",
    "lms_start": "Starting LM Studio's server…",
    "ctx_widen": "Reloading the model with a {arg}-token context…",
    "loading": "Loading {arg} onto the GPU…",
    "no_lms": "Can't find 'lms'; open LM Studio and load the model by hand.",
    "warming": "Warming up the model…",
    "ready": "{arg} ready",
    "restarting": "LM Studio closed; reloading the model…",
    "hung": "The model stopped responding; reloading it…",
    "error": "LM Studio error: {arg}",
    "stt_loading": "Loading Whisper ({arg})…",
    "stt_reloading": "Speech recognition stopped; reloading Whisper…",
    "stt_ready": "Whisper {arg} ready",
    "stt_error": "Whisper error: {arg}",
}
status = {"llm": "starting", "llm_code": "waiting", "llm_arg": "", "llm_detail": "Waiting…",
          "stt": "starting", "stt_code": "waiting", "stt_arg": "", "stt_detail": "Waiting…"}


def set_status(kind: str, code: str, arg="", state: str | None = None):
    """kind: 'llm' or 'stt'."""
    status.update({f"{kind}_code": code, f"{kind}_arg": str(arg),
                   f"{kind}_detail": STATUS_TEXT[code].format(arg=arg)})
    if state:
        status[kind] = state


stt_model = None

# ── Startup: LM Studio + Whisper (background threads) ────────────────────────


def lmstudio_home() -> Path:
    """~/.lmstudio, unless LM Studio was told to keep its files elsewhere."""
    pointer = Path.home() / ".lmstudio-home-pointer"
    try:
        if pointer.exists() and (p := pointer.read_text(encoding="utf-8").strip()):
            return Path(p)
    except OSError:
        pass
    return Path.home() / ".lmstudio"


def find_lms() -> str | None:
    found = shutil.which("lms")
    if found:
        return found
    candidate = lmstudio_home() / "bin" / ("lms.exe" if sys.platform == "win32" else "lms")
    return str(candidate) if candidate.exists() else None


def run_lms(lms: str, *args, timeout=900) -> subprocess.CompletedProcess:
    flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
    return subprocess.run(
        [lms, *args], capture_output=True, text=True, encoding="utf-8",
        errors="replace", timeout=timeout, creationflags=flags,
    )


def start_llm(reload: bool = False):
    """Start LM Studio's server and load the model if needed. reload: unload it first
    even if it's loaded (it stopped responding)."""
    global MODEL_ID
    try:
        lms = find_lms()
        if LM.get("auto_start") and lms:
            set_status("llm", "lms_start")
            port = str(urlparse(LM["url"]).port or 1234)
            run_lms(lms, "server", "start", "-p", port, timeout=120)

            loaded = []
            ps = run_lms(lms, "ps", "--json", timeout=60)
            try:
                loaded = json.loads(ps.stdout or "[]")
            except json.JSONDecodeError:
                pass
            match = [m for m in loaded if LM["model"] in (m.get("modelKey"), m.get("identifier"))]
            if match and reload:
                set_status("llm", "hung")
                log("LLM", f"unloading {match[0]['identifier']} to load it again")
                run_lms(lms, "unload", match[0]["identifier"], timeout=120)
                match = []
            if match and (match[0].get("contextLength") or 0) < LM["context_length"]:
                # loaded with a smaller context than configured: reload it
                set_status("llm", "ctx_widen", LM["context_length"])
                run_lms(lms, "unload", match[0]["identifier"], timeout=120)
                match = []
            if match:
                MODEL_ID = match[0]["identifier"]
            else:
                set_status("llm", "loading", LM["model"])
                r = run_lms(lms, "load", LM["model"], "--gpu", "max",
                            "-c", str(LM["context_length"]), "--parallel", "2", "-y")
                if r.returncode != 0:
                    raise RuntimeError((r.stdout + r.stderr).strip()[-400:])
                MODEL_ID = LM["model"]
        elif LM.get("auto_start"):
            set_status("llm", "no_lms")

        # Wait for the API and warm the model up so the first reply is fast.
        set_status("llm", "warming")
        client = OpenAI(base_url=LM["url"], api_key=LM["api_key"],
                        timeout=FIRST_WORDS_SECONDS, max_retries=0)
        last_err = None
        for _ in range(60):
            try:
                client.chat.completions.create(
                    model=MODEL_ID, max_tokens=1, extra_body=NO_THINK,
                    messages=[{"role": "user", "content": "Hola"}],
                )
                set_status("llm", "ready", MODEL_ID, state="ready")
                log("LLM", f"{MODEL_ID} ready")
                return
            except Exception as e:  # server still starting, or model not loaded
                last_err = e
                time.sleep(2)
        raise RuntimeError(str(last_err))
    except Exception as e:
        set_status("llm", "error", e, state="error")
        log("LLM", f"ERROR: {e}")


def llm_state() -> str:
    """'loaded', 'not-loaded', 'small-context', or 'down' (LM Studio isn't answering)."""
    import urllib.error
    import urllib.request
    base = LM["url"].split("/v1")[0]
    req = urllib.request.Request(f"{base}/api/v0/models/{MODEL_ID}",
                                 headers={"Authorization": f"Bearer {LM['api_key']}"})
    try:
        with urllib.request.urlopen(req, timeout=4) as r:
            info = json.loads(r.read())
    except urllib.error.HTTPError:
        return "not-loaded"
    except Exception:
        return "down"
    state = info.get("state", "not-loaded")
    if state == "loaded" and (info.get("loaded_context_length") or LM["context_length"]) < LM["context_length"]:
        return "small-context"  # auto-loaded by LM Studio with its default, smaller context
    return state


_recovering = threading.Lock()


def recover_llm(reason: str, reload: bool = False):
    """LM Studio quit, dropped the model, or the model got stuck: start it again and
    reload (one recovery at a time)."""
    if not _recovering.acquire(blocking=False):
        return
    try:
        log("LLM", f"{reason}: restarting LM Studio and reloading the model")
        set_status("llm", "hung" if reload else "restarting", state="starting")
        start_llm(reload=reload)
    finally:
        _recovering.release()


MODEL_RESTARTING = "The model stopped; it's restarting. Try again in a minute."


class ModelRestarting(Exception):
    """The model failed and is being brought back; the page should wait and try again."""


async def model_failed(what: str, e: Exception) -> bool:
    """A request to the model failed: if LM Studio is gone, the model unloaded, or it
    stopped responding, start bringing it back. Returns whether a recovery started
    (or one already is), so the caller can tell the page to wait rather than give up."""
    if _recovering.locked() or status["llm"] == "starting":
        return True
    if not LM.get("auto_start"):
        return False
    stuck = isinstance(e, (asyncio.TimeoutError, TimeoutError, openai.APITimeoutError))
    state = await asyncio.to_thread(llm_state)
    if state == "loaded" and not stuck:
        return False  # an ordinary error (say, a bad request): nothing to recover from
    if stuck and state == "loaded":
        reason, reload = f"{what}: the model stopped responding", True
    else:
        reason, reload = f"{what} failed, model {state}", False
    threading.Thread(target=recover_llm, args=(reason, reload), daemon=True).start()
    return True


async def ask_model(what: str, max_tokens: int, **kwargs):
    """One (not streamed) request to the model, with a time limit. If the model is gone
    or stuck, it's brought back and ModelRestarting is raised."""
    if _recovering.locked():
        raise ModelRestarting()
    try:
        return await asyncio.wait_for(
            llm.chat.completions.create(model=MODEL_ID, max_tokens=max_tokens,
                                        extra_body=NO_THINK, **kwargs),
            answer_seconds(max_tokens))
    except Exception as e:
        if await model_failed(what, e):
            raise ModelRestarting() from e
        raise


def watchdog():
    """Keep an eye on LM Studio; bring the model back if it disappears. (A model that's
    loaded but stuck is caught by the time limits on requests instead.)"""
    misses, since_error, since_stt = 0, 0, 0
    while True:
        time.sleep(10)
        try:
            # Whisper failed to load (or reload): try again every few minutes.
            if status["stt"] == "error" and not _stt_loading.locked():
                since_stt += 10
                if since_stt >= 300:
                    since_stt = 0
                    threading.Thread(target=reload_stt, args=("retry after error",), daemon=True).start()
            if not LM.get("auto_start") or _recovering.locked():
                continue
            if status["llm"] == "error":  # a failed start: try again every minute
                since_error += 10
                if since_error >= 60:
                    since_error = 0
                    threading.Thread(target=recover_llm, args=("retry after error",), daemon=True).start()
                continue
            if status["llm"] != "ready":
                continue
            state = llm_state()
            misses = misses + 1 if state != "loaded" else 0
            if misses >= 2:  # two checks in a row (~20 s), so a brief hiccup doesn't trigger it
                misses = 0
                recover_llm(f"model {state}")
        except Exception as e:  # noqa: BLE001 - the watchdog must keep running
            log("WATCHDOG", f"error: {e!r}")


_stt_loading = threading.Lock()
_stt_failures: list[float] = []  # when transcribing failed lately


def start_stt(force_cpu: bool = False):
    global stt_model
    with _stt_loading:
        w = CFG["whisper"]
        device, compute = ("cpu", "int8") if force_cpu else (w["device"], w["compute_type"])
        set_status("stt", "stt_loading", w["model"])
        try:
            from faster_whisper import WhisperModel
            try:
                model = WhisperModel(w["model"], device=device, compute_type=compute)
                warm_up(model)
            except Exception as e:
                if device == "cpu":
                    raise
                log("STT", f"{device} failed ({e}); falling back to CPU")
                model = WhisperModel(w["model"], device="cpu", compute_type="int8")
                warm_up(model)
        except Exception as e:
            set_status("stt", "stt_error", e, state="error")
            log("STT", f"ERROR: {e}")
            return
        stt_model = model
        set_status("stt", "stt_ready", w["model"], state="ready")
        log("STT", f"Whisper {w['model']} ready")


def warm_up(model):
    list(model.transcribe(np.zeros(16000, dtype=np.float32), language="es")[0])


def reload_stt(reason: str):
    """Whisper failed (say, the graphics driver reset): load it again. If it fails
    twice within ten minutes on the graphics card, use the processor instead."""
    global stt_model
    if _stt_loading.locked():
        return
    now = time.time()
    _stt_failures[:] = [t for t in _stt_failures if now - t < 600] + [now]
    force_cpu = len(_stt_failures) >= 2 and CFG["whisper"]["device"] != "cpu"
    log("STT", f"{reason}: reloading Whisper" + (" on the processor" if force_cpu else ""))
    stt_model = None
    set_status("stt", "stt_reloading", state="starting")
    start_stt(force_cpu=force_cpu)


# ── Helpers ───────────────────────────────────────────────────────────────────

# What Whisper "hears" in silence (it was trained on subtitled videos).
HALLUCINATIONS = tuple(h for pack in langs.PACKS.values() for h in pack.HALLUCINATIONS)


def _transcribe(model, audio: np.ndarray, lang: str) -> str:
    segments, _ = model.transcribe(
        audio, language=langs.get(lang).WHISPER, beam_size=CFG["whisper"]["beam_size"],
        condition_on_previous_text=False, vad_filter=False,
    )
    parts = []
    for s in segments:
        if s.no_speech_prob > 0.6 and s.avg_logprob < -1.0:
            continue
        text = s.text.strip()
        if text and not any(h in text.lower() for h in HALLUCINATIONS):
            parts.append(text)
    return " ".join(parts).strip()


def clean_for_tts(text: str) -> str:
    text = re.sub(r",?\s*\[[^\]\n]{1,40}\]", "", text)  # a stray "[nombre]" placeholder
    text = re.sub(r"[*_#`~>|]", "", text)
    text = re.sub(r"(\w+)/[ao]s?\b", r"\1", text)  # guapo/a -> guapo
    text = re.sub(r"(\w+)(?:·e|\(e\))(s?)(?!\w)", r"\1\2", text)  # content·e, content(e) -> content
    text = "".join(
        ch for ch in text
        if not unicodedata.category(ch).startswith("So") and unicodedata.category(ch) != "Cs"
    )
    return re.sub(r"\s+", " ", text).strip()


def normalize_history(L, history: list, scenario: str | None, memory: dict | None = None,
                      name: str = "") -> list:
    """Clean roles, merge consecutive same-role turns (Gemma needs strict
    alternation), make it start with a user turn, and trim to fit context."""
    msgs = []
    for m in history or []:
        role, content = m.get("role"), (m.get("content") or "").strip()
        if role not in ("user", "assistant") or not content:
            continue
        if msgs and msgs[-1]["role"] == role:
            msgs[-1]["content"] += "\n" + content
        else:
            msgs.append({"role": role, "content": content})

    budget = int(LM["context_length"] * 4 * 0.55)  # ~4 chars/token, leave room
    trimmed = False
    while len(msgs) > 2 and sum(len(m["content"]) for m in msgs) > budget:
        msgs.pop(0)
        trimmed = True
        if msgs and msgs[0]["role"] == "assistant":
            msgs.pop(0)

    if not msgs or msgs[0]["role"] == "assistant":
        trigger = L.T["continue"] if trimmed else prompts.start_trigger(L, scenario, memory, name)
        msgs.insert(0, {"role": "user", "content": trigger})
    return msgs


BOUNDARY = re.compile(r'(?:[.!?…]+["»”)\]]*\s+|\n+)')


def cap_reply(full: str, delta: str, cap: int) -> tuple[str, bool]:
    """Trim the new text so the reply ends after `cap` sentences; True once it does."""
    ends = [m.end() for m in BOUNDARY.finditer(full + delta)]
    if len(ends) < cap:
        return delta, False
    return delta[:max(0, ends[cap - 1] - len(full))], True


def split_ready(buf: str, min_len: int) -> tuple[list[str], str]:
    out, start = [], 0
    for m in BOUNDARY.finditer(buf):
        chunk = buf[start:m.end()].strip()
        if len(chunk) >= min_len:
            out.append(chunk)
            start = m.end()
    return out, buf[start:]


async def llm_json(system: str, user: str, schema: dict, max_tokens=600, what="request") -> dict:
    r = await ask_model(
        what, max_tokens, temperature=0.2,
        messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
        response_format={"type": "json_schema",
                         "json_schema": {"name": "out", "strict": True, "schema": schema}},
    )
    text = r.choices[0].message.content or ""
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", text, re.S)
        if m:
            return json.loads(m.group(0))
        raise


def sse(obj: dict) -> str:
    return f"data: {json.dumps(obj, ensure_ascii=False)}\n\n"


def learner_dirs(lid: str) -> tuple[Path, Path]:
    """A learner's (sessions, memories) folders."""
    if lid == companion.MAIN:
        return SESSIONS, MEMORIES
    if not re.fullmatch(r"l[0-9a-f]{8}", lid or ""):
        raise HTTPException(403)
    dirs = LEARNERS / lid / "sessions", LEARNERS / lid / "memories"
    for d in dirs:
        d.mkdir(parents=True, exist_ok=True)
    return dirs


def all_learners() -> list[str]:
    return [companion.MAIN, *companion.load()["learners"]]


def learner_of(request: Request) -> str:
    """Whose request this is: set by phone_pairing from the pairing secret the phone
    sent; on this computer itself, the main learner."""
    learner = getattr(request.state, "learner", None)
    if learner:
        return learner
    if from_phone(request):  # never guess whose it is
        raise HTTPException(403)
    return companion.MAIN


def session_path(sid: str, lid: str = companion.MAIN) -> Path:
    if not re.fullmatch(r"[\w-]{1,80}", sid or ""):
        raise HTTPException(400, "bad session id")
    return learner_dirs(lid)[0] / f"{sid}.json"


def helper_vars(settings: dict, char: dict | None = None) -> dict:
    """For the correction / translation / review prompts: the language being
    practised (the person's) and the learner's own language."""
    char = char or characters.get(settings.get("character"))
    return prompts.helper_vars(characters.pack(char), langs.native_name(settings.get("native")), settings, char)


# ── App ───────────────────────────────────────────────────────────────────────

app = FastAPI(title="Kindred")
app.mount("/static", StaticFiles(directory=STATIC), name="static")

# ── Companion app (Kindred on a phone, over the home network) ─────────────────

PHONE_PORT = int(CFG.get("phone_port") or 8766)
PHONE_HOST = "0.0.0.0"  # every network this computer is on, so a phone can reach it
# Unpaired phones may load these: the page's own code and icon, and the app's check
# that it reached Kindred; nothing personal.
PHONE_OPEN_PATHS = ("/static/", "/icon.png", "/api/companion/hello")


def from_phone(request: Request) -> bool:
    """Whether the request came in through the companion server, not this computer's own."""
    server = request.scope.get("server")
    return bool(server) and server[1] == PHONE_PORT and request.scope.get("scheme") == "https"


@app.middleware("http")
async def phone_pairing(request: Request, call_next):
    """Phones must have paired by scanning the QR code, which carries a secret.

    The secret arrives as ?pair=… on the address the code opens. It's kept in a
    cookie for the page's later requests; the address keeps it too, so a home-screen
    icon made from it (which on iPhones has its own cookies) still works.
    """
    if not from_phone(request):
        return await call_next(request)
    path = request.url.path
    if path.startswith(PHONE_OPEN_PATHS):
        return await call_next(request)
    pair = request.query_params.get("pair")
    from_link = companion.learner_for(pair)
    learner = (from_link or companion.learner_for(request.cookies.get(companion.COOKIE))
               or companion.learner_for(request.headers.get("x-kindred-pair")))
    if learner and request.client and away.is_tailnet(request.client.host):
        phone["ts_seen"] = time.time()  # proof that away-from-home works: shown as a ✓
    if learner:
        request.state.learner = learner  # whose conversations and memories these are
        response = await call_next(request)
        if from_link:
            response.set_cookie(companion.COOKIE, pair, max_age=400 * 86400, httponly=True,
                                secure=True, samesite="lax")
        return response
    if path.startswith("/api/"):
        return Response(status_code=403)
    return HTMLResponse(companion.PAIR_PAGE, status_code=403, headers={"Cache-Control": "no-store"})


class _PhoneServer(uvicorn.Server):
    def capture_signals(self):
        return contextlib.nullcontext()  # Ctrl+C is handled by the main server


phone = {"server": None, "task": None, "error": "", "watch": None, "ts_seen": 0.0}
announcer = companion.Announcer()
awake = away.Awake()
# Tailscale's state, asked at most every few seconds (it runs a command).
tailscale = {"at": 0.0, "info": {"installed": False, "running": False, "state": ""}}
# The trusted certificate for the ts.net name, when turned on and available.
ts_tls = {"ctx": None, "name": "", "state": ""}


async def ts_info(fresh: bool = False) -> dict:
    if fresh or time.monotonic() - tailscale["at"] > 5:
        tailscale["info"] = await asyncio.to_thread(away.status)
        tailscale["at"] = time.monotonic()
    return tailscale["info"]


def tls_context(config, default):
    """The phone server's TLS: Kindred's own certificate, except when a browser asks
    for this computer's ts.net name and a trusted Tailscale certificate is on."""
    ctx = default()

    def pick(sock, server_name, _ctx):
        if server_name and ts_tls["ctx"] and server_name.lower() == ts_tls["name"]:
            sock.context = ts_tls["ctx"]

    ctx.sni_callback = pick
    return ctx


async def refresh_ts_cert():
    """Loads (or drops) the trusted Tailscale certificate to match the setting."""
    import ssl
    if not companion.load()["ts_cert"]:
        ts_tls.update(ctx=None, name="", state="")
        return
    info = await ts_info(fresh=True)
    problem = await asyncio.to_thread(away.fetch_cert, info, companion.DIR)
    if problem:
        ts_tls.update(ctx=None, name="", state=problem)
        return
    cert, key = away.ts_cert_paths(companion.DIR)
    try:
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(str(cert), str(key))
    except (OSError, ssl.SSLError):
        ts_tls.update(ctx=None, name="", state="failed")
        return
    ts_tls.update(ctx=ctx, name=info["dns"].lower(), state="on")


def update_awake():
    """Holds the computer awake while the companion runs, if that option is on."""
    if phone["server"] and companion.load()["keep_awake"]:
        awake.hold()
    else:
        awake.let_go()


async def watch_address():
    """Keeps the network announcement on this computer's current address."""
    while True:
        await asyncio.sleep(30)
        with contextlib.suppress(Exception):
            await announcer.start(companion.lan_ip(), PHONE_PORT)


async def start_phone():
    """Starts the companion server inside the main server's event loop."""
    if phone["server"] or not companion.available():
        return
    phone["error"] = ""
    try:
        cert, key = companion.ensure_cert(companion.lan_ip())
        # Bind it here, so a busy port is an error to show, not uvicorn exiting the app.
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        if sys.platform != "win32":
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind((PHONE_HOST, PHONE_PORT))
        sock.set_inheritable(True)
    except OSError as e:
        phone["error"] = f"port {PHONE_PORT}: {e.strerror or e}"
        print(f"  Couldn't start the phone companion on {phone['error']}")
        return
    config = uvicorn.Config(app, ssl_certfile=str(cert), ssl_keyfile=str(key), ssl_context_factory=tls_context,
                            lifespan="off", log_level="warning")
    server = _PhoneServer(config)
    phone["server"] = server
    phone["task"] = asyncio.create_task(server.serve(sockets=[sock]))
    ip = companion.lan_ip()
    print(f"  Phone companion on: https://{ip or '<this computer>'}:{PHONE_PORT}")
    await announcer.start(ip, PHONE_PORT)
    phone["watch"] = asyncio.create_task(watch_address())
    update_awake()
    asyncio.create_task(refresh_ts_cert())


async def stop_phone():
    server, task, watch = phone["server"], phone["task"], phone["watch"]
    phone.update(server=None, task=None, watch=None)
    if watch:
        watch.cancel()
    await announcer.stop()
    awake.let_go()
    if server:
        server.should_exit = True
        with contextlib.suppress(Exception):
            await asyncio.wait_for(task, 10)
        print("  Phone companion off.")


def local_only(request: Request):
    if from_phone(request) or (request.client and request.client.host not in ("127.0.0.1", "::1")):
        raise HTTPException(403, "Only from the computer Kindred runs on.")


def away_url(token: str) -> str:
    """The away-from-home address for a phone's browser, or "" if Tailscale isn't up."""
    if not (tailscale["info"].get("running") and phone["server"]):
        return ""
    # With a trusted certificate on, browsers must use the ts.net name it's for.
    host = ts_tls["name"] if ts_tls["ctx"] else away.address(tailscale["info"])
    return f"https://{host}:{PHONE_PORT}/?pair={token}" if host else ""


def phone_state() -> dict:
    settings = companion.load()
    ip = companion.lan_ip()
    running = bool(phone["server"]) and phone["server"].started
    out = {"available": companion.available(), "enabled": settings["enabled"], "running": running,
           "error": phone["error"], "network": bool(ip), "address": f"https://{ip}:{PHONE_PORT}" if ip else ""}
    if running and ip:
        out["qr"] = companion.qr_svg(companion.pair_url(ip, PHONE_PORT, away.address(tailscale["info"])))
    return out


def away_state() -> dict:
    """The "Away from home" checks, for the phone panel."""
    info = tailscale["info"]
    settings = companion.load()
    ts_addr = away.address(info)
    out = {
        "platform": "windows" if sys.platform == "win32" else "mac" if sys.platform == "darwin" else "linux",
        "installed": bool(info.get("installed")),
        "running": bool(info.get("running")),
        "state": info.get("state", ""),
        "address": ts_addr,
        "dns": info.get("dns", ""),
        "tailnet": info.get("tailnet", ""),
        "https_available": bool(info.get("dns")) and info.get("dns") in info.get("cert_domains", []),
        "phone_seen": bool(phone["ts_seen"]),
        "keep_awake": settings["keep_awake"],
        "awake_held": awake.held,
        "awake_supported": away.Awake.supported(),
        "ts_cert": settings["ts_cert"],
        "ts_cert_state": ts_tls["state"],
        "firewall": {"category": "", "allowed": None},
    }
    if url := away_url(settings["token"]):
        out["url"] = url
        out["qr"] = companion.qr_svg(url)
    return out


@app.get("/api/companion/away")
async def companion_away_get(request: Request):
    local_only(request)
    await ts_info()
    out = away_state()
    if out["running"] and sys.platform == "win32":
        out["firewall"] = await asyncio.to_thread(away.windows_firewall, PHONE_PORT)
    return out


@app.post("/api/companion/away")
async def companion_away_set(request: Request):
    """Body: {"action": "install"|"sign_in"|"firewall"}, {"keep_awake": bool} or {"ts_cert": bool}."""
    local_only(request)
    body = await request.json()
    result = {}
    action = body.get("action")
    if action == "install":
        result = await asyncio.to_thread(away.install)
    elif action == "sign_in":
        result = await asyncio.to_thread(away.sign_in)
    elif action == "firewall" and sys.platform == "win32":
        await asyncio.to_thread(away.allow_through_firewall, PHONE_PORT)
        result = {"started": "firewall"}
    if "keep_awake" in body:
        companion.set_option("keep_awake", body["keep_awake"])
        update_awake()
    if "ts_cert" in body:
        companion.set_option("ts_cert", body["ts_cert"])
        await refresh_ts_cert()
    await ts_info(fresh=True)
    return {**away_state(), "result": result}


@app.get("/api/companion/hello")
async def companion_hello(request: Request):
    """Lets the app check it reached Kindred, and which computer, before pairing.

    A paired app (sending its secret as X-Kindred-Pair) also gets alt, the Tailscale
    address, so it learns it even if Tailscale was set up after the code was scanned.
    """
    out = {"app": "kindred", "v": companion.PROTOCOL, "id": companion.load()["id"],
           "name": companion.computer_name(), "version": VERSION}
    if companion.token_ok(request.headers.get("x-kindred-pair")):
        out["alt"] = away.address(await ts_info())
    return out


@app.get("/api/companion")
async def companion_get(request: Request):
    local_only(request)
    if phone["server"] and not phone["server"].started:
        await asyncio.sleep(0.5)  # it was just started: give it a moment
    await ts_info()
    return phone_state()


@app.post("/api/companion")
async def companion_set(request: Request):
    """Body: {"enabled": true|false} turns it on or off; {"unpair": true} disconnects phones."""
    local_only(request)
    body = await request.json()
    if body.get("unpair"):
        companion.new_token()
    if "enabled" in body:
        companion.set_enabled(body["enabled"])
        await (start_phone() if body["enabled"] else stop_phone())
        for _ in range(20):
            if not phone["server"] or phone["server"].started or phone["task"].done():
                break
            await asyncio.sleep(0.1)
    return phone_state()


@app.get("/api/learners")
async def learners_list(request: Request):
    local_only(request)
    return [{"id": lid, "name": l["name"]} for lid, l in companion.load()["learners"].items()]


@app.post("/api/learners")
async def learners_add(request: Request):
    """Body: {"name": "Sam"}. Someone else who'll use Kindred from their own phone."""
    local_only(request)
    name = " ".join(str((await request.json()).get("name") or "").split())[:40]
    if not name:
        raise HTTPException(400, "a name is needed")
    lid = companion.add_learner(name)
    log("LEARNERS", f"added {lid}")
    return {"id": lid, "name": name}


@app.delete("/api/learners/{lid}")
async def learners_remove(lid: str, request: Request):
    """Disconnects their phone. Their conversations and memories are moved aside to
    learners/removed/, as a backup that's never read."""
    local_only(request)
    if not companion.remove_learner(lid):
        raise HTTPException(404)
    folder = LEARNERS / lid
    if re.fullmatch(r"l[0-9a-f]{8}", lid) and folder.exists():
        (LEARNERS / "removed").mkdir(exist_ok=True)
        folder.replace(LEARNERS / "removed" / f"{lid}-{datetime.now():%Y%m%d-%H%M%S}")
    log("LEARNERS", f"removed {lid}")
    return {"ok": True}


@app.get("/api/learners/{lid}/code")
async def learners_code(lid: str, request: Request):
    """The codes that pair a phone for this learner: at home (also for the Android app),
    and for a phone's browser away from home."""
    local_only(request)
    token = companion.learner_token(lid)
    if not token:
        raise HTTPException(404)
    await ts_info()
    ip = companion.lan_ip()
    out = {"name": companion.load()["learners"].get(lid, {}).get("name", "")}
    if ip and phone["server"]:
        out["qr"] = companion.qr_svg(companion.pair_url(ip, PHONE_PORT, away.address(tailscale["info"]), token))
    if url := away_url(token):
        out["away_qr"] = companion.qr_svg(url)
    return out


@app.get("/icon.png")
async def icon():
    return FileResponse(ROOT / "assets" / "kindred.png", headers={"Cache-Control": "max-age=86400"})


@app.get("/")
async def index():
    # Stamp the page's scripts and styles with when they last changed, so a browser
    # never pairs a new page with an old copy of them it kept from before an update.
    stamp = str(int(max(p.stat().st_mtime for p in STATIC.iterdir())))
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    html = re.sub(r'"(/static/[\w.-]+\.(?:css|js))"', rf'"\1?v={stamp}"', html)
    return HTMLResponse(html, headers={"Cache-Control": "no-cache"})


@app.get("/api/status")
async def get_status():
    return {**status, "version": CODE_VERSION}


@app.post("/api/shutdown")
async def shutdown(request: Request):
    """Lets a newer launch replace this server (only from this computer)."""
    local_only(request)
    print("\n  A newer version is starting; closing this one.")
    threading.Timer(0.3, lambda: os._exit(0)).start()
    return {"ok": True}


@app.get("/api/options")
async def options(request: Request):
    return {
        "app_version": VERSION,
        "on_phone": from_phone(request),
        # Another learner's phone: their name, to fill in the start screen.
        "learner_name": companion.load()["learners"].get(learner_of(request), {}).get("name", ""),
        "in_app": "KindredApp/" in request.headers.get("user-agent", ""),
        "languages": [{"code": code, "name": pack.AUTONYM, "gendered": bool(pack.GENDER),
                       "dangling": pack.DANGLING, "sample": pack.VOICE_SAMPLE,
                       "default_character": pack.DEFAULT_CHARACTER,
                       "voices": [{"label": l, "code": c} for l, c in VOICES[code]]}
                      for code, pack in langs.PACKS.items()],
        "native": [{"code": c, "name": n} for c, n, _ in langs.NATIVE],
        "levels": prompts.LEVEL_IDS,
        "scenarios": [{"id": k, "roleplay": k in prompts.ROLEPLAY} for k in prompts.SCENARIO_IDS],
        "characters": characters.public_list(),
        "defaults": {"level": prompts.DEFAULT_LEVEL, "scenario": prompts.DEFAULT_SCENARIO,
                     "lang": langs.DEFAULT, "native": "en", "character": characters.DEFAULT_CHARACTER,
                     "gender": CFG.get("student_gender") or "masculino"},
    }


@app.post("/api/transcribe")
async def transcribe(request: Request):
    if stt_model is None:
        raise HTTPException(503, "Whisper is still loading" if status["stt_code"] != "stt_reloading"
                            else "Speech recognition stopped; it's reloading. Try again in a moment.")
    lang = request.query_params.get("lang") or langs.DEFAULT
    body = await request.body()
    audio = np.frombuffer(body, dtype=np.float32)
    if audio.size < 16000 * 0.3:
        return {"text": ""}
    t = time.time()
    model = stt_model
    try:
        text = await asyncio.to_thread(_transcribe, model, audio, lang)
    except Exception as e:
        # Whisper broke (say, the graphics driver reset): load it again in the background.
        if stt_model is model:
            log("STT", f"transcribing failed: {e!r}")
            threading.Thread(target=reload_stt, args=("transcribing failed",), daemon=True).start()
        raise HTTPException(503, "Speech recognition stopped; it's reloading. Try again in a moment.")
    print(f"[STT] {audio.size / 16000:.1f}s audio -> {time.time() - t:.2f}s: {text}")
    return {"text": text}


@app.post("/api/chat")
async def chat(req: dict, request: Request):
    settings = req.get("settings") or {}
    cid = settings.get("character")
    char = characters.get(cid)
    L = characters.pack(char)  # the language they speak
    scenario = prompts.chat_scenario(settings)
    memory = None if prompts.is_roleplay(scenario) else load_memory(cid, learner_of(request))
    # one small "what happened today" per conversation (stable for the whole session)
    now_text, season_key = world.now_for(char, L)  # their local time, season and festivities
    moments = characters.moments_for(char, season_key)
    today = random.Random(str(req.get("session") or "")).choice(moments) if moments else ""
    gender = settings.get("gender") or CFG.get("student_gender")
    name = re.sub(r"[^\w\s'-]", "", str(settings.get("name") or ""))[:40].strip()
    system = prompts.system_prompt(L, char, settings.get("level"), scenario,
                                   gender, memory, today, now_text, name,
                                   prompts.custom_topic(settings), settings.get("length"))
    messages = [{"role": "system", "content": system}]
    messages += normalize_history(L, req.get("history"), scenario, memory, name)
    prompts.remind_length(L, messages, settings.get("length"))
    cap = prompts.MAX_SENTENCES[prompts.length_id(settings.get("length"))]

    async def gen():
        buf, full, first = "", "", True
        stream = None
        try:
            if _recovering.locked():
                raise ModelRestarting()
            # Time limits, so a stuck model is noticed (and reloaded) instead of the
            # reply hanging: one for the first words, a shorter one between words.
            stream = await asyncio.wait_for(llm.chat.completions.create(
                model=MODEL_ID, messages=messages, stream=True,
                temperature=0.8, max_tokens=400, extra_body=NO_THINK,
            ), FIRST_WORDS_SECONDS)
            chunks = stream.__aiter__()
            limit = FIRST_WORDS_SECONDS
            while True:
                try:
                    chunk = await asyncio.wait_for(chunks.__anext__(), limit)
                except StopAsyncIteration:
                    break
                limit = NEXT_WORDS_SECONDS
                if not chunk.choices:
                    continue
                delta = chunk.choices[0].delta.content
                if not delta:
                    continue
                delta, over = cap_reply(full, delta, cap)
                full += delta
                buf += delta
                yield sse({"type": "delta", "text": delta})
                # Short first chunk so Elena starts talking quickly.
                ready, buf = split_ready(buf, 8 if first else 40)
                for s in ready:
                    first = False
                    yield sse({"type": "sentence", "text": s})
                if over:  # enough said: stop the model too
                    with contextlib.suppress(Exception):
                        await stream.close()
                    break
            if buf.strip():
                yield sse({"type": "sentence", "text": buf.strip()})
            yield sse({"type": "done", "text": full.strip()})
        except Exception as e:
            if isinstance(e, ModelRestarting) or await model_failed("reply", e):
                # the model is coming back: the page waits and asks again
                yield sse({"type": "error", "retry": True, "text": "The model closed; restarting it…"})
            else:
                yield sse({"type": "error", "text": str(e) or type(e).__name__})
        finally:
            if stream is not None:
                with contextlib.suppress(Exception):
                    await stream.close()

    return StreamingResponse(gen(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache"})


@app.post("/api/tts")
async def tts(req: dict):
    text = clean_for_tts(req.get("text", ""))
    if not text:
        return Response(status_code=204)
    voice = req.get("voice") if req.get("voice") in VOICE_CODES else VOICES[langs.DEFAULT][0][1]
    rate = req.get("rate") or "+0%"
    if not re.fullmatch(r"[+-]\d{1,2}%", rate):
        rate = "+0%"
    pitch = req.get("pitch") or "+0Hz"
    if not re.fullmatch(r"[+-]\d{1,2}Hz", pitch):
        pitch = "+0Hz"
    # Microsoft's voice service is online: on a network hiccup, try once more.
    for attempt in (1, 2):
        try:
            audio = await asyncio.wait_for(speak(text, voice, rate, pitch), 20)
            if audio:
                return Response(audio, media_type="audio/mpeg")
            err = "no audio came back"
        except Exception as e:  # noqa: BLE001
            err = str(e) or type(e).__name__
        if attempt == 1:
            await asyncio.sleep(0.5)
    log("TTS", f"voice failed twice: {err}")
    raise HTTPException(502, f"edge-tts: {err}")


async def speak(text: str, voice: str, rate: str, pitch: str) -> bytes:
    audio = bytearray()
    async for chunk in edge_tts.Communicate(text, voice, rate=rate, pitch=pitch).stream():
        if chunk["type"] == "audio":
            audio.extend(chunk["data"])
    return bytes(audio)


@app.post("/api/correct")
async def correct(req: dict):
    text = (req.get("text") or "").strip()
    if not text:
        return {"status": "correct", "corrected": "", "explanation": ""}
    context = (req.get("context") or "").strip()
    v = helper_vars(req.get("settings") or {})
    user = ((f"Their conversation partner said: «{context}»\n" if context else "")
            + f"Learner said, in {v['target']}: «{text}»")
    system = prompts.CORRECTION_SYSTEM.format(**v)
    try:
        return await llm_json(system, user, prompts.CORRECTION_SCHEMA, max_tokens=300, what="correction")
    except ModelRestarting:
        raise HTTPException(503, MODEL_RESTARTING)
    except Exception as e:
        raise HTTPException(502, str(e) or type(e).__name__)


@app.post("/api/log")
async def client_log(req: Request):
    """Microphone / page diagnostics from the browser, appended to logs/client.log."""
    try:
        body = await req.json()
    except Exception:
        return {"ok": False}
    logs = ROOT / "logs"
    logs.mkdir(exist_ok=True)
    f = logs / "client.log"
    if f.exists() and f.stat().st_size > 1_000_000:
        f.replace(logs / "client.old.log")
    line = json.dumps(body, ensure_ascii=False)[:2000]
    with f.open("a", encoding="utf-8") as fh:
        fh.write(f"{datetime.now():%Y-%m-%d %H:%M:%S} {line}\n")
    return {"ok": True}


@app.post("/api/translate")
async def translate(req: dict):
    text = (req.get("text") or "").strip()
    context = (req.get("context") or "").strip()
    if not text:
        return {"translation": ""}
    v = helper_vars(req.get("settings") or {})
    if context and context != text:
        messages = [{"role": "user", "content": prompts.TRANSLATE_WORD.format(word=text, context=context, **v)}]
    else:
        messages = [{"role": "system", "content": prompts.TRANSLATE_TEXT.format(**v)},
                    {"role": "user", "content": text}]
    try:
        r = await ask_model("translation", 300, messages=messages, temperature=0.1)
    except ModelRestarting:
        raise HTTPException(503, MODEL_RESTARTING)
    except Exception as e:
        raise HTTPException(502, str(e) or type(e).__name__)
    return {"translation": (r.choices[0].message.content or "").strip().strip('"')}


@app.post("/api/sessions/save")
async def save_session(req: dict, request: Request):
    path = session_path(req.get("id"), learner_of(request))
    existing = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    data = {
        "id": req["id"],
        "started": req.get("started") or existing.get("started") or datetime.now().isoformat(),
        "updated": datetime.now().isoformat(timespec="seconds"),
        "settings": req.get("settings") or {},
        "history": req.get("history") or [],
        "corrections": req.get("corrections") or [],
        "review": existing.get("review"),
        "memorized_len": existing.get("memorized_len", 0),
    }
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"ok": True}


@app.get("/api/sessions")
async def list_sessions(request: Request):
    out = []
    for p in sorted(learner_dirs(learner_of(request))[0].glob("*.json"), reverse=True):
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        turns = sum(1 for m in d.get("history", []) if m.get("role") == "user")
        if not turns:
            continue
        s = d.get("settings", {})
        char = characters.get(s.get("character"))
        out.append({
            "id": d["id"], "started": d.get("started"), "turns": turns,
            "scenario": prompts.scenario_id(s.get("scenario")),
            "topic": prompts.custom_topic(s),
            "character": char["short"], "lang": char["lang"],
            "level": prompts.level_id(s.get("level")),
            "errors": sum(1 for c in d.get("corrections", []) if c.get("status") == "error"),
            "has_review": bool(d.get("review")),
        })
    return out


@app.get("/api/sessions/{sid}")
async def get_session(sid: str, request: Request):
    path = session_path(sid, learner_of(request))
    if not path.exists():
        raise HTTPException(404)
    return json.loads(path.read_text(encoding="utf-8"))


@app.post("/api/review")
async def review(req: dict, request: Request):
    path = session_path(req.get("id"), learner_of(request))
    if not path.exists():
        raise HTTPException(404, "Session not found")
    data = json.loads(path.read_text(encoding="utf-8"))
    settings = data.get("settings") or {}
    char = characters.get(settings.get("character"))
    partner = char["short"]
    lines = []
    for m in data.get("history", []):
        who = "Learner" if m.get("role") == "user" else partner
        lines.append(f"{who}: {m.get('content', '')}")
    flagged = [c for c in data.get("corrections", []) if c.get("status") in ("error", "natural")]
    corr = "\n".join(f"- [{c['status']}] said «{c.get('original', '')}» → «{c.get('corrected', '')}» ({c.get('explanation', '')})"
                     for c in flagged) or "(none)"
    transcript = "\n".join(lines)[-12000:]
    user = f"CONVERSATION:\n{transcript}\n\nFLAGGED CORRECTIONS:\n{corr}"
    # explanations in the language you chose now (older sessions didn't save one)
    native = req.get("native") or settings.get("native")
    system = prompts.REVIEW_SYSTEM.format(**helper_vars({**settings, "native": native}, char), partner=partner)
    try:
        result = await llm_json(system, user, prompts.REVIEW_SCHEMA, max_tokens=1500, what="review")
    except ModelRestarting:
        raise HTTPException(503, MODEL_RESTARTING)
    except Exception as e:
        raise HTTPException(502, str(e) or type(e).__name__)
    data["review"] = result
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return result


# ── Memory: each character remembers you between conversations ────────────

memory_lock = asyncio.Lock()
# How much a character can remember grows with the model's context window.
_BIG = LM["context_length"] >= 16384
MEM_CAPS = {"about_student": 40 if _BIG else 15, "told_student": 30 if _BIG else 12,
            "follow_ups": 6, "episodes": 40}
MEM_TRANSCRIPT_CHARS = min(40000, int(LM["context_length"] * 4 * 0.45))


def memory_path(cid: str, lid: str = companion.MAIN) -> Path:
    if cid not in characters.CHARACTERS:
        raise HTTPException(404, "unknown character")
    return learner_dirs(lid)[1] / f"{cid}.json"


def load_memory(cid: str | None, lid: str = companion.MAIN) -> dict:
    p = memory_path(cid if cid in characters.CHARACTERS else characters.DEFAULT_CHARACTER, lid)
    if p.exists():
        try:
            m = json.loads(p.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return {"conversations": 0}
        if "episodes" not in m and m.get("last_conversation"):  # memories from before the diary
            m["episodes"] = [{"id": "", "date": (m.get("last_talk") or "")[:10],
                              "summary": m["last_conversation"]}]
        return m
    return {"conversations": 0}


def _needs_memory(d: dict) -> bool:
    s = d.get("settings") or {}
    hist = d.get("history") or []
    return (not prompts.is_roleplay(s.get("scenario"))
            and sum(1 for m in hist if m.get("role") == "user") >= 2
            and len(hist) > d.get("memorized_len", 0))


async def remember_session(path: Path, lid: str = companion.MAIN) -> str | None:
    """Fold one of a learner's conversations into its character's memory of them.
    Returns the character id."""
    d = json.loads(path.read_text(encoding="utf-8"))
    if not _needs_memory(d):
        return None
    cid = (d.get("settings") or {}).get("character") or characters.DEFAULT_CHARACTER
    if cid not in characters.CHARACTERS:
        return None
    char = characters.CHARACTERS[cid]
    L = characters.pack(char)
    hist = d["history"]
    mem = load_memory(cid, lid)
    current = {k: mem.get(k) for k in prompts.MEMORY_SCHEMA["required"] if mem.get(k)}
    lines = [f"{L.T['student'] if m['role'] == 'user' else char['short']}: {m['content']}" for m in hist]
    transcript = "\n".join(lines)[-MEM_TRANSCRIPT_CHARS:]
    user = (f"{L.T['mem_current']}:\n{json.dumps(current, ensure_ascii=False, indent=1) if current else L.T['mem_empty']}"
            f"\n\n{L.T['mem_new']}:\n{transcript}")
    system = L.MEMORY_SYSTEM.format(name=char["name"], short=char["short"],
                                          max_facts=MEM_CAPS["about_student"], max_told=MEM_CAPS["told_student"])
    t = time.time()
    new = await llm_json(system, user, prompts.MEMORY_SCHEMA, max_tokens=3000, what="memory")
    for k in ("about_student", "told_student", "follow_ups"):
        new[k] = new.get(k, [])[:MEM_CAPS[k]]
    first_time = d.get("memorized_len", 0) == 0
    mem.update(new)
    mem["conversations"] = mem.get("conversations", 0) + (1 if first_time else 0)
    mem["last_talk"] = d.get("updated") or datetime.now().isoformat(timespec="seconds")
    # diary: one line per conversation (re-remembering a session replaces its line)
    episodes = [e for e in mem.get("episodes", []) if e.get("id") != path.stem]
    episodes.append({"id": path.stem, "date": mem["last_talk"][:10], "summary": new.get("last_conversation", "")})
    mem["episodes"] = episodes[-MEM_CAPS["episodes"]:]
    memory_path(cid, lid).write_text(json.dumps(mem, ensure_ascii=False, indent=2), encoding="utf-8")
    # re-read: the conversation may have been saved again meanwhile
    latest = json.loads(path.read_text(encoding="utf-8"))
    latest["memorized_len"] = len(hist)
    path.write_text(json.dumps(latest, ensure_ascii=False, indent=2), encoding="utf-8")
    log("MEM", f"{char['short']} remembered {path.stem} ({time.time() - t:.1f}s)")
    return cid


async def sync_memories(lid: str = companion.MAIN, only: str | None = None,
                        skip: str | None = None) -> list[str]:
    """Remember every one of a learner's conversations not yet folded into memory
    (oldest first)."""
    if status["llm"] != "ready":
        return []
    done = []
    async with memory_lock:
        for p in sorted(learner_dirs(lid)[0].glob("*.json")):
            if p.stem == skip:
                continue
            try:
                d = json.loads(p.read_text(encoding="utf-8"))
                cid = (d.get("settings") or {}).get("character") or characters.DEFAULT_CHARACTER
                if only and cid != only:
                    continue
                if _needs_memory(d) and (r := await remember_session(p, lid)):
                    done.append(r)
            except ModelRestarting:
                log("MEM", f"{p.stem}: the model is restarting; will try again later")
                break
            except Exception as e:
                log("MEM", f"{p.stem}: {e!r}")
    return done


def memory_summary(cid: str, lid: str = companion.MAIN) -> dict:
    m = load_memory(cid, lid)
    return {"conversations": m.get("conversations", 0), "student_name": m.get("student_name", ""),
            "last_talk": m.get("last_talk", "")}


@app.get("/api/characters")
async def list_characters(request: Request):
    lid = learner_of(request)
    return [{**c, "memory": memory_summary(c["id"], lid)} for c in characters.public_list()]


@app.post("/api/memory/sync")
async def memory_sync(req: dict, request: Request):
    """Called when you pick someone to talk to, and after a session: catches up on
    any finished conversations. `skip` = the conversation still in progress."""
    only = req.get("character") or None
    if only and only not in characters.CHARACTERS:
        raise HTTPException(404)
    done = await sync_memories(learner_of(request), only, req.get("skip"))
    return {"updated": done}


@app.get("/api/memory/{cid}")
async def get_memory(cid: str, request: Request):
    lid = learner_of(request)
    memory_path(cid, lid)
    return load_memory(cid, lid)


@app.delete("/api/memory/{cid}")
async def forget(cid: str, request: Request):
    p = memory_path(cid, learner_of(request))
    if p.exists():
        p.replace(p.with_suffix(".forgotten.json"))  # kept as a backup, never read
    return {"ok": True}


@app.on_event("startup")
async def _catch_up():
    async def later():
        while status["llm"] == "starting":
            await asyncio.sleep(2)
        for lid in all_learners():
            await sync_memories(lid)
    asyncio.create_task(later())


# ── Main ──────────────────────────────────────────────────────────────────────

def find_app_browser() -> str | None:
    """A Chromium browser (Edge, Chrome, Chromium, Brave), which can open a page as a
    standalone app window."""
    if sys.platform == "win32":
        roots = [os.environ.get(k) for k in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA")]
        rels = [r"Microsoft\Edge\Application\msedge.exe", r"Google\Chrome\Application\chrome.exe",
                r"BraveSoftware\Brave-Browser\Application\brave.exe"]
        for rel in rels:
            for root in roots:
                if root and (p := Path(root) / rel).exists():
                    return str(p)
        return None
    if sys.platform == "darwin":
        apps = [("Google Chrome", "Google Chrome"), ("Microsoft Edge", "Microsoft Edge"),
                ("Chromium", "Chromium"), ("Brave Browser", "Brave Browser")]
        for root in (Path("/Applications"), Path.home() / "Applications"):
            for app, exe in apps:
                if (p := root / f"{app}.app" / "Contents" / "MacOS" / exe).exists():
                    return str(p)
        return None
    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser",
                 "microsoft-edge", "microsoft-edge-stable", "brave-browser"):
        if found := shutil.which(name):
            return found
    return None


def open_ui(url: str):
    if os.environ.get("ELENA_NO_BROWSER"):
        return
    exe = find_app_browser() if CFG.get("app_window", True) else None
    if exe:
        try:
            # maximized: a fixed size can be too small with Windows display scaling
            subprocess.Popen([exe, f"--app={url}", "--start-maximized"])
            return
        except OSError:
            pass
    webbrowser.open(url)


def running_status(port: int) -> dict | None:
    """The /api/status of one of our servers already on this port, if any."""
    import urllib.request
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/status", timeout=1.5) as r:
            st = json.loads(r.read())
            return st if isinstance(st, dict) and "llm" in st else None
    except Exception:
        return None


def pid_on_port(port: int) -> int | None:
    if sys.platform != "win32":
        try:
            out = subprocess.run(["lsof", "-nP", f"-iTCP:{port}", "-sTCP:LISTEN", "-t"],
                                 capture_output=True, text=True, timeout=10).stdout
            return int(out.split()[0]) if out.split() else None
        except Exception:
            return None
    try:
        out = subprocess.run(["netstat", "-ano", "-p", "TCP"], capture_output=True, text=True,
                             creationflags=subprocess.CREATE_NO_WINDOW, timeout=10).stdout
    except Exception:
        return None
    for line in out.splitlines():
        parts = line.split()
        if len(parts) >= 5 and parts[1].endswith(f":{port}") and parts[3] == "LISTENING":
            return int(parts[4])
    return None


def kill_pid(pid: int):
    if sys.platform == "win32":
        subprocess.run(["taskkill", "/PID", str(pid), "/F"], capture_output=True,
                       creationflags=subprocess.CREATE_NO_WINDOW)
    else:
        import signal
        try:
            os.kill(pid, signal.SIGTERM)
        except OSError:
            pass


def stop_old_server(port: int) -> bool:
    """Ask an outdated server of ours to quit (ones from before /api/shutdown get closed)."""
    import urllib.request
    try:
        urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{port}/api/shutdown",
                                                      data=b"{}", method="POST"), timeout=3)
    except Exception:
        pid = pid_on_port(port)  # it answered /api/status like ours, so this is our old server
        if pid and pid != os.getpid():
            kill_pid(pid)
    for _ in range(30):
        if running_status(port) is None:
            return True
        time.sleep(0.3)
    return False


def main():
    url = f"http://127.0.0.1:{CFG['port']}"
    old = running_status(CFG["port"])
    if old is not None:
        if old.get("version") == CODE_VERSION:
            print(f"\n  Already running at {url}\n")
            open_ui(url)
            return
        print("\n  An older version is running: closing it and starting the new one…")
        if not stop_old_server(CFG["port"]):
            print("  Couldn't close it. Close the other window and launch again.")
            time.sleep(8)
            return
    threading.Thread(target=start_llm, daemon=True).start()
    threading.Thread(target=start_stt, daemon=True).start()
    threading.Thread(target=watchdog, daemon=True).start()
    print(f"\n  Kindred {VERSION}, running at {url}\n  (Close this window or press Ctrl+C to quit)\n")
    if CFG.get("open_browser"):
        threading.Timer(1.5, lambda: open_ui(url)).start()
    asyncio.run(serve())


async def serve():
    """This computer's own server, plus the phone companion if it's turned on."""
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=CFG["port"], log_level="warning"))
    if companion.load()["enabled"]:
        if companion.available():
            await start_phone()
        else:
            print("  The phone companion needs a newer setup: run the installer again.")
    try:
        await server.serve()
    finally:
        await stop_phone()


if __name__ == "__main__":
    main()
