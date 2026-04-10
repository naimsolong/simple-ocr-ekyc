#!/usr/bin/env python3
"""
Database Initialization Script
Creates all tables in MySQL database
"""
import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.db.database import engine, Base
from app.db.models import Verification, VerificationImage, ExtractedData, LivenessResult

import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def init_database():
    """Create all database tables."""
    logger.info("Creating database tables...")

    Base.metadata.create_all(bind=engine)

    logger.info("Database tables created successfully!")
    logger.info(f"Tables created: verification, verification_image, extracted_data, liveness_result")


def drop_database():
    """Drop all database tables (use with caution!)."""
    logger.warning("Dropping all database tables...")
    Base.metadata.drop_all(bind=engine)
    logger.info("All tables dropped.")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Database initialization script")
    parser.add_argument(
        "--drop",
        action="store_true",
        help="Drop all tables before creating (WARNING: destroys data)"
    )
    args = parser.parse_args()

    if args.drop:
        confirm = input("Are you sure you want to drop all tables? Type 'yes' to confirm: ")
        if confirm.lower() == "yes":
            drop_database()
            init_database()
        else:
            logger.info("Operation cancelled.")
    else:
        init_database()
