from flask import request, jsonify, g

from functools import wraps
from enum import IntEnum

from flaskr.errors import AuthError
from flaskr.database import UserDataHandler, OrganizationDataHandler
from flaskr.database.tenant_context import set_tenant
from flaskr.utils import token as token_util

class AuthRequirement(IntEnum):
    Optional = 0
    LoggedIn = 1
    HasOrg = 2
    HasOrgWithAccess = 3
    Admin = 4

def get_authorization():
    token = None
    if "Authorization" in request.headers:
        header_parts = request.headers.get("Authorization", "").split(" ")
        token = (
            header_parts[1]
            if len(header_parts) == 2 and header_parts[0] == "Bearer"
            else None
        )

    if token is None:
        return None, None

    try:
        data = token_util.decode_token(token)
    except Exception:
        return None, None

    return data.get("user_id"), data.get("org_id")

def check_auth(authRequirement: AuthRequirement):
    def decorated():
        if request.method == "OPTIONS":
            return

        userId, orgId = get_authorization()

        if authRequirement == 4:
            if userId != "admin":
                return jsonify({"auth": AuthError.mustBeLoggedIn}), 401
            return None

        if authRequirement >= 1 and (userId is None or UserDataHandler.get_user_by_id(userId) is None):
            return jsonify({"auth": AuthError.mustBeLoggedIn}), 401
        if authRequirement >= 2 and (orgId is None):
            return jsonify({"auth": AuthError.mustBeLoggedIn}), 401
        if authRequirement >= 3 and not OrganizationDataHandler.has_access(orgId):
            return jsonify({"auth": AuthError.mustBeLoggedIn}), 401

        g.user_id = userId
        g.org_id = orgId
        if g.org_id is not None:
            set_tenant(g.org_id)
    return decorated

login_required = check_auth(AuthRequirement.HasOrgWithAccess)
login_optional = check_auth(AuthRequirement.Optional)
admin_required = check_auth(AuthRequirement.Admin)

def check_auth_decorator(authRequirement: AuthRequirement):
    def middleware(func):
        @wraps(func)
        def decorated(*args, **kwargs):
            response = check_auth(authRequirement)()
            if response is not None:
                return response

            return func(*args, **kwargs)
        return decorated
    return middleware

def on_exception(statusCode = 400):
    def middleware(func):
        @wraps(func)
        def decorated(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except:
                return "", statusCode
        return decorated
    return middleware

SUPPORTED_VERSIONS = ['1.0.0', '1.1.0', '1.1.2']

def get_api_version():
    if request.method == "OPTIONS":
        return
    
    version = request.headers.get("QfqqVersion", SUPPORTED_VERSIONS[-1])
    if version not in SUPPORTED_VERSIONS:
        return jsonify({"error": "Unsuported API Version"}), 400
    
    g.version = version

def get_language():
    g.language = request.headers.get("Accept-Language", "fr")
