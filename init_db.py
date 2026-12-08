"""Standalone database initialization script (supports both Demo and Production Supabase)."""

import argparse
from hr_connect import create_app
from hr_connect.extensions import db
from hr_connect.seed import ensure_production_baseline, seed_database


def main():
    parser = argparse.ArgumentParser(description="Initialize HR Connect database schema and seed data.")
    parser.add_argument(
        "--production",
        action="store_true",
        help="Initialize only roles, departments, designations, and the bootstrap HR Admin account.",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Drop and recreate tables before seeding (destructive!).",
    )
    args = parser.parse_args()

    app = create_app()
    with app.app_context():
        if args.production:
            if args.force:
                db.drop_all()
                db.create_all()
            created = ensure_production_baseline(
                admin_email=app.config["ADMIN_BOOTSTRAP_EMAIL"],
                admin_password=app.config["ADMIN_BOOTSTRAP_PASSWORD"],
                admin_name=app.config["ADMIN_BOOTSTRAP_NAME"],
            )
            print(
                f"Production baseline {'initialized' if created else 'already present'} "
                f"(DB: {'PostgreSQL/Supabase' if app.config['IS_POSTGRES'] else 'SQLite'})."
            )
        else:
            seeded = seed_database(force=args.force or not app.config["IS_POSTGRES"])
            print(
                f"HR Connect database {'seeded with demo data' if seeded else 'already initialized'} "
                f"(DB: {'PostgreSQL/Supabase' if app.config['IS_POSTGRES'] else 'SQLite'})."
            )


if __name__ == "__main__":
    main()
