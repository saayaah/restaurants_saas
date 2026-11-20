"""Make financial and audit records permanent at the database level (Phase 8).

Once a row is written to these tables, the database refuses any UPDATE or DELETE.
This holds even if application code, an admin tool or a direct database session tries to change it.
"""
from django.db import migrations

PERMANENT_TABLES = [
    "core_auditlog",
    "accounts_phoneaccesslog",
    "restaurants_restaurantstatushistory",
    "ordering_orderstatushistory",
    "billing_payment",
    "commissions_ledgerentry",
]

CREATE_FUNCTION = """
CREATE OR REPLACE FUNCTION forbid_change_of_permanent_record() RETURNS trigger AS $$
BEGIN
    RAISE EXCEPTION 'This record is permanent and cannot be changed or deleted (table %)', TG_TABLE_NAME;
END;
$$ LANGUAGE plpgsql;
"""


def forward_sql():
    statements = [CREATE_FUNCTION]
    for table in PERMANENT_TABLES:
        statements.append(
            f"DROP TRIGGER IF EXISTS {table}_permanent ON {table};"
            f"CREATE TRIGGER {table}_permanent BEFORE UPDATE OR DELETE ON {table} "
            f"FOR EACH ROW EXECUTE FUNCTION forbid_change_of_permanent_record();"
        )
    return statements


def reverse_sql():
    return [f"DROP TRIGGER IF EXISTS {table}_permanent ON {table};" for table in PERMANENT_TABLES]


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0001_initial"),
        ("accounts", "0002_phoneaccesslog_otpchallenge"),
        ("restaurants", "0001_initial"),
        ("ordering", "0001_initial"),
        ("billing", "0001_initial"),
        ("commissions", "0001_initial"),
    ]

    operations = [
        migrations.RunSQL(sql=forward_sql(), reverse_sql=reverse_sql()),
    ]
