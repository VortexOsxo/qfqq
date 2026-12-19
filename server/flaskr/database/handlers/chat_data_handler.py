from flaskr.models import Message, ChatWithUpToDate, LastSeen
from ..postgres import get_db_access, read_query
from psycopg import sql

class ChatDataHandler:
    @classmethod
    def create_direct_chat(cls, chatName: str, userIds: list[int]) -> tuple[int, bool]:
        firstUserId, secondUserId = sorted(userIds)
        with get_db_access() as conn:
            cur = conn.cursor()
            cur.execute("SELECT pg_advisory_xact_lock(%s, %s);", (firstUserId, secondUserId))
            cur.execute(
                "SELECT c.id FROM chats c "
                "JOIN chatsUsers firstUser ON firstUser.chatId = c.id "
                "JOIN chatsUsers secondUser ON secondUser.chatId = c.id "
                "WHERE firstUser.userId = %s AND secondUser.userId = %s "
                "AND firstUser.leftAt IS NULL AND secondUser.leftAt IS NULL "
                "AND (SELECT COUNT(*) FROM chatsUsers WHERE chatId = c.id) = 2 "
                "ORDER BY c.id LIMIT 1;",
                (firstUserId, secondUserId),
            )
            existing = cur.fetchone()
            if existing:
                return existing[0], False

            cur.execute(
                "INSERT INTO chats (chatName) VALUES (%s) RETURNING id;",
                (chatName,),
            )
            chatId = cur.fetchone()[0]
            cur.executemany(
                "INSERT INTO chatsUsers (chatId, userId) VALUES (%s, %s);",
                [(chatId, userId) for userId in userIds],
            )
            return chatId, True

    @classmethod
    def create_chat(cls, chatName: str, userIds: list[int]) -> int:
        with get_db_access() as conn:
            cur = conn.cursor()
            cur.execute("INSERT INTO chats (chatName) VALUES (%s) RETURNING id;", (chatName,))
            chatId = cur.fetchone()[0]
            cur.executemany(
                "INSERT INTO chatsUsers (chatId, userId) VALUES (%s, %s);",
                [(chatId, userId) for userId in userIds],
            )
        return chatId

    @classmethod
    def get_user_chats(cls, userId: int) -> list[ChatWithUpToDate]:
        rows = read_query(
            "SELECT c.id, c.chatName, "
            "ARRAY(SELECT p.userId FROM chatsUsers p WHERE p.chatId = c.id ORDER BY p.userId), "
            "cu.lastReadMessageId IS NOT DISTINCT FROM latest.id "
            "FROM chats c "
            "JOIN chatsUsers cu ON cu.chatId = c.id "
            "LEFT JOIN LATERAL ("
            "  SELECT m.id, m.sentAt FROM messages m "
            "  WHERE m.chatId = c.id "
            "  ORDER BY m.sentAt DESC, m.id DESC "
            "  LIMIT 1"
            ") latest ON TRUE "
            "WHERE cu.userId = %s AND cu.leftAt IS NULL "
            "ORDER BY latest.sentAt DESC NULLS LAST, "
            "latest.id DESC NULLS LAST, c.id;",
            (userId,),
        )
        return [ChatWithUpToDate(*row) for row in rows]

    @classmethod
    def get_message(cls, messageId: int) -> Message | None:
        query = "SELECT m.id, m.chatId, m.senderId, m.content, m.sentAt FROM messages m WHERE m.id = %s;"
        results = read_query(query, (messageId,))
        return Message(*results[0]) if results else None

    @classmethod
    def leave_chat(cls, chatId: int, userId: int) -> bool:
        with get_db_access() as conn:
            result = conn.execute(
                "UPDATE chatsUsers SET leftAt = NOW() "
                "WHERE chatId = %s AND userId = %s AND leftAt IS NULL "
                "AND (SELECT COUNT(*) FROM chatsUsers participants WHERE participants.chatId = %s) <> 2;",
                (chatId, userId, chatId),
            )
            if result.rowcount:
                return True
            blocked = conn.execute(
                "SELECT 1 FROM chatsUsers WHERE chatId = %s AND userId = %s AND leftAt IS NULL "
                "AND (SELECT COUNT(*) FROM chatsUsers participants WHERE participants.chatId = %s) = 2;",
                (chatId, userId, chatId),
            ).fetchone()
            return blocked is None

    @classmethod
    def is_active_participant(cls, chatId: int, userId: int) -> bool:
        return bool(read_query(
            "SELECT 1 FROM chatsUsers WHERE chatId = %s AND userId = %s AND leftAt IS NULL;",
            (chatId, userId),
        ))

    @classmethod
    def get_active_participants(cls, chatId, orgId=None) -> list[int]:
        query = "SELECT userId from chatsUsers WHERE chatId = %s AND leftAt IS NULL;"

        with get_db_access() as conn:
            cur = conn.cursor()

            if orgId is not None:
                cur.execute(sql.SQL("SET search_path TO {}, public;").format(sql.Identifier(str(orgId))))

            cur.execute(query, (chatId,))
            results = cur.fetchall()

        return [result[0] for result in results]

    @classmethod
    def send_message(cls, chatId: int, senderId: int, content: str) -> Message:
        if not cls.is_active_participant(chatId, senderId):
            raise ValueError("Sender is not an active participant in this chat")

        with get_db_access() as conn:
            insert_query = "INSERT INTO messages (chatId, senderId, content) VALUES (%s, %s, %s) RETURNING id, sentAt;"
            cur = conn.execute(insert_query, (chatId, senderId, content))
            id, sentAt = cur.fetchone()
        return Message(id=id, chatId=chatId, senderId=senderId, content=content, sentAt=sentAt)


    @classmethod
    def get_messages(cls, chatId: int, offset: int, limit: int) -> list[Message]:
        if offset < 0 or limit < 0:
            raise ValueError("Offset and limit must be non-negative")

        rows = read_query(
            "SELECT id, chatId, senderId, content, sentAt FROM messages "
            "WHERE chatId = %s ORDER BY sentAt DESC, id DESC LIMIT %s OFFSET %s;",
            (chatId, limit, offset),
        )
        return [Message(*row) for row in rows]

    @classmethod
    def get_user_last_seen_message(cls, userId, chatId):
        query = "SELECT m.id, m.sentAt FROM messages m "\
                "JOIN chatsUsers cu "\
                "ON cu.lastReadMessageId = m.id AND cu.chatId = m.chatId "\
                "WHERE cu.userId = %s AND cu.chatId = %s;"
        params = (userId, chatId)
        result = read_query(query, params)
        return LastSeen(*result[0]) if result else None

    @classmethod
    def update_last_seen_message(cls, chatId: int, userId: int, messageId: int) -> None:
        with get_db_access() as conn:
            result = conn.execute(
                "UPDATE chatsUsers cu SET lastReadMessageId = m.id FROM messages m "
                "WHERE cu.chatId = %s AND cu.userId = %s AND cu.leftAt IS NULL "
                "AND m.id = %s AND m.chatId = cu.chatId "
                "AND (cu.lastReadMessageId IS NULL OR EXISTS ("
                "  SELECT 1 FROM messages previous "
                "  WHERE previous.id = cu.lastReadMessageId "
                "  AND (m.sentAt > previous.sentAt OR "
                "       (m.sentAt = previous.sentAt AND m.id > previous.id))"
                "));",
                (chatId, userId, messageId),
            )
            if not result.rowcount:
                valid_update = conn.execute(
                    "SELECT 1 FROM chatsUsers cu "
                    "JOIN messages m ON m.chatId = cu.chatId AND m.id = %s "
                    "WHERE cu.chatId = %s AND cu.userId = %s AND cu.leftAt IS NULL;",
                    (messageId, chatId, userId),
                ).fetchone()
                if not valid_update:
                    raise ValueError("Inactive participant or message not found in this chat")

    @classmethod
    def get_unseen_messages(cls, chatId: int, userId: int, limit: int):
        if limit < 0:
            raise ValueError("Limit must be non-negative")

        if not cls.is_active_participant(chatId, userId):
            return [], None

        lastSeen = cls.get_user_last_seen_message(chatId=chatId, userId=userId)
        
        if lastSeen is not None:
            params = (chatId, lastSeen.sentAt, lastSeen.messageId, limit)
        else: params = (chatId, limit)

        query = (
            "SELECT m.id, m.chatId, m.senderId, m.content, m.sentAt "
            "FROM messages m WHERE m.chatId = %s "
            + ("AND (m.sentAt, m.id) > (%s, %s) " if lastSeen is not None else "")
            + "ORDER BY m.sentAt DESC, m.id DESC LIMIT %s;"
        )
        rows = read_query(query, params)
        return [Message(*row) for row in rows], lastSeen
