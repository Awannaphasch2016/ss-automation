#!/usr/bin/env python3
"""
Seed a client row in Supabase from current Doppler environment variables.

One-time migration tool: reads META_*, GOOGLE_*, VERCEL_*, OPENROUTER_*
from the current env, encrypts with pgcrypto, and inserts into the clients table.

Usage:
    doppler run -- python scripts/seed_client_from_doppler.py greenleaf "Greenleaf Landscaping"

    # With custom service type:
    doppler run -- python scripts/seed_client_from_doppler.py greenleaf "Greenleaf Landscaping" --service-type WEB_B2B

Prerequisites:
    - SUPABASE_DATABASE_URL set in Doppler
    - CLIENT_SECRETS_ENCRYPTION_KEY set in Doppler
    - Alembic migration run: doppler run -- alembic upgrade head
"""

import argparse
import os
import sys

# Ensure project root is importable
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from sqlalchemy import text

from src.linkedin.models import create_db_engine, get_database_url


# Mapping: env var name -> clients table column name
ENV_TO_COLUMN = {
    "META_APP_ID": "meta_app_id",
    "META_APP_SECRET": "meta_app_secret",
    "META_ACCESS_TOKEN": "meta_access_token",
    "META_AD_ACCOUNT_ID": "meta_ad_account_id",
    "META_PIXEL_ID": "meta_pixel_id",
    "META_BUSINESS_ID": "meta_business_id",
    "META_PAGE_ID": "meta_page_id",
    "GOOGLE_OAUTH_TOKEN": "google_oauth_token",
    "GOOGLE_DRIVE_PARENT_FOLDER_ID": "google_drive_parent_folder_id",
    "GOOGLE_ADS_DEVELOPER_TOKEN": "google_ads_developer_token",
    "GOOGLE_ADS_CUSTOMER_ID": "google_ads_customer_id",
    "VERCEL_TEAM_ID": "vercel_team_id",
    "VERCEL_TOKEN": "vercel_token",
    "OPENROUTER_API_KEY": "openrouter_api_key",
}


def seed_client(client_id: str, display_name: str, service_type: str) -> None:
    """Insert a client row with encrypted credentials from current env."""
    db_url = get_database_url()
    if not db_url.startswith("postgres"):
        print("ERROR: SUPABASE_DATABASE_URL must be PostgreSQL. Got:", db_url[:20])
        sys.exit(1)

    encryption_key = os.environ.get("CLIENT_SECRETS_ENCRYPTION_KEY", "")
    if not encryption_key:
        print("ERROR: CLIENT_SECRETS_ENCRYPTION_KEY not set")
        sys.exit(1)

    engine = create_db_engine(database_url=db_url)

    # Collect values from env
    values = {}
    found = []
    missing = []
    for env_var, col_name in ENV_TO_COLUMN.items():
        val = os.environ.get(env_var, "")
        if val:
            values[col_name] = val
            found.append(env_var)
        else:
            missing.append(env_var)

    print(f"\nSeeding client '{client_id}' ({display_name})")
    print(f"  Found {len(found)} credentials: {', '.join(found)}")
    if missing:
        print(f"  Missing {len(missing)} (will be NULL): {', '.join(missing)}")

    # Build INSERT with pgp_sym_encrypt for each secret column
    col_parts = ["id", "display_name", "is_active", "default_service_type"]
    val_parts = [":client_id", ":display_name", "true", ":service_type"]

    for col_name, val in values.items():
        col_parts.append(col_name)
        val_parts.append(f"pgp_sym_encrypt(:{col_name}, :encryption_key)")

    columns = ", ".join(col_parts)
    placeholders = ", ".join(val_parts)

    sql = f"""
        INSERT INTO clients ({columns})
        VALUES ({placeholders})
        ON CONFLICT (id) DO UPDATE SET
            display_name = EXCLUDED.display_name,
            {', '.join(f'{col} = EXCLUDED.{col}' for col in values.keys())},
            default_service_type = EXCLUDED.default_service_type,
            updated_at = now()
    """

    params = {
        "client_id": client_id,
        "display_name": display_name,
        "service_type": service_type,
        "encryption_key": encryption_key,
        **values,
    }

    with engine.connect() as conn:
        conn.execute(text(sql), params)
        conn.commit()

    print(f"\n  SUCCESS: Client '{client_id}' seeded with {len(values)} encrypted credentials.")
    print(f"  Verify: SELECT id, display_name, is_active FROM clients WHERE id = '{client_id}';")


def main():
    parser = argparse.ArgumentParser(
        description="Seed client credentials from Doppler env vars into Supabase"
    )
    parser.add_argument("client_id", help="Client identifier (e.g., 'greenleaf')")
    parser.add_argument("display_name", help="Display name (e.g., 'Greenleaf Landscaping')")
    parser.add_argument(
        "--service-type",
        default="LEADGEN_FUNNEL",
        help="Default service type (default: LEADGEN_FUNNEL)",
    )

    args = parser.parse_args()
    seed_client(args.client_id, args.display_name, args.service_type)


if __name__ == "__main__":
    main()
