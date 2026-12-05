"""The companion app: use Kindred from a phone on the same Wi-Fi.

It's off until it's turned on from the computer. Then a second, secure (https) server
listens on the home network, and a phone joins by scanning a QR code that holds a
secret pairing link. Phones without it only get a page saying how to pair, so other
people on the same network can't see your conversations.

Browsers only let a page use the microphone over https (unless it's on the same
computer), so Kindred makes its own certificate. Phones warn about it once, because
no public authority vouches for a computer at home; the page explains that.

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
    if not isinstance(data.get("token"), str) or len(data["token"]) < 20:
        data["token"] = secrets.token_urlsafe(24)
        data.setdefault("enabled", False)
        save(data)
    return {"enabled": bool(data.get("enabled")), "token": data["token"]}


def save(data: dict):
    DIR.mkdir(exist_ok=True)
    SETTINGS.write_text(json.dumps(data, indent=2), encoding="utf-8")


def set_enabled(on: bool) -> dict:
    data = load()
    data["enabled"] = bool(on)
    save(data)
    return data


def new_token() -> dict:
    """Disconnects every paired phone: they need to scan the new code."""
    data = load()
    data["token"] = secrets.token_urlsafe(24)
    save(data)
    return data


def token_ok(value: str | None) -> bool:
    return bool(value) and secrets.compare_digest(str(value), load()["token"])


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

    It's made again if the computer's address changed or it's close to expiring.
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
