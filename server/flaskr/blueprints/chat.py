from flask import Blueprint, g, jsonify, request

from flaskr.blueprints.before_request import login_required, on_exception
from flaskr.database import ChatDataHandler, UserDataHandler
from flaskr.errors import InputError
from flaskr.services.inputs import IntValidator, LambdaBuilder, StringValidator, TypedListValidator, input_middleware

from flaskr.services.notifications.notification_service import NotificationService
from flaskr.services.notifications.notification_type import NotificationType

chats_bp = Blueprint("chats", __name__, url_prefix="/chats")
chats_bp.before_request(login_required)


@chats_bp.get("")
def get_user_chats():
    chats = ChatDataHandler.get_user_chats(g.user_id)
    return jsonify([chat.to_dict() for  chat in chats])


@chats_bp.post("")
@input_middleware(
    LambdaBuilder(
        ("chatName", StringValidator(max_length=400)),
        ("userIds", TypedListValidator(IntValidator(min_value=1), unique_element=True)),
    )
)
def create_chat(chatName, userIds):
    users = {user.id: user for user in UserDataHandler.get_users(g.org_id)}
    if not set(userIds).issubset(users):
        return jsonify({"userIds": InputError.ObjectIdNotFound}), 400

    if g.user_id not in userIds:
        userIds = [g.user_id, *userIds]
    if len(userIds) == 2:
        chatId, created = ChatDataHandler.create_direct_chat("direct-chat", userIds)
    else:
        chatId = ChatDataHandler.create_chat(chatName, userIds)
        created = True
    chat = next(chat for chat in ChatDataHandler.get_user_chats(g.user_id) if chat.id == chatId)
    return jsonify(chat.to_dict()), 201 if created else 200


@chats_bp.delete("/<int:chatId>/participants/me")
def leave_chat(chatId):
    if not ChatDataHandler.leave_chat(chatId, g.user_id):
        return jsonify({"error": "Cannot leave a two-person chat"}), 403
    return "", 204


@chats_bp.post("/<int:chatId>/messages")
@input_middleware(LambdaBuilder(("content", StringValidator())))
@on_exception(statusCode=403)
def send_message(chatId, content):
    message = ChatDataHandler.send_message(chatId, g.user_id, content)
    ChatDataHandler.update_last_seen_message(chatId, g.user_id, message.id)
    NotificationService.add_notification(
        NotificationType.ChatMessageSent.value,
        orgId=g.org_id,
        chatId=chatId,
        senderId=g.user_id,
        messageId=message.id,
    )
    return jsonify(message.to_dict()), 201


@chats_bp.get("/<int:chatId>/messages")
def get_messages(chatId):
    if not ChatDataHandler.is_active_participant(chatId, g.user_id):
        return "", 403

    try:
        offset = int(request.args.get("offset", "0"))
        limit = int(request.args.get("limit", "50"))
    except ValueError:
        return jsonify({"error": "Offset and limit must be non-negative integers"}), 400

    if not (0 <= offset <= 2**63 - 1 and 0 <= limit <= 2**63 - 1):
        return jsonify({"error": "Offset and limit must be non-negative integers"}), 400

    messages = ChatDataHandler.get_messages(chatId, offset, limit)
    return jsonify([message.to_dict() for message in messages])

@chats_bp.get("/<int:chatId>/messages/unseen")
def get_unseen_messages(chatId):
    if not ChatDataHandler.is_active_participant(chatId, g.user_id):
        return "", 403

    try:
        limit = int(request.args.get("limit", "50"))
    except ValueError:
        return jsonify({"error": "Limit must be a non-negative integer"}), 400

    if not 0 <= limit <= 2**63 - 1:
        return jsonify({"error": "Limit must be a non-negative integer"}), 400

    messages, lastSeen = ChatDataHandler.get_unseen_messages(chatId, g.user_id, limit)
    return jsonify({
        "messages": [message.to_dict() for message in messages],
        "lastSeen": lastSeen.to_dict() if lastSeen is not None else None
    })


@chats_bp.put("/<int:chatId>/participants/me/last-seen")
@input_middleware(LambdaBuilder(("messageId", IntValidator(min_value=1, max_value=2**31 - 1))))
@on_exception(statusCode=400)
def update_last_seen_message(chatId, messageId):
    if not ChatDataHandler.is_active_participant(chatId, g.user_id):
        return "", 403

    ChatDataHandler.update_last_seen_message(chatId, g.user_id, messageId)
    return "", 204


@chats_bp.get("/<int:chatId>/participants/me/last-seen")
def get_last_seen_message(chatId):
    if not ChatDataHandler.is_active_participant(chatId, g.user_id):
        return "", 403

    lastSeen = ChatDataHandler.get_user_last_seen_message(g.user_id, chatId)
    return jsonify(lastSeen.to_dict() if lastSeen is not None else None)
