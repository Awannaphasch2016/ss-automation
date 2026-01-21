"""
LinkedIn Inbox Automation - Configuration Loader

Per spec Section 6 (Configuration Per Client):
- Load per-client config from JSON files
- Hot-reload capability
- Validation on config changes

Per spec Section 7 (Open Questions):
- Storage solution documented in docs/linkedin/STORAGE_DECISION.md
"""

import json
import logging
from pathlib import Path
from typing import Dict, Optional
from pydantic import ValidationError

from .schemas import ClientConfig

logger = logging.getLogger(__name__)


class ConfigLoader:
    """
    Loads and manages per-client configuration.

    Per spec Section 6: Multi-tenant operation with custom rules per client.
    """

    def __init__(self, config_dir: Path):
        """
        Initialize config loader.

        Args:
            config_dir: Directory containing client config JSON files
        """
        self.config_dir = Path(config_dir)
        self._configs: Dict[str, ClientConfig] = {}

        if not self.config_dir.exists():
            logger.warning(f"Config directory does not exist: {self.config_dir}")
            self.config_dir.mkdir(parents=True, exist_ok=True)

    def load_all(self) -> Dict[str, ClientConfig]:
        """
        Load all client configurations from JSON files.

        Returns:
            Dict mapping client_id to ClientConfig

        Raises:
            ValidationError: If any config file is invalid
        """
        self._configs.clear()

        config_files = list(self.config_dir.glob("*.json"))

        if not config_files:
            logger.warning(f"No config files found in {self.config_dir}")
            return self._configs

        for config_file in config_files:
            try:
                with open(config_file, 'r') as f:
                    config_data = json.load(f)

                config = ClientConfig(**config_data)
                self._configs[config.client_id] = config

                logger.info(
                    f"Loaded config for client: {config.client_id}",
                    extra={
                        "client_id": config.client_id,
                        "config_file": str(config_file)
                    }
                )

            except ValidationError as e:
                logger.error(
                    f"Invalid config file: {config_file}",
                    extra={"error": str(e), "config_file": str(config_file)}
                )
                raise

            except Exception as e:
                logger.error(
                    f"Failed to load config: {config_file}",
                    extra={"error": str(e), "config_file": str(config_file)}
                )
                raise

        logger.info(f"Loaded {len(self._configs)} client configurations")
        return self._configs

    def get_config(self, client_id: str) -> Optional[ClientConfig]:
        """
        Get configuration for a specific client.

        Args:
            client_id: Client identifier

        Returns:
            ClientConfig if found, None otherwise
        """
        config = self._configs.get(client_id)

        if not config:
            logger.warning(
                f"No config found for client: {client_id}",
                extra={"client_id": client_id, "loaded_clients": list(self._configs.keys())}
            )

        return config

    def reload(self) -> Dict[str, ClientConfig]:
        """
        Hot-reload all configurations.

        Returns:
            Updated config dict
        """
        logger.info("Hot-reloading all client configurations")
        return self.load_all()

    def get_config_by_unipile_account(self, unipile_account_id: str) -> Optional[ClientConfig]:
        """
        Get configuration for a Unipile account.

        Args:
            unipile_account_id: Unipile account ID

        Returns:
            ClientConfig if found, None otherwise
        """
        for config in self._configs.values():
            if unipile_account_id in config.unipile_account_ids:
                return config

        logger.warning(
            f"No config found for Unipile account: {unipile_account_id}",
            extra={"unipile_account_id": unipile_account_id}
        )
        return None


def create_example_config(output_path: Path) -> None:
    """
    Create an example client configuration file.

    Args:
        output_path: Where to save the example config
    """
    example_config = ClientConfig(
        client_id="client_acme",
        client_name="Acme Corp",
        unipile_account_ids=["acc_unipile_001"],
        tone="professional and helpful",
        style_rules=[
            "Always address by first name",
            "Keep responses concise (under 3 paragraphs)",
            "Focus on value proposition, not features",
            "Always include a clear next step"
        ],
        allowed_ctas=[
            "Book a 15-minute call",
            "Download our case study",
            "Visit our website",
            "Reply with your availability"
        ],
        forbidden_statements=[
            "Guaranteed results",
            "Risk-free",
            "Double your revenue",
            "Limited time offer"
        ],
        account_age="new",
        max_daily_conversations=15,
        max_hourly_messages=10,
        min_delay_seconds=180,  # 3 minutes
        max_delay_seconds=1200,  # 20 minutes
        crm_routing_rules={
            "hot_leads": {"pipeline": "Sales", "stage": "Qualified"},
            "warm_leads": {"pipeline": "Sales", "stage": "Nurturing"},
            "cold_leads": {"pipeline": "Marketing", "stage": "Cold Outreach"}
        },
        auto_send_enabled=False,
        human_review_required=True
    )

    with open(output_path, 'w') as f:
        json.dump(example_config.model_dump(mode='json'), f, indent=2, default=str)

    logger.info(f"Created example config: {output_path}")
