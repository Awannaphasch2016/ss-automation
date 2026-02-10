"""
Multi-Tenant Client Credentials

Per-client platform credentials stored in Supabase with pgcrypto encryption.
Composition Root pattern: ClientCredentials -> build_*() -> domain clients.
"""

from src.multi_tenant.models import ClientCredentials, ClientORM

__all__ = ["ClientCredentials", "ClientORM"]
