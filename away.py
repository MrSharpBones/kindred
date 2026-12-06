"""Using Kindred away from home, through Tailscale, and keeping the computer awake.

Tailscale is a free app that joins your own devices into a private network (a
"tailnet") over the internet. Traffic goes directly between your devices, encrypted
end to end; Tailscale's servers only help them find each other. With Tailscale on the
computer and the phone, signed in to the same account, the phone reaches the phone
companion from anywhere, without opening anything on the router and without a relay
server of Kindred's.

Kindred doesn't install or configure Tailscale by itself: the "Away from home" part of
the phone panel checks each step (installed, signed in, reachable) and offers a button
for the next one. Everything here only runs when asked from the computer itself.

Also here: keeping the computer from going to sleep while the phone companion is on,
since a sleeping computer can't answer the phone.
"""

import ipaddress
import json
import os
import shutil
import subprocess
import sys
import threading
import time
import webbrowser
from pathlib import Path

DOWNLOAD = {
    "win32": "https://tailscale.com/download/windows",
    "darwin": "https://tailscale.com/download/mac",
}
LINUX_INSTALL = "curl -fsSL https://tailscale.com/install.sh | sh"
LINUX_SIGN_IN = "sudo tailscale up"
HTTPS_HELP = "https://tailscale.com/kb/1153/enabling-https"
ADMIN_DNS = "https://login.tailscale.com/admin/dns"

# Addresses Tailscale gives devices: a request from these came over the tailnet.
TAILNET = (ipaddress.ip_network("100.64.0.0/10"), ipaddress.ip_network("fd7a:115c:a1e0::/48"))

# Windows opens a console window for each command unless told not to.
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def is_tailnet(host: str | None) -> bool:
    try:
        addr = ipaddress.ip_address(host or "")
    except ValueError:
        return False
    return any(addr in net for net in TAILNET)


# ── Finding Tailscale and reading its state ────────────────────────────────────

def find_cli() -> str | None:
    """The tailscale command, wherever this system's installer put it."""
    found = shutil.which("tailscale")
    if found:
        return found
    if sys.platform == "win32":
        for base in (os.environ.get("ProgramFiles"), os.environ.get("ProgramFiles(x86)"), r"C:\Program Files"):
            if base and (Path(base) / "Tailscale" / "tailscale.exe").exists():
                return str(Path(base) / "Tailscale" / "tailscale.exe")
    elif sys.platform == "darwin":
        for path in ("/Applications/Tailscale.app/Contents/MacOS/Tailscale",
                     "/usr/local/bin/tailscale", "/opt/homebrew/bin/tailscale"):
            if Path(path).exists():
                return path
    return None


def run_cli(cli: str, *args: str, timeout: float = 6) -> subprocess.CompletedProcess:
    return subprocess.run([cli, *args], capture_output=True, text=True, timeout=timeout,
                          creationflags=NO_WINDOW)


def read_status(raw: str) -> dict:
    """The parts of `tailscale status --json` Kindred needs, from its text.

    BackendState is Running once signed in and connected; NeedsLogin, NeedsMachineAuth,
    Stopped (turned off in the app) and Starting are the others.
    """
    try:
        data = json.loads(raw)
    except ValueError:
        return {"state": "", "ips": [], "dns": "", "magic_dns": False, "cert_domains": [], "auth_url": ""}
    me = data.get("Self") or {}
    ips = [ip for ip in (me.get("TailscaleIPs") or []) if isinstance(ip, str)]
    ips.sort(key=lambda ip: ":" in ip)  # IPv4 first: easier to type, works everywhere
    tailnet = data.get("CurrentTailnet") or {}
    return {
        "state": data.get("BackendState") or "",
        "ips": ips,
        "dns": (me.get("DNSName") or "").rstrip("."),
        "magic_dns": bool(tailnet.get("MagicDNSEnabled", data.get("MagicDNSSuffix"))),
        "tailnet": tailnet.get("Name") or "",
        "cert_domains": [d for d in (data.get("CertDomains") or []) if isinstance(d, str)],
        "auth_url": data.get("AuthURL") or "",
    }


def status() -> dict:
    """Installed? Signed in? This computer's tailnet addresses."""
    cli = find_cli()
    if not cli:
        return {"installed": False, "running": False, "state": ""}
    try:
        result = run_cli(cli, "status", "--json")
        info = read_status(result.stdout)
    except (OSError, subprocess.SubprocessError):
        info = read_status("")
    info["installed"] = True
    info["cli"] = cli
    info["running"] = info["state"] == "Running" and bool(info["ips"])
    return info


def address(info: dict) -> str:
    """How a phone on the tailnet reaches this computer: the MagicDNS name if the tailnet
    has MagicDNS (it keeps working if the address ever changes), else the 100.x address."""
    if not info.get("running"):
        return ""
    if info.get("magic_dns") and info.get("dns"):
        return info["dns"]
    return info["ips"][0] if info.get("ips") else ""


# ── Is it reachable through Windows Firewall? ──────────────────────────────────

_firewall_cache: dict = {"at": 0.0, "value": None}

FIREWALL_RULE = "Kindred phone companion (Tailscale)"


def _powershell(script: str, timeout: float = 15) -> str:
    result = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
                            capture_output=True, text=True, timeout=timeout, creationflags=NO_WINDOW)
    return result.stdout.strip()


def own_program() -> str:
    """The program file this process runs from, as Windows Firewall names it.

    Not sys.executable: in a virtual environment, or with Python from the Microsoft
    Store, that's a small launcher, and the firewall's rule is for the real python.exe.
    """
    try:
        import ctypes
        from ctypes import wintypes
        kernel = ctypes.windll.kernel32
        kernel.GetCurrentProcess.restype = wintypes.HANDLE
        kernel.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR,
                                                      ctypes.POINTER(wintypes.DWORD)]
        buf = ctypes.create_unicode_buffer(32768)
        size = wintypes.DWORD(len(buf))
        if kernel.QueryFullProcessImageNameW(kernel.GetCurrentProcess(), 0, buf, ctypes.byref(size)):
            return buf.value
    except (AttributeError, OSError, ValueError, TypeError, ImportError):
        pass
    except Exception:  # noqa: BLE001 - ctypes.ArgumentError and the like: fall back
        pass
    return sys.executable


def windows_firewall(port: int) -> dict:
    """How Windows treats the Tailscale network, and whether Kindred may answer on it.

    Windows files each network under a profile (Private or Public). Python's firewall
    permission is often for Private networks only, and Windows may file Tailscale under
    Public. Returns {"category": "Private"|"Public"|..., "allowed": True|False|None}
    (None: couldn't tell). Cached for a minute: these commands take a few seconds.
    """
    if sys.platform != "win32":
        return {"category": "", "allowed": None}
    now = time.monotonic()
    if _firewall_cache["value"] is not None and now - _firewall_cache["at"] < 60:
        return _firewall_cache["value"]
    program = own_program().replace("'", "''")
    script = f"""
$ErrorActionPreference = 'SilentlyContinue'
$cat = (Get-NetConnectionProfile -InterfaceAlias 'Tailscale').NetworkCategory
$ours = [bool](Get-NetFirewallRule -DisplayName '{FIREWALL_RULE}' | Where-Object {{ $_.Enabled -eq 'True' }})
$rules = Get-NetFirewallApplicationFilter |
  Where-Object {{ [Environment]::ExpandEnvironmentVariables($_.Program) -eq '{program}' }} | Get-NetFirewallRule |
  Where-Object {{ $_.Enabled -eq 'True' -and $_.Direction -eq 'Inbound' }} |
  ForEach-Object {{ @{{ action = "$($_.Action)"; profile = "$($_.Profile)" }} }}
@{{ category = "$cat"; ours = $ours; rules = @($rules) }} | ConvertTo-Json -Depth 3 -Compress
"""
    try:
        value = read_firewall(_powershell(script))
    except (OSError, subprocess.SubprocessError):
        value = {"category": "", "allowed": None}
    _firewall_cache.update(at=now, value=value)
    return value


def read_firewall(raw: str) -> dict:
    """Decides from the PowerShell answer whether Kindred is let through on Tailscale."""
    try:
        data = json.loads(raw or "{}")
    except ValueError:
        return {"category": "", "allowed": None}
    category = data.get("category") or ""
    if data.get("ours"):
        return {"category": category, "allowed": True}
    if not category:
        return {"category": "", "allowed": None}
    rules = data.get("rules") or []
    if isinstance(rules, dict):
        rules = [rules]
    profile_name = {"Private": "Private", "Public": "Public", "DomainAuthenticated": "Domain"}.get(category, category)

    def covers(rule):
        profiles = rule.get("profile") or ""
        return profiles in ("Any", "") or profile_name in profiles

    if any(r.get("action") == "Block" and covers(r) for r in rules):
        return {"category": category, "allowed": False}
    if any(r.get("action") == "Allow" and covers(r) for r in rules):
        return {"category": category, "allowed": True}
    return {"category": category, "allowed": False if rules else None}


def allow_through_firewall(port: int) -> None:
    """Adds one Windows Firewall rule: Kindred's phone port, only from Tailscale addresses.

    Windows asks the person to confirm (administrator permission); nothing changes
    if they say no.
    """
    rule = (f'netsh advfirewall firewall add rule name="{FIREWALL_RULE}" dir=in action=allow '
            f'protocol=TCP localport={port} remoteip=100.64.0.0/10 profile=any')
    _firewall_cache.update(at=0.0, value=None)
    subprocess.Popen(["powershell", "-NoProfile", "-Command",
                      f"Start-Process cmd -Verb RunAs -WindowStyle Hidden -ArgumentList '/c {rule}'"],
                     creationflags=NO_WINDOW)


# ── The buttons: install, sign in ──────────────────────────────────────────────

def install() -> dict:
    """Starts installing Tailscale, or says how. Returns what the panel should show."""
    if sys.platform == "win32":
        winget = shutil.which("winget")
        if winget:
            # In its own window, so the person sees the progress and Windows' prompt.
            subprocess.Popen([winget, "install", "--id", "Tailscale.Tailscale", "--exact",
                              "--accept-source-agreements", "--accept-package-agreements"],
                             creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0))
            return {"started": "winget"}
        webbrowser.open(DOWNLOAD["win32"])
        return {"opened": DOWNLOAD["win32"]}
    if sys.platform == "darwin":
        webbrowser.open(DOWNLOAD["darwin"])
        return {"opened": DOWNLOAD["darwin"]}
    return {"command": LINUX_INSTALL}


def sign_in() -> dict:
    """Opens Tailscale's sign-in page for this computer.

    If Tailscale already has a sign-in link waiting, that's opened. Otherwise
    `tailscale login` makes one (it prints it, then waits for the sign-in to finish).
    On Linux, signing in needs administrator rights, so the panel shows the command.
    """
    info = status()
    if not info.get("installed"):
        return {"error": "not_installed"}
    if info.get("auth_url"):
        webbrowser.open(info["auth_url"])
        return {"opened": info["auth_url"]}
    if sys.platform.startswith("linux"):
        return {"command": LINUX_SIGN_IN}
    try:
        proc = subprocess.Popen([info["cli"], "login"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                text=True, creationflags=NO_WINDOW)
    except OSError:
        return {"error": "failed"}
    found = {}

    def watch():
        for line in proc.stdout:  # "To authenticate, visit:\n\n\thttps://login.tailscale.com/a/…"
            for word in line.split():
                if word.startswith("https://"):
                    found["url"] = word
                    webbrowser.open(word)
                    return

    reader = threading.Thread(target=watch, daemon=True)
    reader.start()
    reader.join(15)
    if found.get("url"):
        return {"opened": found["url"]}
    return {"error": "no_link"}  # the panel suggests opening the Tailscale app instead


# ── A trusted certificate for the tailnet name (optional) ──────────────────────

def ts_cert_paths(folder: Path) -> tuple[Path, Path]:
    return folder / "ts-cert.pem", folder / "ts-key.pem"


def fetch_cert(info: dict, folder: Path) -> str:
    """Asks Tailscale for a publicly trusted certificate for this computer's ts.net name.

    Only possible when HTTPS certificates are turned on for the tailnet (Tailscale's
    admin console, DNS page). Returns "" on success, or why not: "no_https" (not turned
    on), "failed". Tailscale keeps and renews the certificate; asking again is cheap.
    """
    name = info.get("dns") or ""
    if not info.get("running") or not name or name not in info.get("cert_domains", []):
        return "no_https"
    cert, key = ts_cert_paths(folder)
    folder.mkdir(exist_ok=True)
    try:
        result = run_cli(info["cli"], "cert", "--cert-file", str(cert), "--key-file", str(key), name, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return "failed"
    if result.returncode != 0 or not cert.exists() or not key.exists():
        return "failed"
    return ""


# ── Keeping the computer awake ─────────────────────────────────────────────────

class Awake:
    """Stops the computer going to sleep while held; the screen may still turn off.

    Windows: SetThreadExecutionState from a thread that lives as long as the hold.
    Mac: caffeinate. Linux: systemd-inhibit, if the system has it. Both watch Kindred's
    process, so the hold ends with Kindred even if it's closed abruptly.
    """

    def __init__(self):
        self.proc = None
        self.thread = None
        self.release = None
        self.method = ""

    @property
    def held(self) -> bool:
        return bool(self.method)

    @staticmethod
    def supported() -> bool:
        if sys.platform in ("win32", "darwin"):
            return sys.platform == "win32" or bool(shutil.which("caffeinate"))
        return bool(shutil.which("systemd-inhibit"))

    def hold(self):
        if self.held:
            return
        if sys.platform == "win32":
            self.release = threading.Event()
            started = threading.Event()

            def keep():
                import ctypes
                ES_CONTINUOUS, ES_SYSTEM_REQUIRED = 0x80000000, 0x00000001
                kernel = ctypes.windll.kernel32
                kernel.SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED)
                started.set()
                self.release.wait()
                kernel.SetThreadExecutionState(ES_CONTINUOUS)

            self.thread = threading.Thread(target=keep, name="kindred-awake", daemon=True)
            self.thread.start()
            started.wait(2)
            self.method = "windows"
            return
        pid = str(os.getpid())
        if sys.platform == "darwin" and shutil.which("caffeinate"):
            cmd, method = ["caffeinate", "-i", "-w", pid], "caffeinate"
        elif shutil.which("systemd-inhibit"):
            cmd = ["systemd-inhibit", "--what=sleep:idle", "--who=Kindred", "--mode=block",
                   "--why=The phone companion is on", "sh", "-c",
                   f"while kill -0 {pid} 2>/dev/null; do sleep 20; done"]
            method = "systemd-inhibit"
        else:
            return
        try:
            self.proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            self.method = method
        except OSError:
            self.proc = None

    def let_go(self):
        if self.release:
            self.release.set()
            self.release = None
            self.thread = None
        if self.proc:
            try:
                self.proc.terminate()
            except OSError:
                pass
            self.proc = None
        self.method = ""
