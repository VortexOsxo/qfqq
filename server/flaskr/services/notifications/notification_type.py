from enum import Enum
from datetime import timedelta

class NotificationType(Enum):
    MeetingStart = 'MeetingStart' # Should be called MeetingRemainder
    MeetingStarted = 'MeetingStarted' # Called when the meeting is started
    DecisionDue = 'DecisionDue'
    ChatMessageSent = 'ChatMessageSent'

DEFAULT_NOTIFICATION_OFFSETS = {
    NotificationType.DecisionDue.value: (timedelta(hours=16), True),
    NotificationType.MeetingStarted.value: (timedelta(0), True),
    NotificationType.MeetingStart.value: (timedelta(minutes=15), True),
    NotificationType.ChatMessageSent.value: (timedelta(0), True)
}