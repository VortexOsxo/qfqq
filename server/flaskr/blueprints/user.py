from datetime import timedelta
from decimal import Decimal

from flask import Blueprint, jsonify, g, request

from flaskr.database import UserDataHandler, RoleDataHandler, NotificationOffsetDataHandler
from flaskr.blueprints.before_request import login_required, admin_required, on_exception
from flaskr.blueprints.middlewares import permission_middleware, Permission
from flaskr.services.inputs import input_middleware, LambdaBuilder, RoleIdValidator, StringValidator, BooleanValidator, NotificationOffsetValidator

users_bp = Blueprint('users', __name__, url_prefix='/users')

@users_bp.before_request
def authorize_user_request():
    if request.endpoint in ('users.get_all_users', 'users.get_user_orgs', 'users.delete_user'):
        return admin_required()
    return login_required()

@users_bp.route('', methods=['GET'])
def get_users():
    users = UserDataHandler.get_users(g.org_id)
    return jsonify([user.to_dict() for user in users]), 200

@users_bp.get('/all')
def get_all_users():
    users = UserDataHandler.get_all_users()
    return jsonify([user.to_dict() for user in users]), 200

@users_bp.get("/<int:id>/orgs")
def get_user_orgs(id: int):
    orgs = UserDataHandler.get_user_orgs(id)
    return jsonify([{
        "id": org[0],
        "slug": org[1],
        "name": org[2],
    } for org in orgs]), 200

@users_bp.get("/permissions")
@permission_middleware(Permission.ManageTeam)
def get_users_permissions():
    return UserDataHandler.get_users_permissions(), 200

@users_bp.get("/roles")
@permission_middleware(Permission.ManageTeam)
def get_users_roles():
    return UserDataHandler.get_users_role(), 200

@users_bp.get("/<string:id>/permissions")
@permission_middleware(Permission.ManageTeam)
def get_user_permissions(id: str):
    return list(UserDataHandler.get_user_permissions(id)), 200


@users_bp.post("/settings/notifications-offset")
@input_middleware(LambdaBuilder(("type", StringValidator()), ("offset", NotificationOffsetValidator())))
def update_user_notification_offset(type, offset):
    microseconds = int(Decimal(offset.split()[0]) * 1_000_000)
    offset = timedelta(microseconds=microseconds)
    result = NotificationOffsetDataHandler.create_notification_offset(userId=g.user_id, type=type, offset=offset)
    return ("", 204) if result else ("", 400)

@users_bp.patch("/settings/notifications-offset/is-active")
@input_middleware(LambdaBuilder(("type", StringValidator()), ("isActive", BooleanValidator())))
def update_user_notification_is_active(type, isActive):
    NotificationOffsetDataHandler.update_is_active(userId=g.user_id, type=type, isActive=isActive)
    return "", 204

@users_bp.get("/settings/notifications-offset/<string:type>")
def get_user_notification_offset(type):
    offset, isActive = NotificationOffsetDataHandler.get_notification_offset(userId=g.user_id, type=type)
    return (jsonify({'type': type, 'offset': offset.total_seconds(), 'isActive': isActive}), 200) if offset is not None else ("", 404)


@users_bp.get("/settings/notifications-offset")
def get_user_notifications_offset():
    results = NotificationOffsetDataHandler.get_notification_offsets(userId=g.user_id)
    return (jsonify([{'type': result[0], 'offset': result[1][0].total_seconds(), 'isActive': result[1][1]} for result in results]), 200)


@users_bp.patch("/<int:userId>/role")
@permission_middleware(Permission.ManageTeam)
@input_middleware(LambdaBuilder(("roleId", RoleIdValidator())))
def update_permissions(userId: int, roleId: int):
    # Prevent self-lockout: block assigning yourself a role that removes
    # manageTeam, which would leave you with no way to recover.
    if userId == g.user_id:
        target_role = RoleDataHandler.get_role(roleId)
        if target_role is None or not target_role.manageTeam:
            return jsonify({"error": "self_lockout"}), 403

    UserDataHandler.update_user_role(userId, roleId)
    return "", 204

@users_bp.post('/<int:userId>/fcm')
@input_middleware(LambdaBuilder(("fcm", StringValidator()), ("locale", StringValidator())))
def update_fcm(userId:int, fcm: str, locale: str):
    # TODO: Why do we send a userID ?? just use g.user_id
    if (g.user_id != userId):
        return "", 403

    UserDataHandler.upsert_user_fcm(userId, fcm, locale)
    return "", 204

@users_bp.delete("/<int:userId>")
@on_exception()
def delete_user(userId):
    UserDataHandler.delete_no_org_user(userId)
    return "", 204