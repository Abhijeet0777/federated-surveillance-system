"""
AES-256-GCM Authenticated Encryption for Secure Federated Surveillance.
Provides confidentiality and tamper-proof transmission of model updates
and edge surveillance payloads.
"""

import os
import json
import base64
from typing import Dict, Any, Tuple
from cryptography.hazmat.primitives.ciphers.aead import AESGCM


class AES256Manager:
    def __init__(self, key: bytes = None):
        """
        Initializes AES-256-GCM cipher with a 256-bit (32 bytes) key.
        If no key is provided, generates a cryptographically secure random key.
        """
        if key is None:
            self.key = AESGCM.generate_key(bit_length=256)
        else:
            if len(key) != 32:
                raise ValueError("AES-256 key must be exactly 32 bytes.")
            self.key = key
        self.aesgcm = AESGCM(self.key)

    @classmethod
    def from_hex_key(cls, hex_str: str) -> "AES256Manager":
        return cls(bytes.fromhex(hex_str))

    def get_hex_key(self) -> str:
        return self.key.hex()

    def encrypt_bytes(self, plaintext: bytes, associated_data: bytes = b"") -> Dict[str, str]:
        """
        Encrypts raw bytes using AES-GCM with a fresh random 96-bit (12-byte) nonce.
        Returns a dict with base64-encoded nonce and ciphertext (which includes auth tag).
        """
        nonce = os.urandom(12)
        ciphertext = self.aesgcm.encrypt(nonce, plaintext, associated_data)
        return {
            "nonce": base64.b64encode(nonce).decode("utf-8"),
            "ciphertext": base64.b64encode(ciphertext).decode("utf-8"),
            "size_bytes": len(ciphertext)
        }

    def decrypt_bytes(self, encrypted_payload: Dict[str, str], associated_data: bytes = b"") -> bytes:
        """
        Decrypts payload dict using stored AES-256 key and validates auth tag.
        Raises InvalidTag if ciphertext was tampered with.
        """
        nonce = base64.b64decode(encrypted_payload["nonce"])
        ciphertext = base64.b64decode(encrypted_payload["ciphertext"])
        return self.aesgcm.decrypt(nonce, ciphertext, associated_data)

    def encrypt_json(self, data: Any) -> Dict[str, str]:
        json_bytes = json.dumps(data).encode("utf-8")
        return self.encrypt_bytes(json_bytes)

    def decrypt_json(self, encrypted_payload: Dict[str, str]) -> Any:
        decrypted_bytes = self.decrypt_bytes(encrypted_payload)
        return json.loads(decrypted_bytes.decode("utf-8"))


# Global shared default master key for internal edge-server demo communication
DEFAULT_SYSTEM_KEY_HEX = "fa32b1a8d07e4029b3c4856a9018e47265a8e03f92b74051a6c4391e847b209d"
default_cipher = AES256Manager.from_hex_key(DEFAULT_SYSTEM_KEY_HEX)
