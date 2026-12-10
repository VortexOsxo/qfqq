import os
from dotenv import load_dotenv
from enum import Enum
from flask import Flask
from flask.json.provider import DefaultJSONProvider 

from .database import init_db
from .blueprints import register_blueprints, get_api_version, get_language

from .commands.mock import mock_command
from .commands.migrate import migrate_command
from .commands.set_org_paying import set_org_paying_command

class EnumJSONProvider(DefaultJSONProvider):
    def default(self, obj):
        if isinstance(obj, Enum):
            return obj.value
        return super().default(obj)

def create_app(config_name='development'):
    load_dotenv()

    app = Flask(__name__)
    app.json = EnumJSONProvider(app)

    app.config.from_mapping(SECRET_KEY=os.environ.get("SECRET_KEY"))
    
    if config_name == "testing":
        app.config["DATABASE_URL"] = "postgresql://postgres:user@localhost:5432/qfqq_test"
        app.config["REQUIRE_EMAIL_VERIFICATION"] = True
    else:
        app.config["DATABASE_URL"] = os.environ.get("DB_URL")
        require_email_verification = os.environ.get("REQUIRE_EMAIL_VERIFICATION", "")
        require_email_verification = require_email_verification.lower() != 'false'
        app.config["REQUIRE_EMAIL_VERIFICATION"] = require_email_verification

    app.config["ADMIN_PASSWORD"] = os.environ.get("ADMIN_PASSWORD", "")
    assert app.config["ADMIN_PASSWORD"] != "", "Must have an admin password"

    register_blueprints(app)
    app.before_request(get_api_version)
    app.before_request(get_language)


    init_db(app, uri=app.config["DATABASE_URL"])
    app.cli.add_command(mock_command)
    app.cli.add_command(migrate_command)
    app.cli.add_command(set_org_paying_command)

    return app