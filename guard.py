"""Stop the deploy when a pending migration does more than add things."""
import io
import os
import sys

from alembic import command
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from pglast import ast, parse_sql
from pglast.enums import AlterTableType
from pglast.stream import RawStream
from sqlalchemy import create_engine

from app.database import DATABASE_URL

ADDITIONS = (ast.CreateStmt, ast.IndexStmt, ast.CreateEnumStmt, ast.TransactionStmt)
ADDING_ACTIONS = {AlterTableType.AT_AddColumn, AlterTableType.AT_AddConstraint}


def only_adds(statement):
    if isinstance(statement, ast.AlterTableStmt):
        return all(action.subtype in ADDING_ACTIONS for action in statement.cmds)
    if isinstance(statement, (ast.InsertStmt, ast.UpdateStmt)):
        # Alembic writing down the new revision
        return statement.relation.relname == "alembic_version" and not statement.withClause
    return isinstance(statement, ADDITIONS)


def pending_sql():
    """The SQL that `alembic upgrade head` would run on this database."""
    with create_engine(DATABASE_URL).connect() as connection:
        current = MigrationContext.configure(connection).get_current_revision()
    config = Config("alembic.ini", output_buffer=io.StringIO())
    command.upgrade(config, f"{current or 'base'}:head", sql=True)
    return config.output_buffer.getvalue()


def main():
    review = [raw.stmt for raw in parse_sql(pending_sql()) if not only_adds(raw.stmt)]
    if not review:
        print("Only additions, nothing to review.")
        return 0

    print("These statements need a person:")
    for statement in review:
        print("  " + RawStream()(statement))
    if os.getenv("ALLOW_DESTRUCTIVE") == "true":
        print("ALLOW_DESTRUCTIVE is on, so they go ahead.")
        return 0
    return 3


if __name__ == "__main__":
    sys.exit(main())
