"""
Cold Email Provider Factory

Returns configured ESP client based on provider name.
"""

from src.cold_email.providers.base import ColdEmailProvider
from src.cold_email.providers.instantly import InstantlyClient


_PROVIDERS: dict[str, type[ColdEmailProvider]] = {
    "instantly": InstantlyClient,
}


def get_provider(name: str = "instantly") -> ColdEmailProvider:
    """
    Get a configured cold email provider by name.

    Args:
        name: Provider name (instantly, smartlead, etc.)

    Returns:
        Configured ColdEmailProvider instance

    Raises:
        ValueError: If provider name is unknown
    """
    provider_cls = _PROVIDERS.get(name.lower())
    if provider_cls is None:
        available = ", ".join(sorted(_PROVIDERS.keys()))
        raise ValueError(
            f"Unknown cold email provider: '{name}'. "
            f"Available: {available}"
        )
    return provider_cls()
