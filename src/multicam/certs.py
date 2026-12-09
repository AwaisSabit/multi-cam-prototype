"""Self-signed HTTPS certificate for the studio server.

Phone browsers only allow camera access on a secure page. A plain
http:// LAN address is not secure, so the server runs HTTPS with a
self-signed certificate. The phone taps through the warning once
("Advanced" -> "Proceed") and the camera then works.

The certificate is generated on this machine at setup time and is never
committed: the private key stays in certs/, which is gitignored.
"""

import ipaddress
from datetime import datetime, timedelta, timezone
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID

from .helpers import get_lan_ip

CERT_DIR = Path(__file__).resolve().parent.parent.parent / "certs"
CERT_FILE = CERT_DIR / "cert.pem"
KEY_FILE = CERT_DIR / "key.pem"


def ensure_cert():
    """Create the certificate and key if they do not exist yet.

    Returns (cert_path, key_path). The certificate covers localhost,
    127.0.0.1 and this machine's LAN address, so phones and this PC
    can all open the same server.
    """
    if CERT_FILE.exists() and KEY_FILE.exists():
        return str(CERT_FILE), str(KEY_FILE)
    CERT_DIR.mkdir(parents=True, exist_ok=True)
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    subject = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "multicam-studio")])
    sans = [
        x509.DNSName("localhost"),
        x509.IPAddress(ipaddress.ip_address("127.0.0.1")),
    ]
    lan_ip = get_lan_ip()
    if lan_ip != "127.0.0.1":
        sans.append(x509.IPAddress(ipaddress.ip_address(lan_ip)))
    now = datetime.now(timezone.utc)
    cert = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(subject)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now)
        .not_valid_after(now + timedelta(days=365))
        .add_extension(x509.SubjectAlternativeName(sans), critical=False)
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .sign(key, hashes.SHA256())
    )
    KEY_FILE.write_bytes(
        key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.TraditionalOpenSSL,
            serialization.NoEncryption(),
        )
    )
    CERT_FILE.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    return str(CERT_FILE), str(KEY_FILE)
