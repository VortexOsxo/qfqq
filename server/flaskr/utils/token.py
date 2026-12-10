from flask import current_app
from datetime import datetime, timedelta, timezone
import jwt

# TODO: Add token type field

def create_tokens(userId, orgId):
    return create_auth_token(userId, orgId), create_refresh_token(userId)

def create_auth_token(userId, orgId):
    return encode_token({
        "user_id": userId,
        "org_id": orgId,
        "exp": datetime.now(timezone.utc) + timedelta(hours=24),
    })

def create_refresh_token(userId):
    return encode_token({
        "user_id": userId,
        "exp": datetime.now(timezone.utc) + timedelta(hours=2400),
    })

def create_admin_token():
    return encode_token({
        "user_id": "admin",
        "exp": datetime.now(timezone.utc) + timedelta(hours=1),
    })

def decode_token(token):
    return jwt.decode(token, current_app.config["SECRET_KEY"], algorithms=["HS256"])


def encode_token(data):
    return jwt.encode(data, current_app.config["SECRET_KEY"], algorithm="HS256")
