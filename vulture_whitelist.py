# vulture whitelist — intentionally unused symbols that vulture flags as dead code.
# These are used via framework hooks, pytest fixtures, and SQLAlchemy declarations.

# Telegram handlers receive `context` as required by the API signature.
context  # noqa

# argparse subparser `required=True` is a valid attribute assignment.
required  # noqa

# SQLAlchemy Core Table object is exported for use by other modules.
vehicles_table  # noqa

# pytest markers and fixtures used by the test framework
pytestmark  # noqa
setup_schema  # noqa
seed_minimal_rows  # noqa
temp_session_db  # noqa
engine  # noqa
