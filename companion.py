"""The companion app: use Kindred from a phone on the same Wi-Fi.

It's off until it's turned on from the computer. Then a second, secure (https) server
listens on the home network, and a phone joins by scanning a QR code that holds a
secret pairing link. Phones without it only get a page saying how to pair, so other
people on the same network can't see your conversations.

Browsers only let a page use the microphone over https (unless it's on the same
computer), so Kindred makes its own certificate. Phones warn about it once, because
no public authority vouches for a computer at home; the page explains that.

The Android app needs no warning: the QR code also carries the fingerprint of the
certificate's key ("key pin"), and the app trusts exactly that key. The key is kept
when the certificate is remade (for a new address), so the pin stays valid. While the
companion is on, it's also announced on the home network (mDNS, as _kindred._tcp), so
the app finds the computer without an address being typed. The announcement holds no
secret: a phone still has to pair.

Other learners: the person whose computer it is pairs with the main secret, and can add
other people (a brother, a partner), each with a secret of their own. The server keeps
each learner's conversations and memories apart, by the secret their phone sends.

Settings, the certificate and its key are kept in companion/, next to server.py.
"""

import datetime
import ipaddress
import json
import secrets
import socket
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DIR = ROOT / "companion"
SETTINGS = DIR / "settings.json"
CERT = DIR / "cert.pem"
KEY = DIR / "key.pem"
COOKIE = "kindred_phone"
MAIN = "main"  # the learner whose computer it is (this computer, and phones with the main secret)


SERVICE = "_kindred._tcp.local."
PROTOCOL = 1  # what the app and this server agree on; raised on incompatible changes


def available() -> bool:
    """Whether the packages it needs are installed (an older install may lack them)."""
    try:
        import cryptography  # noqa: F401
        import segno  # noqa: F401
    except ImportError:
        return False
    return True


def load() -> dict:
    try:
        data = json.loads(SETTINGS.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        data = {}
    changed = False
    if not isinstance(data.get("token"), str) or len(data["token"]) < 20:
        data["token"] = secrets.token_urlsafe(24)
        data.setdefault("enabled", False)
        changed = True
    # Tells this computer apart from another Kindred on the same network. Not a secret.
    if not isinstance(data.get("id"), str) or len(data["id"]) < 8:
        data["id"] = secrets.token_hex(6)
        changed = True
    if changed:
        save(data)
    learners = {lid: {"name": str(l.get("name", ""))[:40], "token": l["token"]}
                for lid, l in (data.get("learners") or {}).items()
                if isinstance(l, dict) and isinstance(l.get("token"), str) and len(l["token"]) >= 20}
    return {"enabled": bool(data.get("enabled")), "token": data["token"], "id": data["id"],
            # Other people who use Kindred from their own phone: id -> {name, token}.
            "learners": learners,
            # Keep the computer awake while the companion is on (on unless turned off).
            "keep_awake": data.get("keep_awake", True) is not False,
            # Serve a trusted Tailscale certificate on the ts.net name (off unless turned on).
            "ts_cert": data.get("ts_cert") is True}


def set_option(name: str, value: bool) -> dict:
    """keep_awake or ts_cert, from the phone panel."""
    if name not in ("keep_awake", "ts_cert"):
        raise ValueError(name)
    data = json.loads(SETTINGS.read_text(encoding="utf-8")) if SETTINGS.exists() else {}
    data[name] = bool(value)
    save(data)
    return load()


def computer_name() -> str:
    """The name the app shows for this computer, like "Kindred on DESKTOP-4F2"."""
    return (socket.gethostname() or "this computer").split(".")[0][:40]


def save(data: dict):
    DIR.mkdir(exist_ok=True)
    SETTINGS.write_text(json.dumps(data, indent=2), encoding="utf-8")


def set_enabled(on: bool) -> dict:
    data = load()
    data["enabled"] = bool(on)
    save(data)
    return data


def new_token() -> dict:
    """Disconnects every paired phone, other learners' too: they need to scan new codes."""
    data = load()
    data["token"] = secrets.token_urlsafe(24)
    for learner in data["learners"].values():
        learner["token"] = secrets.token_urlsafe(24)
    save(data)
    return data


def learner_for(value: str | None) -> str | None:
    """Which learner a pairing secret belongs to: MAIN, another learner's id, or None."""
    if not value:
        return None
    data, value = load(), str(value)
    if secrets.compare_digest(value, data["token"]):
        return MAIN
    for lid, learner in data["learners"].items():
        if secrets.compare_digest(value, learner["token"]):
            return lid
    return None


def token_ok(value: str | None) -> bool:
    return learner_for(value) is not None


def learner_token(lid: str) -> str | None:
    data = load()
    if lid == MAIN:
        return data["token"]
    learner = data["learners"].get(lid)
    return learner and learner["token"]


def add_learner(name: str) -> str:
    """Someone else who'll use Kindred from their own phone. Returns their id."""
    data = load()
    lid = "l" + secrets.token_hex(4)
    data["learners"][lid] = {"name": " ".join(str(name).split())[:40], "token": secrets.token_urlsafe(24)}
    save(data)
    return lid


def remove_learner(lid: str) -> bool:
    """Disconnects that learner's phone (their data is dealt with by the server)."""
    data = load()
    if data["learners"].pop(lid, None) is None:
        return False
    save(data)
    return True


def lan_ip() -> str | None:
    """This computer's address on the home network, or None if it isn't on one.

    Connecting a UDP socket sends nothing; it only asks the system which network
    it would use to reach the internet, and so which address the phone can use.
    """
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(("192.0.2.1", 9))  # a reserved documentation address
            ip = s.getsockname()[0]
        except OSError:
            return None
    return None if ip.startswith(("127.", "0.")) else ip


def ensure_cert(ip: str | None) -> tuple[Path, Path]:
    """A self-signed certificate for this computer, made once and reused.

    It's made again if the computer's address changed or it's close to expiring,
    but with the same key, so the app's key pin stays valid.
    """
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.x509.oid import NameOID

    now = datetime.datetime.now(datetime.timezone.utc)
    wanted = {ipaddress.ip_address("127.0.0.1")} | ({ipaddress.ip_address(ip)} if ip else set())
    if CERT.exists() and KEY.exists():
        try:
            cert = x509.load_pem_x509_certificate(CERT.read_bytes())
            san = cert.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
            have = set(san.get_values_for_type(x509.IPAddress))
            if wanted <= have and cert.not_valid_after_utc - now > datetime.timedelta(days=30):
                return CERT, KEY
        except (ValueError, x509.ExtensionNotFound):
            pass  # unreadable: make a new one

    key = None
    if KEY.exists():
        try:
            key = serialization.load_pem_private_key(KEY.read_bytes(), password=None)
        except (ValueError, TypeError):
            key = None  # unreadable: make a new one (paired apps must scan again)
    if not isinstance(key, ec.EllipticCurvePrivateKey):
        key = ec.generate_private_key(ec.SECP256R1())
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "Kindred on this computer")])
    cert = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - datetime.timedelta(days=1))
        .not_valid_after(now + datetime.timedelta(days=825))
        .add_extension(x509.SubjectAlternativeName(
            [x509.DNSName("localhost")] + [x509.IPAddress(a) for a in sorted(wanted, key=str)]),
            critical=False)
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .add_extension(x509.ExtendedKeyUsage([x509.oid.ExtendedKeyUsageOID.SERVER_AUTH]), critical=False)
        .sign(key, hashes.SHA256())
    )
    DIR.mkdir(exist_ok=True)
    KEY.write_bytes(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                      serialization.NoEncryption()))
    CERT.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    return CERT, KEY


def key_pin() -> str:
    """Lowercase hex SHA-256 of the certificate's public key (its SubjectPublicKeyInfo).

    This is what the app compares with the key it's shown, the same hash Android
    computes from Certificate.getPublicKey().getEncoded().
    """
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization

    cert = x509.load_pem_x509_certificate(CERT.read_bytes())
    spki = cert.public_key().public_bytes(serialization.Encoding.DER,
                                          serialization.PublicFormat.SubjectPublicKeyInfo)
    digest = hashes.Hash(hashes.SHA256())
    digest.update(spki)
    return digest.finalize().hex()


def pair_url(ip: str, port: int, alt: str = "", token: str | None = None) -> str:
    """The address the QR code holds. A phone's camera opens it in the browser (which
    ignores the rest); the app also reads the key pin, this computer's id, and alt: its
    Tailscale address, tried when the home address can't be reached."""
    settings = load()
    url = f"https://{ip}:{port}/?pair={token or settings['token']}&kp={key_pin()}&id={settings['id']}"
    return url + (f"&alt={alt}" if alt else "")


class Announcer:
    """Announces the companion on the home network over mDNS while it's on.

    Optional: without the zeroconf package, or on a network that drops multicast,
    the app finds the computer from the address in the QR code instead.
    """

    def __init__(self):
        self.zc = None
        self.info = None
        self.ip = None

    async def start(self, ip: str | None, port: int):
        if not ip or ip == self.ip:
            return
        await self.stop()
        try:
            from zeroconf import IPVersion
            from zeroconf.asyncio import AsyncServiceInfo, AsyncZeroconf
        except ImportError:
            return
        settings = load()
        name = f"Kindred on {computer_name()}"
        host = f"kindred-{settings['id']}.local."
        info = AsyncServiceInfo(
            SERVICE, f"{name}.{SERVICE}", port=port, server=host, parsed_addresses=[ip],
            properties={"v": str(PROTOCOL), "id": settings["id"], "kp": key_pin()[:16]})
        try:
            # Only on the home network's interface: not on VPN or virtual-machine adapters.
            zc = AsyncZeroconf(interfaces=[ip], ip_version=IPVersion.V4Only)
            await zc.async_register_service(info, allow_name_change=True)
        except Exception as e:  # noqa: BLE001 - announcing is optional
            print(f"  Couldn't announce Kindred on the network ({e}); the QR code still works.")
            return
        self.zc, self.info, self.ip = zc, info, ip

    async def stop(self):
        zc, info = self.zc, self.info
        self.zc = self.info = self.ip = None
        if zc:
            try:
                if info:
                    await zc.async_unregister_service(info)
                await zc.async_close()
            except Exception:  # noqa: BLE001
                pass


def qr_svg(text: str) -> str:
    import segno
    # No fixed size (omitsize gives a viewBox instead), so the page can scale it
    # without cutting off its edges. A 4-module quiet zone is what scanners expect.
    return segno.make(text, error="m").svg_inline(omitsize=True, border=4, dark="#000000", light="#ffffff")


# Shown to a phone that reaches Kindred without having paired.
PAIR_PAGE = """<!DOCTYPE html>
<html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Kindred</title>
<style>
body { font: 17px/1.5 system-ui, sans-serif; background: #f7f3ec; color: #2b2118; margin: 0; padding: 28px 22px; }
main { max-width: 440px; margin: 0 auto; }
h1 { font: 600 26px Georgia, serif; margin: 0 0 18px; }
p { margin: 0 0 18px; }
p[lang] { color: #6b5a4a; font-size: 15px; }
</style></head><body><main>
<h1>Kindred</h1>
<p>To use Kindred on this phone, open Kindred on your computer, choose
<b>Use on your phone</b>, and scan the code with this phone's camera.</p>
<p lang="es">Para usar Kindred en este teléfono, abre Kindred en tu computadora, elige
<b>Usar en tu teléfono</b> y escanea el código con la cámara.</p>
<p lang="fr">Pour utiliser Kindred sur ce téléphone, ouvre Kindred sur ton ordinateur,
choisis <b>Utiliser sur ton téléphone</b> et scanne le code avec l'appareil photo.</p>
</main></body></html>"""
