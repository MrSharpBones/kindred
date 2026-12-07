"""Make the signing key for Kindred's Android releases and store it as GitHub secrets.

Run it once, yourself, from the Kindred folder (it asks for a password; nothing is printed):

    .venv\\Scripts\\python android\\make_release_key.py

It writes the key to Documents\\Kindred signing key\\kindred-release.p12 (outside the repo),
then sets ANDROID_KEYSTORE_BASE64, ANDROID_KEYSTORE_PASSWORD, ANDROID_KEY_ALIAS and
ANDROID_KEY_PASSWORD on the GitHub repository with the GitHub CLI (gh), which
.github/workflows/android.yml uses to sign a release when an android-v* tag is pushed.

Keep a backup of the key file and its password (a password manager is ideal). Every
update of the app must be signed with this same key: if it's lost, phones can't update
to a new version without uninstalling the old one first.

    --secrets-only   store the secrets again from an existing key file (asks for its password)
"""
import base64
import datetime
import getpass
import os
import shutil
import subprocess
import sys
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.serialization import pkcs12
from cryptography.x509.oid import NameOID

REPO = "MrSharpBones/kindred"
ALIAS = "kindred"
KEY_FILE = Path(os.path.expanduser("~")) / "Documents" / "Kindred signing key" / "kindred-release.p12"


def find_gh() -> str:
    gh = shutil.which("gh") or r"C:\Program Files\GitHub CLI\gh.exe"
    if not Path(gh).exists() and not shutil.which("gh"):
        sys.exit("The GitHub CLI (gh) isn't installed: https://cli.github.com")
    return gh


def ask_password(new: bool) -> str:
    while True:
        pw = getpass.getpass("Password for the signing key (typing doesn't show): ")
        if new and len(pw) < 12:
            print("Use at least 12 characters.")
            continue
        if new and getpass.getpass("Same password again: ") != pw:
            print("They don't match; try again.")
            continue
        return pw


def make_key(pw: str) -> None:
    key = rsa.generate_private_key(public_exponent=65537, key_size=4096)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "Kindred for Android"),
                      x509.NameAttribute(NameOID.ORGANIZATION_NAME, "Kindred")])
    now = datetime.datetime.now(datetime.timezone.utc)
    cert = (x509.CertificateBuilder().subject_name(name).issuer_name(name)
            .public_key(key.public_key()).serial_number(x509.random_serial_number())
            .not_valid_before(now - datetime.timedelta(days=1))
            .not_valid_after(now + datetime.timedelta(days=365 * 30))  # Android wants 25+ years
            .sign(key, hashes.SHA256()))
    # The same encryption keytool uses, so the build's Java reads it; one password for both.
    enc = (serialization.PrivateFormat.PKCS12.encryption_builder()
           .kdf_rounds(10000)
           .key_cert_algorithm(pkcs12.PBES.PBESv2SHA256AndAES256CBC)
           .hmac_hash(hashes.SHA256())
           .build(pw.encode()))
    data = pkcs12.serialize_key_and_certificates(ALIAS.encode(), key, cert, None, enc)
    KEY_FILE.parent.mkdir(parents=True, exist_ok=True)
    KEY_FILE.write_bytes(data)


def check_key(pw: str) -> x509.Certificate:
    try:
        _key, cert, _ = pkcs12.load_key_and_certificates(KEY_FILE.read_bytes(), pw.encode())
    except ValueError:
        sys.exit("That password doesn't open the key file.")
    return cert


def set_secrets(gh: str, pw: str) -> None:
    values = {
        "ANDROID_KEYSTORE_BASE64": base64.b64encode(KEY_FILE.read_bytes()).decode(),
        "ANDROID_KEYSTORE_PASSWORD": pw,
        "ANDROID_KEY_ALIAS": ALIAS,
        "ANDROID_KEY_PASSWORD": pw,
    }
    for name, value in values.items():
        r = subprocess.run([gh, "secret", "set", name, "--repo", REPO], input=value, text=True,
                           capture_output=True)
        if r.returncode:
            sys.exit(f"Couldn't set {name}: {r.stderr.strip()}")
        print(f"  ✓ {name}")


def main() -> None:
    gh = find_gh()
    secrets_only = "--secrets-only" in sys.argv
    if secrets_only:
        if not KEY_FILE.exists():
            sys.exit(f"There's no key at {KEY_FILE}.")
        pw = ask_password(new=False)
    else:
        if KEY_FILE.exists():
            sys.exit(f"A key already exists at {KEY_FILE}. It's never replaced, because updates must "
                     "be signed with the same key. To store its secrets again, add --secrets-only.")
        print("This makes the key that signs Kindred's Android releases.")
        pw = ask_password(new=True)
        print("Making the key…")
        make_key(pw)
    cert = check_key(pw)
    print(f"Key: {KEY_FILE}")
    print("Storing the secrets on GitHub:")
    set_secrets(gh, pw)
    fp = cert.fingerprint(hashes.SHA256()).hex(":").upper()
    print(f"\nDone. The key's SHA-256 fingerprint (public, fine to share):\n  {fp}")
    print("\nNow back up the key file and its password, somewhere other than this computer.\n"
          "Every update of the app must be signed with this same key.")


if __name__ == "__main__":
    main()
