"""Generate a persistent local Ed25519 issuer keypair for development."""
from __future__ import annotations

import argparse
from pathlib import Path

from backend.services.crypto_keys import generate_ed25519_keypair


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Beyond Binary Ed25519 issuer keypair.")
    parser.add_argument("--out", default="database/issuer_ed25519_private.pem", help="Output private PEM path")
    parser.add_argument("--force", action="store_true", help="Overwrite existing key file")
    args = parser.parse_args()

    out_path = Path(args.out)
    if out_path.exists() and not args.force:
        print(f"Key already exists at {out_path}. Pass --force to overwrite.")
        return

    priv_pem, pub_pem = generate_ed25519_keypair()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(priv_pem)
    pub_path = out_path.with_suffix(".pub.pem")
    pub_path.write_bytes(pub_pem)
    print(f"Generated Ed25519 private key: {out_path}")
    print(f"Generated Ed25519 public key:  {pub_path}")


if __name__ == "__main__":
    main()
