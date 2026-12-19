"""Ed25519 cryptographic key management, canonical serialization, signing, and verification."""
from __future__ import annotations

import base64
import hashlib
import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

ISSUER_ID = "beyond-binary-issuer"
ALGORITHM_ID = "Ed25519"
DEFAULT_KEY_ID = "bb-issuer-ed25519-v1"
_DEFAULT_KEY_PATH = Path(__file__).resolve().parents[2] / "database" / "issuer_ed25519_private.pem"


@dataclass(frozen=True)
class IssuerSigningKey:
    key_id: str
    issuer_id: str
    private_key: Ed25519PrivateKey
    public_key: Ed25519PublicKey
    public_key_pem: str


def canonical_json_bytes(payload: dict[str, Any]) -> bytes:
    """Serialize a credential payload deterministically for signing and verification."""
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def generate_ed25519_keypair() -> tuple[bytes, bytes]:
    """Generate a fresh Ed25519 private/public PEM pair."""
    priv = Ed25519PrivateKey.generate()
    priv_pem = priv.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    pub_pem = priv.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    return priv_pem, pub_pem


def load_or_init_issuer_key(
    *,
    private_key_pem: str | None = None,
    key_path: Path | None = None,
    key_id: str | None = None,
) -> IssuerSigningKey:
    """
    Load the configured Ed25519 issuer key.
    - Reads ISSUER_PRIVATE_KEY_PEM from env if set.
    - Otherwise loads from ISSUER_PRIVATE_KEY_PATH (creating once in non-production if absent).
    - Never silently regenerates an existing key.
    """
    eff_key_id = key_id or os.environ.get("ISSUER_KEY_ID", DEFAULT_KEY_ID).strip() or DEFAULT_KEY_ID
    pem_str = private_key_pem or os.environ.get("ISSUER_PRIVATE_KEY_PEM", "").strip()

    if pem_str:
        priv = serialization.load_pem_private_key(pem_str.encode("utf-8"), password=None)
    else:
        env_path = os.environ.get("ISSUER_PRIVATE_KEY_PATH", "").strip()
        target_path = key_path or (Path(env_path) if env_path else _DEFAULT_KEY_PATH)
        if target_path.exists():
            priv = serialization.load_pem_private_key(target_path.read_bytes(), password=None)
        else:
            if os.environ.get("BEYOND_BINARY_ENV", "development").lower() == "production":
                raise RuntimeError("Issuer private key must be configured in production.")
            priv_pem, _ = generate_ed25519_keypair()
            target_path.parent.mkdir(parents=True, exist_ok=True)
            target_path.write_bytes(priv_pem)
            priv = serialization.load_pem_private_key(priv_pem, password=None)

    if not isinstance(priv, Ed25519PrivateKey):
        raise TypeError("Configured issuer key must be Ed25519.")

    pub = priv.public_key()
    pub_pem = pub.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode("utf-8")

    return IssuerSigningKey(
        key_id=eff_key_id,
        issuer_id=ISSUER_ID,
        private_key=priv,
        public_key=pub,
        public_key_pem=pub_pem,
    )


def sign_payload(payload: dict[str, Any], signing_key: IssuerSigningKey) -> str:
    """Sign canonical JSON bytes using Ed25519 and return base64url signature."""
    sig_bytes = signing_key.private_key.sign(canonical_json_bytes(payload))
    return base64.urlsafe_b64encode(sig_bytes).decode("ascii")


def verify_signature(payload: dict[str, Any], signature_b64: str, public_key_pem: str) -> bool:
    """Verify an Ed25519 base64url signature against canonical JSON bytes."""
    try:
        pub = serialization.load_pem_public_key(public_key_pem.encode("utf-8"))
        if not isinstance(pub, Ed25519PublicKey):
            return False
        sig_bytes = base64.urlsafe_b64decode(signature_b64.encode("ascii"))
        pub.verify(sig_bytes, canonical_json_bytes(payload))
        return True
    except (InvalidSignature, ValueError, TypeError):
        return False
