from pathlib import Path

from alembic.config import Config

from alembic import command
from scripty_api.settings import get_settings


def upgrade_database() -> None:
    ini = Path(__file__).resolve().parents[1] / "alembic.ini"
    config = Config(str(ini))
    config.set_main_option("sqlalchemy.url", get_settings().database_url.replace("%", "%%"))
    command.upgrade(config, "head")
