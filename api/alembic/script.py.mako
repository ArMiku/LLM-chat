"""Alembic migration script template."""

from alembic import context


# This is the Alembic Config object
config = context.config

# Interpret the config file for Python logging
# This line sets up loggers basically.
if config.config_file_name is not None:
    import logging.config

    logging.config.fileConfig(config.config_file_name)

# Add your model's MetaData object here for 'autogenerate' support
target_metadata = None
