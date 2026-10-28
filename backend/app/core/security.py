"""
Authentication and client authorization management for edge nodes.
Provides token verification and authorized client registry.
"""

import hmac
import hashlib
import secrets
from typing import Dict, Optional, Set
from pydantic import BaseModel


class ClientToken(BaseModel):
    client_id: str
    token: str
    registered_at: float
    device_type: str = "edge_camera"


class SecurityManager:
    def __init__(self, master_secret: str = "edge-surveillance-secret-key-2026"):
        self.master_secret = master_secret.encode("utf-8")
        self.authorized_clients: Dict[str, ClientToken] = {}
        self.revoked_clients: Set[str] = set()

    def generate_client_token(self, client_id: str) -> str:
        """Generates an HMAC-SHA256 authenticated token for an edge client."""
        token_entropy = secrets.token_hex(16)
        mac = hmac.new(
            self.master_secret,
            f"{client_id}:{token_entropy}".encode("utf-8"),
            hashlib.sha256
        ).hexdigest()
        return f"{token_entropy}:{mac}"

    def register_client(self, client_id: str, device_type: str = "edge_camera") -> str:
        """Registers an edge client and returns its access token."""
        import time
        token = self.generate_client_token(client_id)
        self.authorized_clients[client_id] = ClientToken(
            client_id=client_id,
            token=token,
            registered_at=time.time(),
            device_type=device_type
        )
        if client_id in self.revoked_clients:
            self.revoked_clients.remove(client_id)
        return token

    def verify_token(self, client_id: str, token: str) -> bool:
        """Verifies whether client credentials and token are valid and not revoked."""
        if client_id in self.revoked_clients:
            return False
        if client_id not in self.authorized_clients:
            return False
        expected_token = self.authorized_clients[client_id].token
        return hmac.compare_digest(token, expected_token)

    def revoke_client(self, client_id: str):
        """Revokes an untrusted or compromised client."""
        self.revoked_clients.add(client_id)
        if client_id in self.authorized_clients:
            del self.authorized_clients[client_id]


security_manager = SecurityManager()
