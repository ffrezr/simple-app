import pytest
from pglast import parse_sql

from guard import only_adds

SAFE = [
    "CREATE TABLE plans (id SERIAL PRIMARY KEY, name VARCHAR NOT NULL)",
    "CREATE INDEX ix_users_role ON users (role)",
    "CREATE TYPE plan AS ENUM ('free', 'pro')",
    "ALTER TABLE users ADD COLUMN phone_number VARCHAR",
    "ALTER TABLE users ADD COLUMN note VARCHAR DEFAULT 'DROP TABLE users; -- just text'",
    "ALTER TABLE users ADD CONSTRAINT fk_plan FOREIGN KEY (plan_id) REFERENCES plans (id) ON DELETE CASCADE",
    "UPDATE alembic_version SET version_num = '05f8ae515a0e' WHERE version_num = '7332f5e0bc6e'",
]

NEEDS_A_PERSON = [
    "DROP TABLE users",
    "ALTER TABLE users DROP COLUMN full_name",
    # COLUMN is optional in PostgreSQL
    "ALTER TABLE users DROP full_name",
    # One statement can add and drop
    "ALTER TABLE users ADD COLUMN name VARCHAR, DROP COLUMN full_name",
    "ALTER TABLE users RENAME COLUMN full_name TO name",
    "ALTER TABLE users ALTER COLUMN id TYPE BIGINT",
    "ALTER TABLE users ALTER COLUMN full_name SET NOT NULL",
    "DROP POLICY only_owners ON users",
    "ALTER TABLE users DISABLE ROW LEVEL SECURITY",
    "UPDATE users SET role = 'admin'",
    # The verb isn't always the first word
    "WITH old AS (SELECT id FROM users) UPDATE users SET is_active = false FROM old WHERE old.id = users.id",
    "WITH gone AS (DELETE FROM users RETURNING id) UPDATE alembic_version SET version_num = 'x'",
    "DO $$ BEGIN DELETE FROM users; END $$",
    "TRUNCATE users",
]


@pytest.mark.parametrize("sql", SAFE)
def test_safe(sql):
    assert only_adds(parse_sql(sql)[0].stmt)


@pytest.mark.parametrize("sql", NEEDS_A_PERSON)
def test_needs_a_person(sql):
    assert not only_adds(parse_sql(sql)[0].stmt)


def test_text_cannot_hide_the_next_statement():
    sql = "ALTER TABLE users ADD COLUMN note VARCHAR DEFAULT '--'; DROP TABLE plans;"
    assert [only_adds(raw.stmt) for raw in parse_sql(sql)] == [True, False]
