from datetime import datetime
from flaskr.database import MeetingDataHandler
from flaskr.models import MeetingAgenda, MeetingReview


def test_get_all_meeting_agendas(app):
    meetings = MeetingDataHandler.get_meeting_agendas()

    assert len(meetings) == 4
    assert all(isinstance(m, MeetingAgenda) for m in meetings)


def test_get_meeting_agenda_by_id(app):
    meeting = MeetingDataHandler.get_meeting_agenda(1)

    assert isinstance(meeting, MeetingAgenda)
    assert meeting.id == 1
    assert meeting.title == "Apollo Kickoff"
    assert meeting.goals == "Discuss scope and milestones"
    assert meeting.status == "planned"

    assert meeting.redactionDate.date().isoformat() == "2025-11-01"
    assert meeting.meetingDate.date().isoformat() == "2025-11-10"
    assert str(meeting.meetingLocation) == "Room 101"

    assert meeting.animatorId == 1
    assert meeting.projectId == 1

    assert meeting.participantsIds == [1, 3]


def test_get_meeting_agenda_with_themes(app):
    meeting = MeetingDataHandler.get_meeting_agenda(1)

    assert meeting.themes is not None
    assert "Scope" in meeting.themes
    assert "Timeline" in meeting.themes


def test_get_meetings_by_participant_alice(app):
    meetings = MeetingDataHandler.get_meetings_by_participant(1)

    assert len(meetings) == 2
    assert all(isinstance(m, MeetingAgenda) for m in meetings)

    titles = [m.title for m in meetings]
    assert "Apollo Kickoff" in titles
    assert "Design Sync" in titles


def test_create_meeting_with_participants_and_themes(app):
    meeting = MeetingDataHandler.create_meeting_agenda(
        title="Q1 Planning",
        goals="Plan Q1 initiatives",
        status="draft",
        redactionDate=datetime(2026, 1, 15),
        meetingDate=datetime(2026, 1, 20),
        meetingLocation="Room 301",
        animatorId=1,
        participantsIds=[1, 2],
        themes=["Budget", "Timeline"],
        projectId=1,
    )

    assert meeting is not None
    assert meeting.title == "Q1 Planning"
    assert meeting.status == "draft"
    assert meeting.participantsIds == [1, 2]
    assert meeting.themes == ["Budget", "Timeline"]


def test_get_newly_created_meeting(app):
    created_meeting = MeetingDataHandler.create_meeting_agenda(
        title="Retrospective",
        goals="Discuss what went well and what to improve",
        status="planned",
        redactionDate=datetime(2026, 2, 1),
        meetingDate=datetime(2026, 2, 5),
        meetingLocation="Zoom",
        animatorId=2,
        participantsIds=[1, 2, 3],
        themes=["Process", "Team Dynamics"],
        projectId=1,
    )

    assert created_meeting is not None

    fetched_meeting = MeetingDataHandler.get_meeting_agenda(created_meeting.id)

    assert fetched_meeting.title == "Retrospective"
    assert fetched_meeting.animatorId == 2
    assert len(fetched_meeting.participantsIds) == 3


def test_get_not_found_meeting(app):
    meeting = MeetingDataHandler.get_meeting_agenda(5)
    assert meeting is None


def test_get_not_found_meeting_by_participant(app):
    meetings = MeetingDataHandler.get_meetings_by_participant(10)
    assert len(meetings) == 0


def test_get_meeting_with_participants_names(app):
    meeting, participants = MeetingDataHandler.get_meeting_with_participants(3)

    assert meeting.title == "Sprint Review"
    assert meeting.nextMeetingId == 2

    assert len(participants) == 2
    assert "Bob Jones" in participants
    assert "Dave Wilson" in participants


def test_get_meeting_users_returns_all_users(app):
    users = MeetingDataHandler.get_meeting_users(1)

    assert users == [1, 3, 1]
    assert users.count(1) == 2

def test_get_meeting_users_returns_empty_for_missing_meeting(app):
    users = MeetingDataHandler.get_meeting_users(999)
    assert users == []

def test_update_meeting_status(app):
    result = MeetingDataHandler.update_meeting_status(3, 'planned')
    assert result

    meeting = MeetingDataHandler.get_meeting_agenda(3)
    assert meeting.status == 'planned'

def test_get_next_meeting_with_next(app):
    result = MeetingDataHandler.get_next_meeting(3)
    assert result.id == 2
    assert result.title == "Sprint Review 2"

def test_get_next_meeting_none(app):
    result = MeetingDataHandler.get_next_meeting(2)
    assert result is None


def test_create_and_get_meeting_review(app):
    MeetingDataHandler.create_review(
        meetingId=3,
        userId=2,
        objective=4,
        smoothRunning=5,
        preparation=3,
        length=4,
        respect=5,
        comments="Great collaboration",
    )

    reviews = MeetingDataHandler.get_meeting_reviews(3)

    assert len(reviews) == 1
    review = reviews[0]
    assert isinstance(review, MeetingReview)
    assert review.meetingId == 3
    assert review.userId == 2
    assert review.isAnonymous is False
    assert review.objective == 4
    assert review.smoothRunning == 5
    assert review.preparation == 3
    assert review.length == 4
    assert review.respect == 5
    assert review.comments == "Great collaboration"


def test_get_meeting_reviews_empty(app):
    reviews = MeetingDataHandler.get_meeting_reviews(1)
    assert reviews == []
