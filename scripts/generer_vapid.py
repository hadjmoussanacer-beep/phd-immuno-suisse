"""Génère une paire de clés VAPID (Web Push) : affiche {"public": ..., "private": ...} en base64url.
La clé privée ne doit jamais être publiée : elle est enregistrée comme secret GitHub (VAPID_PRIVATE_KEY)."""
import base64
import json

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec


def b64u(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


key = ec.generate_private_key(ec.SECP256R1())
priv = key.private_numbers().private_value.to_bytes(32, "big")
pub = key.public_key().public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
print(json.dumps({"public": b64u(pub), "private": b64u(priv)}))
