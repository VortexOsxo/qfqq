import pytest

from flaskr.database import ChatDataHandler
from flaskr.database.postgres import read_query, write_query
from tests.api.utils import get_auth_headers


@pytest.fixture
def chat_id():
    return ChatDataHandler.create_chat("Test chat", [1, 2, 4])


@pytest.fixture
def chat_messages(chat_id):
    first = ChatDataHandler.send_message(chat_id, 1, "First")
    second = ChatDataHandler.send_message(chat_id, 2, "Second")
    return first, second


def test_create_chat_adds_creator_and_participants(client):
    response = client.post(
        "/chats", json={"chatName": "Test chat", "userIds": [2, 3]}, headers=get_auth_headers(client)
    )
    assert response.status_code == 201
    chat_id = response.json["id"]
    assert response.json == {
        "id": chat_id, "chatName": "Test chat", "userIds": [1, 2, 3], "isUpToDate": True
    }
    assert read_query(
        "SELECT userId FROM chatsUsers WHERE chatId = %s ORDER BY userId;",
        (chat_id,),
    ) == [(1,), (2,), (3,)]
    assert read_query("SELECT chatName FROM chats WHERE id = %s;", (chat_id,)) == [("Test chat",)]
    response = client.get("/chats", headers=get_auth_headers(client))
    assert response.json == [
        {"id": chat_id, "chatName": "Test chat", "userIds": [1, 2, 3], "isUpToDate": True}
    ]


def test_direct_chat_reuses_existing_chat_for_both_users(client):
    legacy_id = ChatDataHandler.create_chat("Named chat", [1, 2])
    message = ChatDataHandler.send_message(legacy_id, 1, "Hello")
    ChatDataHandler.update_last_seen_message(legacy_id, 2, message.id)
    first = client.post(
        "/chats", json={"chatName": "Bob", "userIds": [2]},
        headers=get_auth_headers(client, user_id=1),
    )
    second = client.post(
        "/chats", json={"chatName": "Alice", "userIds": [1]},
        headers=get_auth_headers(client, user_id=2),
    )
    assert first.status_code == 200
    assert second.status_code == 200
    assert first.json["id"] == second.json["id"] == legacy_id
    assert set(first.json["userIds"]) == {1, 2}
    assert set(second.json["userIds"]) == {1, 2}
    assert first.json["isUpToDate"] is False
    assert second.json["isUpToDate"] is True
    assert first.json["chatName"] == second.json["chatName"] == "Named chat"
    assert read_query("SELECT COUNT(*) FROM chats;") == [(1,)]


def test_direct_chat_list_contains_participants_for_both_users(client):
    response = client.post(
        "/chats", json={"chatName": "Bob", "userIds": [2]},
        headers=get_auth_headers(client),
    )
    assert response.status_code == 201
    chat_id = response.json["id"]
    assert set(response.json["userIds"]) == {1, 2}
    for user_id in (1, 2):
        response = client.get("/chats", headers=get_auth_headers(client, user_id=user_id))
        assert response.json == [
            {"id": chat_id, "chatName": "direct-chat", "userIds": [1, 2], "isUpToDate": True}
        ]


def test_three_person_chat_remains_a_group_if_someone_left(client):
    group_id = ChatDataHandler.create_chat("Group name", [1, 2, 3])
    assert ChatDataHandler.leave_chat(group_id, 3)
    response = client.post(
        "/chats", json={"chatName": "Bob", "userIds": [2]},
        headers=get_auth_headers(client),
    )
    assert response.status_code == 201
    assert response.json["id"] != group_id
    assert client.get("/chats", headers=get_auth_headers(client)).json == [
        {"id": group_id, "chatName": "Group name", "userIds": [1, 2, 3], "isUpToDate": True},
        {"id": response.json["id"], "chatName": "direct-chat", "userIds": [1, 2], "isUpToDate": True},
    ]


@pytest.mark.parametrize("inactive_other", [False, True])
def test_cannot_leave_two_person_chat(client, inactive_other):
    chat_id = ChatDataHandler.create_chat("Chat", [1, 2])
    if inactive_other:
        write_query("UPDATE chatsUsers SET leftAt = NOW() WHERE chatId = %s AND userId = %s;", (chat_id, 2))
    response = client.delete(
        f"/chats/{chat_id}/participants/me", headers=get_auth_headers(client)
    )
    assert response.status_code == 403
    assert ChatDataHandler.is_active_participant(chat_id, 1)


def test_create_chat_does_not_duplicate_creator(client):
    response = client.post(
        "/chats", json={"chatName": "Test chat", "userIds": [1]}, headers=get_auth_headers(client)
    )
    assert response.status_code == 201
    assert read_query(
        "SELECT userId FROM chatsUsers WHERE chatId = %s;", (response.json["id"],)
    ) == [(1,)]

def test_get_chats_returns_only_active_chats_for_user(client):
    active_chat_id = ChatDataHandler.create_chat("Active chat", [1, 2, 4])
    ChatDataHandler.create_chat("Other chat", [2])
    left_chat_id = ChatDataHandler.create_chat("Left chat", [1, 2, 4])
    ChatDataHandler.leave_chat(left_chat_id, 1)

    response = client.get("/chats", headers=get_auth_headers(client, user_id=1))

    assert response.status_code == 200
    assert response.json == [
        {"id": active_chat_id, "chatName": "Active chat", "userIds": [1, 2, 4], "isUpToDate": True}
    ]


def test_get_chats_requires_authentication(client):
    assert client.get("/chats").status_code == 401


@pytest.mark.parametrize(("sender_id", "spoofed_sender_id"), [(1, 2), (2, 1)])
def test_send_message_uses_authenticated_sender(client, chat_id, sender_id, spoofed_sender_id):
    response = client.post(
        f"/chats/{chat_id}/messages",
        json={"content": "Hello", "senderId": spoofed_sender_id},
        headers=get_auth_headers(client, user_id=sender_id),
    )
    assert response.status_code == 201
    assert response.json["senderId"] == sender_id
    assert response.json["chatId"] == chat_id
    assert response.json["content"] == "Hello"
    assert response.json["sentAt"]


@pytest.mark.parametrize(
    ("query", "expected_index"),
    [("offset=0&limit=1", 1), ("offset=1&limit=1", 0), ("limit=0", None)],
)
def test_get_messages_pagination(client, chat_id, chat_messages, query, expected_index):
    response = client.get(
        f"/chats/{chat_id}/messages?{query}", headers=get_auth_headers(client)
    )
    assert response.status_code == 200
    expected_ids = [] if expected_index is None else [chat_messages[expected_index].id]
    assert [message["id"] for message in response.json] == expected_ids


def test_leave_chat_marks_participant_as_left(client, chat_id):
    response = client.delete(
        f"/chats/{chat_id}/participants/me", headers=get_auth_headers(client)
    )
    assert response.status_code == 204
    assert read_query(
        "SELECT leftAt IS NOT NULL FROM chatsUsers WHERE chatId = %s AND userId = %s;",
        (chat_id, 1),
    ) == [(True,)]


@pytest.mark.parametrize("methodCode", [("post", 403), ("delete", 204)])
def test_former_participant_cannot_access_chat(client, chat_id, methodCode):
    method, statusCode = methodCode

    ChatDataHandler.leave_chat(chat_id, 1)
    url = f"/chats/{chat_id}/participants/me" if method == "delete" else f"/chats/{chat_id}/messages"
    kwargs = {"headers": get_auth_headers(client)}
    if method == "post":
        kwargs["json"] = {"content": "No"}
    response = getattr(client, method)(url, **kwargs)
    assert response.status_code == statusCode

def test_former_participant_cannot_read_messages(client, chat_id, chat_messages):
    ChatDataHandler.leave_chat(chat_id, 1)
    response = client.get(
        f"/chats/{chat_id}/messages", headers=get_auth_headers(client, user_id=1)
    )
    assert response.status_code == 403


def test_nonparticipant_cannot_read_messages(client, chat_id, chat_messages):
    response = client.get(
        f"/chats/{chat_id}/messages", headers=get_auth_headers(client, user_id=3)
    )
    assert response.status_code == 403


def test_leaving_preserves_messages_for_remaining_participant(client, chat_id, chat_messages):
    ChatDataHandler.leave_chat(chat_id, 1)
    response = client.get(
        f"/chats/{chat_id}/messages", headers=get_auth_headers(client, user_id=2)
    )
    assert response.status_code == 200
    assert [message["id"] for message in response.json] == [
        chat_messages[1].id, chat_messages[0].id
    ]


@pytest.mark.parametrize("user_ids", [None, "2", [True], [0], [1, 1], [999]])
def test_create_chat_rejects_invalid_participants(client, user_ids):
    response = client.post(
        "/chats", json={"chatName": "Test chat", "userIds": user_ids}, headers=get_auth_headers(client)
    )
    assert response.status_code == 400
    assert "userIds" in response.json


def test_create_chat_rejects_users_outside_organization(client):
    write_query("DELETE FROM public.memberships WHERE userId = %s AND orgId = %s;", (2, 1))
    response = client.post(
        "/chats", json={"chatName": "Test chat", "userIds": [2]}, headers=get_auth_headers(client)
    )
    assert response.status_code == 400
    assert read_query("SELECT id FROM chats;") == []


@pytest.mark.parametrize(("chat_name", "status_code"), [
    ("", 400),
    ("x", 201),
    ("x" * 400, 201),
    ("x" * 401, 400),
])
def test_create_chat_name_length(client, chat_name, status_code):
    response = client.post(
        "/chats",
        json={"chatName": chat_name, "userIds": [2, 3]},
        headers=get_auth_headers(client),
    )
    assert response.status_code == status_code
    if status_code == 201:
        assert read_query(
            "SELECT chatName FROM chats WHERE id = %s;", (response.json["id"],)
        ) == [(chat_name,)]
    else:
        assert "chatName" in response.json


@pytest.mark.parametrize("payload", [
    {"userIds": [2]},
    {"chatName": "   ", "userIds": [2]},
    {"chatName": 123, "userIds": [2]},
])
def test_create_chat_rejects_invalid_name(client, payload):
    response = client.post("/chats", json=payload, headers=get_auth_headers(client))
    assert response.status_code == 400
    assert "chatName" in response.json


def test_default_pagination_limits_messages(client, chat_id):
    for index in range(51):
        ChatDataHandler.send_message(chat_id, 1, str(index))

    response = client.get(f"/chats/{chat_id}/messages", headers=get_auth_headers(client))
    assert response.status_code == 200
    messages = response.json
    assert len(messages) == 50
    assert messages[0]["content"] == "50"
    assert messages[-1]["content"] == "1"


def test_get_messages_excludes_other_chats(client, chat_id):
    message = ChatDataHandler.send_message(chat_id, 1, "This chat")
    other_chat_id = ChatDataHandler.create_chat("Other chat", [1])
    ChatDataHandler.send_message(other_chat_id, 1, "Other chat")
    response = client.get(f"/chats/{chat_id}/messages", headers=get_auth_headers(client))
    assert response.status_code == 200
    assert [item["id"] for item in response.json] == [message.id]


def test_get_messages_requires_authentication(client, chat_id):
    assert client.get(f"/chats/{chat_id}/messages").status_code == 401


def test_unseen_messages_and_last_seen_are_per_user(client, chat_id, chat_messages):
    first, second = chat_messages
    user_one = get_auth_headers(client, user_id=1)
    user_two = get_auth_headers(client, user_id=2)
    unseen_url = f"/chats/{chat_id}/messages/unseen"
    marker_url = f"/chats/{chat_id}/participants/me/last-seen"

    response = client.get(unseen_url + "?limit=1", headers=user_one)
    assert response.status_code == 200
    assert [message["id"] for message in response.json['messages']] == [second.id]
    assert response.json["lastSeen"] is None

    response = client.put(
        marker_url, json={"messageId": first.id, "userId": 2}, headers=user_one
    )
    assert response.status_code == 204
    response = client.get(unseen_url, headers=user_one)
    assert [message["id"] for message in response.json['messages']] == [second.id]
    assert response.json["lastSeen"] == {
        "messageId": first.id,
        "sentAt": first.sentAt.isoformat(),
    }

    response = client.get(unseen_url, headers=user_two)
    assert [message["id"] for message in response.json['messages']] == [second.id, first.id]
    assert response.json["lastSeen"] is None

    assert client.put(marker_url, json={"messageId": second.id}, headers=user_one).status_code == 204
    assert client.get(unseen_url, headers=user_one).json['messages'] == []
    response = client.get(marker_url, headers=user_one)
    assert response.status_code == 200
    assert response.json == {
        "messageId": second.id,
        "sentAt": second.sentAt.isoformat(),
    }
    assert client.get(unseen_url + "?limit=0", headers=user_two).json['messages'] == []


def test_get_last_seen_message_returns_marker_for_authenticated_user(client, chat_id, chat_messages):
    first, _ = chat_messages
    headers = get_auth_headers(client, user_id=1)
    marker_url = f"/chats/{chat_id}/participants/me/last-seen"

    assert client.put(marker_url, json={"messageId": first.id}, headers=headers).status_code == 204

    response = client.get(marker_url, headers=headers)
    assert response.status_code == 200
    assert response.json == {"messageId": first.id, "sentAt": first.sentAt.isoformat()}


def test_get_last_seen_message_returns_null_when_unset(client, chat_id):
    response = client.get(
        f"/chats/{chat_id}/participants/me/last-seen",
        headers=get_auth_headers(client),
    )
    assert response.status_code == 200
    assert response.json is None


@pytest.mark.parametrize("query", ["limit=-1", "limit=nope", "limit=1.5", "limit=9223372036854775808"])
def test_unseen_messages_rejects_invalid_limit(client, chat_id, query):
    response = client.get(
        f"/chats/{chat_id}/messages/unseen?{query}", headers=get_auth_headers(client)
    )
    assert response.status_code == 400


@pytest.mark.parametrize("payload", [{}, {"messageId": None}, {"messageId": True},
                                      {"messageId": "1"}, {"messageId": 0},
                                      {"messageId": 2147483648}])
def test_last_seen_rejects_invalid_message_id(client, chat_id, payload):
    response = client.put(
        f"/chats/{chat_id}/participants/me/last-seen",
        json=payload, headers=get_auth_headers(client),
    )
    assert response.status_code == 400
    assert "messageId" in response.json


def test_last_seen_rejects_missing_or_other_chat_message(client, chat_id, chat_messages):
    other_chat_id = ChatDataHandler.create_chat("Other", [1])
    other_message = ChatDataHandler.send_message(other_chat_id, 1, "Other")
    url = f"/chats/{chat_id}/participants/me/last-seen"
    headers = get_auth_headers(client)

    for message_id in (other_message.id, 999999):
        response = client.put(url, json={"messageId": message_id}, headers=headers)
        assert response.status_code == 400

    assert [message["id"] for message in client.get(
        f"/chats/{chat_id}/messages/unseen", headers=headers
    ).json['messages']] == [chat_messages[1].id, chat_messages[0].id]


@pytest.mark.parametrize("user_id", [1, 3])
def test_unseen_and_last_seen_forbid_inactive_participants(client, chat_id, chat_messages, user_id):
    ChatDataHandler.leave_chat(chat_id, 1)
    headers = get_auth_headers(client, user_id=user_id)
    assert client.get(f"/chats/{chat_id}/messages/unseen", headers=headers).status_code == 403
    assert client.put(
        f"/chats/{chat_id}/participants/me/last-seen",
        json={"messageId": chat_messages[0].id}, headers=headers,
    ).status_code == 403


def test_unseen_and_last_seen_require_authentication(client, chat_id, chat_messages):
    assert client.get(f"/chats/{chat_id}/messages/unseen").status_code == 401
    assert client.put(
        f"/chats/{chat_id}/participants/me/last-seen",
        json={"messageId": chat_messages[0].id},
    ).status_code == 401


@pytest.mark.parametrize("methodCode", [("post", 403), ("delete", 204)])
def test_nonparticipant_cannot_access_chat(client, chat_id, methodCode):
    method, statusCode = methodCode

    url = f"/chats/{chat_id}/participants/me" if method == "delete" else f"/chats/{chat_id}/messages"
    kwargs = {"headers": get_auth_headers(client, user_id=3)}
    if method == "post":
        kwargs["json"] = {"content": "No"}
    assert getattr(client, method)(url, **kwargs).status_code == statusCode


def test_nonparticipant_cannot_read_missing_chat(client):
    response = client.get("/chats/999/messages", headers=get_auth_headers(client, user_id=3))
    assert response.status_code == 403


def test_participant_cannot_read_missing_chat(client, chat_id):
    response = client.get(
        f"/chats/{chat_id + 1000}/messages", headers=get_auth_headers(client, user_id=1)
    )
    assert response.status_code == 403


@pytest.mark.parametrize("query", [
    "offset=-1", "limit=-1", "offset=nope", "limit=1.5",
    "offset=9223372036854775808",
])
def test_invalid_pagination(client, query):
    chat_id = ChatDataHandler.create_chat("Test chat", [1])
    response = client.get(
        f"/chats/{chat_id}/messages?{query}", headers=get_auth_headers(client)
    )
    assert response.status_code == 400


@pytest.mark.parametrize("content", [None, "", "  ", 42])
def test_invalid_message_content(client, content):
    chat_id = ChatDataHandler.create_chat("Test chat", [1])
    response = client.post(
        f"/chats/{chat_id}/messages",
        json={"content": content},
        headers=get_auth_headers(client),
    )
    assert response.status_code == 400
    assert "content" in response.json
