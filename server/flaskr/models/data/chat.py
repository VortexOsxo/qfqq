from dataclasses import dataclass

@dataclass(slots=True, frozen=True)
class Chat:
    id: int
    name: str
    userIds: list[int]

    def to_dict(self):
        return {
            "id": self.id,
            "chatName": self.name,
            "userIds": self.userIds,
        }

@dataclass(slots=True, frozen=True)
class ChatWithUpToDate(Chat):
    isUpToDate: bool

    def to_dict(self):
        return super(ChatWithUpToDate, self).to_dict() | {"isUpToDate": self.isUpToDate}