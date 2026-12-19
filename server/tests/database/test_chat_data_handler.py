import psycopg
import pytest
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

from flaskr.database import ChatDataHandler, UserDataHandler
from flaskr.database.postgres import read_query, write_query
from flaskr.database.tenant_context import use_tenant
from flaskr.models import Message, ChatWithUpToDate, LastSeen


def test_create_chat_adds_participants(app):
    chat_id = ChatDataHandler.create_chat("Super Chat", [1, 2])

    assert read_query(
        "SELECT userId FROM chatsUsers WHERE chatId = %s ORDER BY userId;",
        (chat_id,),
    ) == [(1,), (2,)]


def test_create_chat_is_atomic_when_participant_is_invalid(app):
    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        ChatDataHandler.create_chat("Chat", [1, 999])
    assert read_query("SELECT id FROM chats;") == []


def test_is_active_participant(app):
    chat_id = ChatDataHandler.create_chat("Name", [1, 2, 4])
    ChatDataHandler.create_chat("Name", [3])
    ChatDataHandler.leave_chat(chat_id, 2)

    assert ChatDataHandler.is_active_participant(chat_id, 1) is True
    assert ChatDataHandler.is_active_participant(chat_id, 2) is False
    assert ChatDataHandler.is_active_participant(chat_id, 3) is False


def test_get_active_participants(app):
    chat_id = ChatDataHandler.create_chat("Name", [1, 2, 3])
    other_chat_id = ChatDataHandler.create_chat("Other chat", [2])
    ChatDataHandler.leave_chat(chat_id, 2)

    assert sorted(ChatDataHandler.get_active_participants(chat_id)) == [1, 3]
    assert ChatDataHandler.get_active_participants(other_chat_id) == [2]
    ChatDataHandler.leave_chat(chat_id, 1)
    ChatDataHandler.leave_chat(chat_id, 3)
    assert ChatDataHandler.get_active_participants(chat_id) == []


def test_send_and_paginate_messages(app):
    chat_id = ChatDataHandler.create_chat("Name", [1, 2])
    other_chat_id = ChatDataHandler.create_chat("Name", [1])
    first = ChatDataHandler.send_message(chat_id, 1, "First")
    second = ChatDataHandler.send_message(chat_id, 2, "Second")
    third = ChatDataHandler.send_message(chat_id, 1, "Third")
    ChatDataHandler.send_message(other_chat_id, 1, "Other chat")

    assert isinstance(first, Message)
    assert first.sentAt.tzinfo is not None
    assert first.to_dict()["content"] == "First"
    # Make the timestamp tie explicit so pagination also tests its ID tie-breaker.
    write_query(
        "UPDATE messages SET sentAt = %s WHERE chatId = %s;",
        (first.sentAt, chat_id),
    )
    assert [m.id for m in ChatDataHandler.get_messages(chat_id, 0, 2)] == [
        third.id, second.id
    ]
    assert [m.id for m in ChatDataHandler.get_messages(chat_id, 2, 2)] == [first.id]
    assert ChatDataHandler.get_messages(chat_id, 0, 0) == []
    assert ChatDataHandler.get_messages(chat_id, 10, 2) == []


def test_get_message_returns_message(app):
    chat_id = ChatDataHandler.create_chat("Name", [1, 2])
    sent = ChatDataHandler.send_message(chat_id, 2, "A message")

    message = ChatDataHandler.get_message(sent.id)

    assert message == sent


def test_get_message_returns_none_when_missing(app):
    assert ChatDataHandler.get_message(999999) is None


def test_get_messages_invalid():
    chat_id = ChatDataHandler.create_chat("Name", [1, 2])

    with pytest.raises(ValueError):
        ChatDataHandler.get_messages(chat_id, -1, 2)
    with pytest.raises(ValueError):
        ChatDataHandler.get_messages(chat_id, 0, -1)


@pytest.fixture
def unseen_chat(app):
    chat_id = ChatDataHandler.create_chat("Name", [1, 2])
    first = ChatDataHandler.send_message(chat_id, 1, "First")
    second = ChatDataHandler.send_message(chat_id, 2, "Second")
    third = ChatDataHandler.send_message(chat_id, 1, "Third")
    write_query(
        "UPDATE messages SET sentAt = %s WHERE chatId = %s;",
        (first.sentAt, chat_id),
    )
    write_query(
        "UPDATE chatsUsers SET lastReadMessageId = %s WHERE chatId = %s AND userId = %s;",
        (second.id, chat_id, 1),
    )
    return chat_id, first, second, third


def test_get_user_last_seen_message_without_messages(app):
    chat_id = ChatDataHandler.create_chat("Name", [1, 2])
    assert ChatDataHandler.get_user_last_seen_message(1, chat_id) == None


def test_get_user_last_seen_message_returns_latest_seen_message(app):
    chat_id = ChatDataHandler.create_chat("Name", [1, 2])
    _ = ChatDataHandler.send_message(chat_id, 1, "First")
    second = ChatDataHandler.send_message(chat_id, 2, "Second")
    last = ChatDataHandler.send_message(chat_id, 1, "Third")

    assert ChatDataHandler.get_user_last_seen_message(1, chat_id) == None
    ChatDataHandler.update_last_seen_message(chat_id, 1, second.id)
    assert ChatDataHandler.get_user_last_seen_message(1, chat_id) == LastSeen(second.id, second.sentAt)
    ChatDataHandler.update_last_seen_message(chat_id, 1, last.id)
    assert ChatDataHandler.get_user_last_seen_message(1, chat_id) == LastSeen(last.id, last.sentAt)


def test_get_unseen_messages_stops_at_seen_marker_with_tied_timestamps(unseen_chat):
    chat_id, _, _, third = unseen_chat
    messages, _ = ChatDataHandler.get_unseen_messages(chat_id, 1, 10)
    assert [m.id for m in messages] == [third.id]


def test_get_unseen_messages_without_marker_returns_all_in_chat(unseen_chat):
    chat_id, first, second, third = unseen_chat
    other_chat_id = ChatDataHandler.create_chat("Other", [2])
    ChatDataHandler.send_message(other_chat_id, 2, "Other")

    messages, lastSeen = ChatDataHandler.get_unseen_messages(chat_id, 2, 10)
    assert [m.id for m in messages] == [third.id, second.id, first.id]
    assert lastSeen is None


def test_get_unseen_messages_respects_limit(unseen_chat):
    chat_id, _, second, third = unseen_chat
    messages, _ = ChatDataHandler.get_unseen_messages(chat_id, 2, 2)
    assert [m.id for m in messages] == [third.id, second.id]


def test_get_unseen_messages_with_zero_limit(unseen_chat):
    chat_id, _, second, _ = unseen_chat
    messages, lastSeen = ChatDataHandler.get_unseen_messages(chat_id, 1, 0)
    assert messages == []
    assert lastSeen.messageId == second.id


def test_get_unseen_messages_for_non_participant(unseen_chat):
    chat_id, _, _, _ = unseen_chat
    messages, lastSeen = ChatDataHandler.get_unseen_messages(chat_id, 3, 10)
    assert messages == []
    assert lastSeen is None


def test_get_unseen_messages_when_latest_message_was_seen(unseen_chat):
    chat_id, _, _, third = unseen_chat
    write_query(
        "UPDATE chatsUsers SET lastReadMessageId = %s WHERE chatId = %s AND userId = %s;",
        (third.id, chat_id, 1),
    )
    messages, lastSeen = ChatDataHandler.get_unseen_messages(chat_id, 1, 10)
    assert messages == []
    assert lastSeen.messageId == third.id


def test_get_unseen_messages_orders_by_timestamp_before_id(unseen_chat):
    chat_id, first, _, third = unseen_chat
    write_query(
        "UPDATE chatsUsers SET lastReadMessageId = %s WHERE chatId = %s AND userId = %s;",
        (third.id, chat_id, 1),
    )
    write_query(
        "UPDATE messages SET sentAt = sentAt + INTERVAL '1 second' WHERE id = %s;",
        (first.id,),
    )
    messages, _ = ChatDataHandler.get_unseen_messages(chat_id, 1, 10)
    assert [m.id for m in messages] == [first.id]


def test_get_unseen_messages_rejects_negative_limit(unseen_chat):
    chat_id, _, _, _ = unseen_chat
    with pytest.raises(ValueError):
        ChatDataHandler.get_unseen_messages(chat_id, 1, -1)


def test_update_last_seen_message_updates_only_the_participant(unseen_chat):
    chat_id, first, second, third = unseen_chat

    ChatDataHandler.update_last_seen_message(chat_id, 1, third.id)

    messages, _ = ChatDataHandler.get_unseen_messages(chat_id, 1, 10)
    assert messages == []
    messages, _ = ChatDataHandler.get_unseen_messages(chat_id, 2, 10)
    assert [m.id for m in messages] == [third.id, second.id, first.id]


def test_update_last_seen_message_does_not_move_marker_backwards(unseen_chat):
    chat_id, first, second, third = unseen_chat

    ChatDataHandler.update_last_seen_message(chat_id, 1, third.id)
    ChatDataHandler.update_last_seen_message(chat_id, 1, second.id)
    ChatDataHandler.update_last_seen_message(chat_id, 1, first.id)

    assert ChatDataHandler.get_user_last_seen_message(1, chat_id) == LastSeen(
        third.id, first.sentAt
    )


def test_update_last_seen_message_orders_by_sent_at_before_id(unseen_chat):
    chat_id, first, _, third = unseen_chat
    write_query(
        "UPDATE messages SET sentAt = sentAt - INTERVAL '1 second' WHERE id = %s;",
        (third.id,),
    )
    write_query(
        "UPDATE chatsUsers SET lastReadMessageId = NULL WHERE chatId = %s AND userId = %s;",
        (chat_id, 1),
    )

    ChatDataHandler.update_last_seen_message(chat_id, 1, third.id)
    ChatDataHandler.update_last_seen_message(chat_id, 1, first.id)
    ChatDataHandler.update_last_seen_message(chat_id, 1, third.id)

    assert ChatDataHandler.get_user_last_seen_message(1, chat_id) == LastSeen(
        first.id, first.sentAt
    )


def test_update_last_seen_message_rejects_invalid_participant_or_message(unseen_chat):
    chat_id, _, second, third = unseen_chat
    other_chat_id = ChatDataHandler.create_chat("Other", [1])
    other_message = ChatDataHandler.send_message(other_chat_id, 1, "Other")

    for user_id, message_id in [(3, third.id), (1, other_message.id), (1, 999999)]:
        with pytest.raises(ValueError):
            ChatDataHandler.update_last_seen_message(chat_id, user_id, message_id)

    messages, _ = ChatDataHandler.get_unseen_messages(chat_id, 1, 10)
    assert [m.id for m in messages] == [third.id]
    assert read_query(
        "SELECT lastReadMessageId FROM chatsUsers WHERE chatId = %s AND userId = %s;",
        (chat_id, 1),
    ) == [(second.id,)]


def test_get_chats_happy_path():
    chatOneId = ChatDataHandler.create_chat("ChatOne", [1, 3])
    chatTwoId = ChatDataHandler.create_chat("ChatTwo", [2, 3])

    chats = ChatDataHandler.get_user_chats(3)

    assert chats == [
        ChatWithUpToDate(chatOneId, "ChatOne", [1, 3], True),
        ChatWithUpToDate(chatTwoId, "ChatTwo", [2, 3], True),
    ]

def test_get_chats_none(app):
    assert ChatDataHandler.get_user_chats(1) == []


def test_get_user_chats_excludes_other_users_chats(app):
    chat_id = ChatDataHandler.create_chat("User chat", [1, 2])
    ChatDataHandler.create_chat("Other chat", [2, 3])

    assert ChatDataHandler.get_user_chats(1) == [ChatWithUpToDate(chat_id, "User chat", [1, 2], True)]


def test_get_user_chats_orders_by_most_recent_activity(app):
    older_chat_id = ChatDataHandler.create_chat("Older", [1, 2])
    recent_chat_id = ChatDataHandler.create_chat("Recent", [1, 3])
    empty_chat_id = ChatDataHandler.create_chat("Empty", [1, 4])
    older_message = ChatDataHandler.send_message(older_chat_id, 2, "Older activity")
    recent_message = ChatDataHandler.send_message(recent_chat_id, 3, "Recent activity")
    write_query(
        "UPDATE messages SET sentAt = %s WHERE id = %s;",
        (older_message.sentAt, recent_message.id),
    )
    write_query(
        "UPDATE messages SET sentAt = sentAt + INTERVAL '1 second' WHERE id = %s;",
        (recent_message.id,),
    )

    assert ChatDataHandler.get_user_chats(1) == [
        ChatWithUpToDate(recent_chat_id, "Recent", [1, 3], False),
        ChatWithUpToDate(older_chat_id, "Older", [1, 2], False),
        ChatWithUpToDate(empty_chat_id, "Empty", [1, 4], True),
    ]


def test_get_user_chats_not_up_to_date(unseen_chat):
    chat_id, _, _, latest = unseen_chat

    assert ChatDataHandler.get_user_chats(1) == [ChatWithUpToDate(chat_id, "Name", [1, 2], False)]
    assert ChatDataHandler.get_user_chats(2) == [ChatWithUpToDate(chat_id, "Name", [1, 2], False)]

    ChatDataHandler.update_last_seen_message(chat_id, 2, latest.id)
    assert ChatDataHandler.get_user_chats(2) == [ChatWithUpToDate(chat_id, "Name", [1, 2], True)]
    assert ChatDataHandler.get_user_chats(1) == [ChatWithUpToDate(chat_id, "Name", [1, 2], False)]


def test_update_last_seen_message_rejects_former_participant(app):
    chat_id = ChatDataHandler.create_chat("Name", [1, 2, 3])
    message = ChatDataHandler.send_message(chat_id, 1, "Hello")
    ChatDataHandler.leave_chat(chat_id, 2)

    with pytest.raises(ValueError):
        ChatDataHandler.update_last_seen_message(chat_id, 2, message.id)


def test_leaving_preserves_messages_and_prevents_sending(app):
    chat_id = ChatDataHandler.create_chat("Name", [1, 2, 4])
    message = ChatDataHandler.send_message(chat_id, 1, "Hello")

    ChatDataHandler.leave_chat(chat_id, 1)

    assert [m.id for m in ChatDataHandler.get_messages(chat_id, 0, 10)] == [message.id]

    with pytest.raises(ValueError):
        ChatDataHandler.send_message(chat_id, 1, "After leaving")

    with pytest.raises(ValueError):
        ChatDataHandler.send_message(chat_id, 3, "Not a member")

    assert ChatDataHandler.send_message(chat_id, 2, "Still here").senderId == 2


def test_concurrent_direct_chat_creation_reuses_one_chat(app):
    barrier = Barrier(2)

    def create(user_ids):
        with use_tenant("1"):
            barrier.wait(timeout=10)
            return ChatDataHandler.create_direct_chat("Name", user_ids)

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(create, ([1, 2], [2, 1])))

    assert results[0][0] == results[1][0]
    assert sorted(result[1] for result in results) == [False, True]
    assert read_query("SELECT COUNT(*) FROM chats;") == [(1,)]


def test_deleting_account_removes_only_its_messages(app):
    chat_id = ChatDataHandler.create_chat("Name", [1, 2])
    ChatDataHandler.send_message(chat_id, 1, "Deleted account")
    other = ChatDataHandler.send_message(chat_id, 2, "Remaining account")

    assert UserDataHandler.delete_user(1)
    assert [m.id for m in ChatDataHandler.get_messages(chat_id, 0, 10)] == [other.id]

