from flaskr.models import Notification, NotificationTarget, ScheduledNotification
from flaskr.database import set_tenant
from flaskr.database.handlers import UserDataHandler, ChatDataHandler

from ..notification_type import NotificationType

from datetime import timedelta, datetime, timezone

_STRINGS = {
    'en': { 'title': 'New chat message received' },
    'fr': { 'title': 'Nouveau message reçu' },
}


class ChatMessageSentNotificationHandler:
    type = NotificationType.ChatMessageSent.value

    def create(self, orgId, chatId: int, senderId: int, messageId: int) -> tuple[NotificationTarget, list[ScheduledNotification]]:
        target = NotificationTarget(
            id=0, orgId=orgId, targetId=messageId, type=self.type, eventAt=datetime.now(timezone.utc)
        )

        set_tenant(target.orgId)
        active_participants = ChatDataHandler.get_active_participants(chatId)

        notifications = [
            ScheduledNotification(
                id=0, userId=userId, targetId=target.id, nOffset=timedelta()
            )
            for userId in active_participants if userId != senderId
        ]
        return target, notifications

    def get_notification(self, target: NotificationTarget, scheduled: ScheduledNotification):
        set_tenant(target.orgId)
        userId = scheduled.userId

        token, locale = UserDataHandler.get_user_fcm(userId)
        if token is None:
            return None

        message = ChatDataHandler.get_message(target.targetId)
        if message is None: return None

        strings = _STRINGS.get(locale, _STRINGS["fr"])
        return Notification(
            token,
            strings["title"],
            message.content,
            data={"type": self.type, "id": str(target.targetId), "chatId": str(message.chatId)},
        )
