"""Generate a private, short-lived test CA and loopback TLS identities."""

import argparse
import hashlib
import json
import re
import secrets
import ssl
import subprocess
from pathlib import Path


def _openssl(*args: str) -> None:
    result = subprocess.run(
        ["openssl", *args],
        check=False,
        capture_output=True,
        timeout=10,
    )
    if result.returncode:
        # No contents or private key material in diagnostics.
        raise RuntimeError(f"OpenSSL {args[0]} failed (exit {result.returncode})")


def create_pki(path: Path, names: list[str]) -> dict[str, dict[str, str]]:
    """Create a fresh CA and leaves; callers own deletion of this directory."""
    if (
        not names
        or len(set(names)) != len(names)
        or any(not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,31}", x) for x in names)
    ):
        raise ValueError("use unique short certificate names")
    path = path.resolve()
    path.mkdir(mode=0o700)
    ca, ca_key = path / "ca.pem", path / "ca-key.pem"
    _openssl(
        "req",
        "-x509",
        "-newkey",
        "ec",
        "-pkeyopt",
        "ec_paramgen_curve:prime256v1",
        "-nodes",
        "-sha256",
        "-days",
        "1",
        "-subj",
        "/CN=DistributedEdge local pilot",
        "-addext",
        "basicConstraints=critical,CA:TRUE,pathlen:0",
        "-addext",
        "keyUsage=critical,keyCertSign,cRLSign",
        "-keyout",
        str(ca_key),
        "-out",
        str(ca),
    )
    ca_key.chmod(0o600)
    identities: dict[str, dict[str, str]] = {}
    extensions = path / "leaf.ext"
    extensions.write_text(
        "basicConstraints=critical,CA:FALSE\n"
        "keyUsage=critical,digitalSignature\n"
        "extendedKeyUsage=serverAuth,clientAuth\n"
        "subjectAltName=IP:127.0.0.1,DNS:localhost\n",
        encoding="utf-8",
    )
    for name in names:
        key, csr, cert = (path / f"{name}.{suffix}" for suffix in ("key", "csr", "pem"))
        _openssl(
            "req",
            "-new",
            "-newkey",
            "ec",
            "-pkeyopt",
            "ec_paramgen_curve:prime256v1",
            "-nodes",
            "-subj",
            f"/CN={name}",
            "-keyout",
            str(key),
            "-out",
            str(csr),
        )
        key.chmod(0o600)
        _openssl(
            "x509",
            "-req",
            "-sha256",
            "-days",
            "1",
            "-in",
            str(csr),
            "-CA",
            str(ca),
            "-CAkey",
            str(ca_key),
            "-set_serial",
            "0x" + secrets.token_hex(16),
            "-extfile",
            str(extensions),
            "-out",
            str(cert),
        )
        csr.unlink()
        fingerprint = hashlib.sha256(
            ssl.PEM_cert_to_DER_cert(cert.read_text(encoding="ascii"))
        ).hexdigest()
        identities[name] = {
            "cert": str(cert),
            "key": str(key),
            "ca": str(ca),
            "fingerprint": fingerprint,
        }
    extensions.unlink()
    ca_key.unlink()
    return identities


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="new directory, never overwritten")
    parser.add_argument("nodes", nargs="*", default=["a", "b", "c"])
    args = parser.parse_args()
    print(json.dumps(create_pki(args.directory, args.nodes), indent=2))


if __name__ == "__main__":
    main()
