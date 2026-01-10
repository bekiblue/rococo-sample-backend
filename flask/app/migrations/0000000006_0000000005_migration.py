revision = "0000000006"
down_revision = "0000000005"



def upgrade(migration):
    # Add 2FA fields to person table
    migration.add_column("person", "totp_secret", "varchar(32) DEFAULT NULL")
    migration.add_column("person", "totp_enabled", "boolean DEFAULT false")
    migration.add_column("person", "backup_codes_hash", "text DEFAULT NULL")

    # Add 2FA fields to person_audit table
    migration.add_column("person_audit", "totp_secret", "varchar(32) DEFAULT NULL")
    migration.add_column("person_audit", "totp_enabled", "boolean DEFAULT false")
    migration.add_column("person_audit", "backup_codes_hash", "text DEFAULT NULL")

    migration.update_version_table(version=revision)


def downgrade(migration):
    # Remove 2FA fields from person table
    migration.drop_column("person", "totp_secret")
    migration.drop_column("person", "totp_enabled")
    migration.drop_column("person", "backup_codes_hash")

    # Remove 2FA fields from person_audit table
    migration.drop_column("person_audit", "totp_secret")
    migration.drop_column("person_audit", "totp_enabled")
    migration.drop_column("person_audit", "backup_codes_hash")

    migration.update_version_table(version=down_revision)
