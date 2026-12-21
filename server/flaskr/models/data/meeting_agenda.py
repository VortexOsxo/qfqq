from dataclasses import dataclass
from datetime import datetime
from typing import Literal, TypeAlias

from flaskr.utils.time import time_to_json

MeetingAgendaStatus: TypeAlias = Literal[
    "draft", "planned", "ongoing", "canceled", "completed"
]

@dataclass(slots=True)
class MeetingAgenda:
    id: str
    number: int
    title: str
    goals: str
    status: MeetingAgendaStatus

    redactionDate: datetime
    meetingDate: datetime
    meetingLocation: str

    animatorId: str
    projectId: str

    participantsIds: list[str]
    themes: list[str]
    nextMeetingId: int | None = None

    def to_dict(self):
        return {
            "id": self.id,
            "number": self.number,
            "title": self.title,
            "goals": self.goals,
            "status": self.status,
            "redactionDate": time_to_json(self.redactionDate),
            "meetingDate": time_to_json(self.meetingDate),
            "meetingLocation": self.meetingLocation,
            "animatorId": self.animatorId,
            "participantsIds": self.participantsIds or [],
            "themes": self.themes or [],
            "projectId": self.projectId,
            "nextMeetingId": self.nextMeetingId,
        }
