from flask import Blueprint, jsonify, g, request, current_app, render_template

from werkzeug.security import check_password_hash, generate_password_hash

from flaskr.blueprints.before_request import on_exception
from flaskr.database import UserDataHandler, OrganizationDataHandler
from flaskr.services.account_service import AccountService
from flaskr.services.inputs import input_middleware, SignupBuilder, LoginBuilder, LambdaBuilder, StringValidator, EmailValidator, PasswordValidator
from flaskr.errors import InputError
from flaskr.utils import create_auth_response, create_tokens, create_admin_token, decode_token
from flaskr.database.tenant_context import set_tenant
from flaskr.translations import ACCOUNT_DELETION_COPY

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


@auth_bp.route("/signup", methods=(["POST"]))
@input_middleware(SignupBuilder())
def signup(firstName, lastName, email, password, code):
    if current_app.config.get("REQUIRE_EMAIL_VERIFICATION", True) \
        and not AccountService.is_email_code_valid(email, code):
        return jsonify({"code": InputError.UnknownError}), 400

    user = UserDataHandler.create_user(
        firstName, lastName, email, generate_password_hash(password)
    )
    if user is None:
        return jsonify({"email": InputError.EmailMustBeUnique}), 400

    AccountService.clear_email_verification(email)

    orgId, roleId = OrganizationDataHandler.check_invite(email)
    if orgId:
        result = UserDataHandler.add_user_to_org(user.id, orgId, roleId)
        assert result, "Should be able to join a org when invited"
        OrganizationDataHandler.remove_invite(orgId=orgId, email=email)
        set_tenant(orgId)
        permissions = UserDataHandler.get_user_permissions(userId=user.id)
        orgStatus = OrganizationDataHandler.get_access_status(orgId)
        return (
            create_auth_response(*create_tokens(user.id, orgId), user, orgStatus, permissions),
            201,
        )

    return (
        create_auth_response(*create_tokens(user.id, None), user),
        201,
    )


@auth_bp.route("/login", methods=(["POST"]))
@input_middleware(LoginBuilder())
def login(email, password):
    user = UserDataHandler.get_user_by_email(email)

    if user is None or not check_password_hash(user.passwordHash, password):
        return jsonify({"auth": InputError.InvalidLogin}), 401

    orgId = OrganizationDataHandler.get_user_org_id(user.id)
    if orgId is None:
        return (
            create_auth_response(*create_tokens(user.id, None), user),
            200,
        )

    set_tenant(orgId)
    permissions = UserDataHandler.get_user_permissions(userId=user.id)
    orgStatus = OrganizationDataHandler.get_access_status(orgId)

    return (
        create_auth_response(*create_tokens(user.id, orgId), user, orgStatus, permissions),
        200,
    )


@auth_bp.route("/admin-login", methods=(["POST"]))
@input_middleware(LambdaBuilder(("password", StringValidator())))
def admin_login(password):
    if (
        password != current_app.config["ADMIN_PASSWORD"]
        or request.remote_addr not in ("64.228.49.189", "127.0.0.1")
    ):
        return "", 401

    return jsonify({"token": create_admin_token()}), 200

account_bp = Blueprint("account", __name__, url_prefix="/account")

def _account_with_valid_credentials(email, password):
    user = UserDataHandler.get_user_by_email(email)
    if user is None or not check_password_hash(user.passwordHash, password):
        return None
    return user


@account_bp.delete("")
@input_middleware(LoginBuilder())
def delete_account(email, password):
    user = _account_with_valid_credentials(email, password)
    if user is None:
        return jsonify({"auth": InputError.InvalidLogin}), 401

    UserDataHandler.delete_user(user.id)
    return "", 204


@account_bp.get("/delete")
def account_deletion_form():
    language = request.accept_languages.best_match(["fr", "en"], default="fr")
    return render_template(
        "account_deletion.html",
        language=language,
        copy=ACCOUNT_DELETION_COPY[language],
    )


@auth_bp.post("/refresh")
@on_exception(statusCode=401)
def refresh():
    if "Refresh" in request.headers:
        token = request.headers.get("Refresh", "")

    data = decode_token(token)
    
    userId = data.get("user_id")
    if userId is None:
        return "", 401

    user = UserDataHandler.get_user_by_id(userId)
    if user is None:
        return "", 401

    orgId = OrganizationDataHandler.get_user_org_id(userId)
    if orgId is None:
        return (
            create_auth_response(*create_tokens(user.id, None), user),
            200,
        )

    set_tenant(orgId)
    permissions = UserDataHandler.get_user_permissions(userId=userId)
    orgStatus = OrganizationDataHandler.get_access_status(orgId)

    return (
        create_auth_response(*create_tokens(userId, orgId), user, orgStatus, permissions),
        200,
    )


@auth_bp.post("forgotten-password/request-code")
@input_middleware(LambdaBuilder(("email", EmailValidator())))
def request_code(email):
    user = UserDataHandler.get_user_by_email(email)
    if user is None:
        return jsonify({"email": InputError.EmailNotFound})

    result = AccountService.reset_password(email, g.language)
    return ("", 204) if result else (jsonify({"error": InputError.UnknownError}), 400)


@auth_bp.post("forgotten-password/validate-code")
@input_middleware(
    LambdaBuilder(("email", EmailValidator()), ("code", StringValidator()))
)
def validate_code(email, code):
    result = AccountService.is_password_code_valid(email, code)
    return ("", 204) if result else (jsonify({"error": InputError.UnknownError}), 400)


@auth_bp.post("forgotten-password/update")
@input_middleware(
    LambdaBuilder(
        ("email", EmailValidator()),
        ("code", StringValidator()),
        ("password", PasswordValidator()),
    )
)
def update(email, code, password):
    result = AccountService.is_password_code_valid(email, code)
    if not result:
        return jsonify({"error": InputError.UnknownError}), 400

    AccountService.update_password(email, password)
    return "", 204


email_verification_bp = Blueprint("email_verification", __name__, url_prefix="/email-verification")

@email_verification_bp.post("/request-code")
@input_middleware(LambdaBuilder(("email", EmailValidator())))
def request_email_validation(email: str):
    if not current_app.config.get("REQUIRE_EMAIL_VERIFICATION", True):
        return jsonify({"bypass": True}), 200

    result = AccountService.request_email_validation(email, g.language)
    return (jsonify({"bypass": False}), 200) if result else (jsonify({"error": InputError.UnknownError}), 400)


@email_verification_bp.post("/validate-code")
@input_middleware(LambdaBuilder(("email", StringValidator()), ("code", StringValidator())))
def validate_email_code(email, code):
    if not current_app.config.get("REQUIRE_EMAIL_VERIFICATION", True):
        return "", 204

    result = AccountService.is_email_code_valid(email, code)
    if not result:
        return jsonify({"error": InputError.UnknownError}), 400

    return "", 204


auth_bp.register_blueprint(email_verification_bp)
auth_bp.register_blueprint(account_bp)
