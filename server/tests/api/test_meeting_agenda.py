from datetime import datetime, timezone

from flaskr.services.notifications.notification_type import NotificationType
from flaskr.database.handlers import NotificationDataHandler
from flaskr.database.postgres import read_query
from tests.api.utils import get_auth_headers
import pytest


def test_create_meeting_draft_success(client):
    headers = get_auth_headers(client)
    payload = {"title": "Test Meeting", "status": "draft"}
    response = client.post("/meeting-agendas", json=payload, headers=headers)
    assert response.status_code == 201
    assert response.get_json()["nextMeetingId"] is None


def test_meeting_agendas_include_next_meeting_id(client):
    headers = get_auth_headers(client)

    linked = client.get("/meeting-agendas/3", headers=headers)
    unlinked = client.get("/meeting-agendas/2", headers=headers)
    assert linked.status_code == 200
    assert linked.get_json()["nextMeetingId"] == 2
    assert unlinked.status_code == 200
    assert unlinked.get_json()["nextMeetingId"] is None

    for url in ("/meeting-agendas/", "/meeting-agendas/?participantId=2"):
        response = client.get(url, headers=headers)
        assert response.status_code == 200
        meetings = {meeting["id"]: meeting for meeting in response.get_json()}
        assert meetings[3]["nextMeetingId"] == 2
        assert meetings[2]["nextMeetingId"] is None


def test_creating_followup_exposes_id_on_previous_meeting(client):
    headers = get_auth_headers(client)
    response = client.post(
        "/meeting-agendas",
        json={"title": "Follow-up", "status": "draft", "previousMeetingId": 1},
        headers=headers,
    )
    assert response.status_code == 201
    new_meeting = response.get_json()
    assert new_meeting["nextMeetingId"] is None

    previous = client.get("/meeting-agendas/1", headers=headers)
    assert previous.status_code == 200
    assert previous.get_json()["nextMeetingId"] == new_meeting["id"]


def test_create_meeting_draft_missing_title(client):
    headers = get_auth_headers(client)
    payload = {"status": "draft"}
    response = client.post("/meeting-agendas", json=payload, headers=headers)
    assert response.status_code == 400
    assert "title" in response.get_json()


@pytest.mark.parametrize(
    "meeting_date",
    [
        None,
        "",
        "not-a-date",
        "2026-03-07T15:37:06",
        "2026-03-07T15:37:06-05:00",
    ],
)
def test_create_planned_meeting_rejects_missing_or_invalid_date(client, meeting_date):
    headers = get_auth_headers(client)
    payload = {
        "title": "Invalid Planned Meeting",
        "status": "planned",
        "goals": "Discuss X",
        "meetingLocation": "Room A",
        "animatorId": 1,
        "participantsIds": [1],
        "themes": [],
    }
    if meeting_date is not None:
        payload["meetingDate"] = meeting_date

    response = client.post("/meeting-agendas", json=payload, headers=headers)

    assert response.status_code == 400
    assert "meetingDate" in response.get_json()


@pytest.mark.parametrize(
    "meeting_date",
    [
        "",
        "not-a-date",
        "2026-03-07T15:37:06",
        "2026-03-07T15:37:06-05:00",
    ],
)
@pytest.mark.parametrize("status", ["draft", "canceled"])
def test_create_draft_or_canceled_meeting_rejects_invalid_supplied_date(
    client, status, meeting_date
):
    headers = get_auth_headers(client)
    payload = {"title": f"{status.title()} Meeting", "status": status}
    if status == "canceled":
        payload.update(
            {
                "meetingLocation": "Room A",
                "animatorId": 1,
                "participantsIds": [1],
                "themes": [],
            }
        )
    payload["meetingDate"] = meeting_date

    response = client.post("/meeting-agendas", json=payload, headers=headers)

    assert response.status_code == 400
    assert "meetingDate" in response.get_json()


def test_create_meeting_cancelled_success(client):
    headers = get_auth_headers(client)
    payload = {
        "title": "Canceled Meeting",
        "status": "canceled",
        "goals": "Discuss X",
        "meetingDate": "2026-03-07T15:37:06+00:00",
        "meetingLocation": "Room A",
        "animatorId": 1,
        "participantsIds": [1, 2],
        "themes": [],
        "projectId": 1,
    }
    response = client.post("/meeting-agendas", json=payload, headers=headers)
    assert response.status_code == 201


def test_put_planned_meeting_updates_notification_time_and_recipients(client):
    headers = get_auth_headers(client)
    payload = {
        "title": "Planned Meeting",
        "status": "planned",
        "goals": "Discuss X",
        "meetingDate": "2026-10-20T15:00:00+00:00",
        "meetingLocation": "Room A",
        "animatorId": 1,
        "participantsIds": [2, 3],
        "themes": [],
        "projectId": 1,
    }
    create_response = client.post("/meeting-agendas", json=payload, headers=headers)
    assert create_response.status_code == 201
    meeting_id = create_response.get_json()["id"]

    updated_payload = {
        **payload,
        "id": meeting_id,
        "meetingDate": "2026-10-22T16:30:00+00:00",
        "participantsIds": [3, 4],
    }
    update_response = client.put(
        "/meeting-agendas",
        json=updated_payload,
        headers=headers,
    )

    assert update_response.status_code == 204
    target_rows = read_query(
        """
        SELECT id, eventAt::date FROM public.notificationsTarget
        WHERE orgId = %s AND targetId = %s AND type = %s;
        """,
        (1, meeting_id, NotificationType.MeetingStart.value),
    )
    assert len(target_rows) == 1
    target_id, event_date = target_rows[0]
    assert event_date.isoformat() == "2026-10-22"
    assert read_query(
        "SELECT userId FROM public.notifications WHERE targetId = %s ORDER BY userId;",
        (target_id,),
    ) == [(1,), (3,), (4,)]


@pytest.mark.parametrize(
    "meeting_date",
    [
        None,
        "",
        "not-a-date",
        "2026-10-22T16:30:00",
        "2026-10-22T16:30:00-04:00",
    ],
)
def test_put_planned_meeting_rejects_missing_or_invalid_date(client, meeting_date):
    headers = get_auth_headers(client)
    payload = {
        "id": 1,
        "title": "Planned Meeting",
        "status": "planned",
        "goals": "Discuss X",
        "meetingLocation": "Room A",
        "animatorId": 1,
        "participantsIds": [1],
        "themes": [],
        "projectId": 1,
    }
    if meeting_date is not None:
        payload["meetingDate"] = meeting_date

    response = client.put("/meeting-agendas", json=payload, headers=headers)

    assert response.status_code == 400
    assert "meetingDate" in response.get_json()


@pytest.mark.parametrize("missing_field", ["goals", "meetingDate", "meetingLocation", "animatorId"])
def test_patch_draft_to_planned_rejects_missing_required_field(client, missing_field):
    headers = get_auth_headers(client)
    draft = {
        "title": "Incomplete Draft",
        "status": "draft",
        "meetingDate": "2026-10-20T15:00:00+00:00",
        "goals": "Discuss X",
        "meetingLocation": "Room A",
        "animatorId": 1,
        "participantsIds": [1],
        "themes": [],
    }
    del draft[missing_field]
    create_response = client.post("/meeting-agendas", json=draft, headers=headers)
    assert create_response.status_code == 201
    meeting_id = create_response.get_json()["id"]

    response = client.patch(
        f"/meeting-agendas/{meeting_id}/status",
        json={"status": "planned"},
        headers=headers,
    )

    assert response.status_code == 404
    assert missing_field in response.get_json()
    meeting_response = client.get(f"/meeting-agendas/{meeting_id}", headers=headers)
    assert meeting_response.status_code == 200
    assert meeting_response.get_json()["status"] == "draft"
    assert NotificationDataHandler.get_notification_targets(
        1, meeting_id, NotificationType.MeetingStart.value
    ) == []


def test_patch_draft_to_planned_accepts_utc_meeting_date(client):
    headers = get_auth_headers(client)
    create_response = client.post(
        "/meeting-agendas",
        json={
            "title": "Draft With Date",
            "status": "draft",
            "meetingDate": "2026-10-20T15:00:00+00:00",
            "goals": "Discuss X",
            "meetingLocation": "Room A",
            "animatorId": 1,
            "participantsIds": [1],
            "themes": [],
        },
        headers=headers,
    )
    assert create_response.status_code == 201
    meeting_id = create_response.get_json()["id"]

    response = client.patch(
        f"/meeting-agendas/{meeting_id}/status",
        json={"status": "planned"},
        headers=headers,
    )

    assert response.status_code == 204, response.get_json()
    meeting_response = client.get(f"/meeting-agendas/{meeting_id}", headers=headers)
    assert meeting_response.status_code == 200
    assert meeting_response.get_json()["status"] == "planned"
    assert len(NotificationDataHandler.get_notification_targets(
        1, meeting_id, NotificationType.MeetingStart.value
    )) == 1


def test_patch_meeting_status_to_ongoing_removes_meeting_start_notification(client):
    headers = get_auth_headers(client)
    payload = {
        "title": "Planned Meeting",
        "status": "planned",
        "goals": "Discuss X",
        "meetingDate": "2026-03-07T15:37:06+00:00",
        "meetingLocation": "Room A",
        "animatorId": 1,
        "participantsIds": [1, 2],
        "themes": [],
        "projectId": 1,
    }

    response = client.post("/meeting-agendas", json=payload, headers=headers)
    assert response.status_code == 201

    meeting = response.get_json()
    meeting_id = meeting["id"]

    jobs = NotificationDataHandler.get_notification_targets(1, meeting_id, NotificationType.MeetingStart.value)
    assert len(jobs) == 1

    patch_response = client.patch(
        f"/meeting-agendas/{meeting_id}/status",
        json={"status": "ongoing"},
        headers=headers,
    )
    assert patch_response.status_code == 204

    jobs_after = NotificationDataHandler.get_notification_targets(1, meeting_id, NotificationType.MeetingStart.value)
    assert len(jobs_after) == 0


def test_patch_meeting_status_to_canceled_removes_meeting_start_notification(client):
    headers = get_auth_headers(client)
    payload = {
        "title": "Planned Meeting",
        "status": "planned",
        "goals": "Discuss X",
        "meetingDate": "2026-03-07T15:37:06+00:00",
        "meetingLocation": "Room A",
        "animatorId": 1,
        "participantsIds": [1, 2],
        "themes": [],
        "projectId": 1,
    }

    response = client.post("/meeting-agendas", json=payload, headers=headers)
    assert response.status_code == 201

    meeting = response.get_json()
    meeting_id = meeting["id"]

    jobs = NotificationDataHandler.get_notification_targets(1, meeting_id, NotificationType.MeetingStart.value)
    assert len(jobs) == 1

    patch_response = client.patch(
        f"/meeting-agendas/{meeting_id}/status",
        json={"status": "canceled"},
        headers=headers,
    )
    assert patch_response.status_code == 204

    jobs_after = NotificationDataHandler.get_notification_targets(1, meeting_id, NotificationType.MeetingStart.value)
    assert len(jobs_after) == 0


def test_create_meeting_ongoing_success(client):
    headers = get_auth_headers(client)
    payload = {
        "title": "Test Meeting",
        "status": "ongoing",
        "goals": "Discuss X",
        "meetingDate": "2026-03-07T15:37:06+00:00",
        "meetingLocation": "Room A",
        "animatorId": 1,
        "participantsIds": [1, 2],
        "themes": [],
        "projectId": 1,
    }
    response = client.post("/meeting-agendas", json=payload, headers=headers)
    assert response.status_code == 201


def test_create_meeting_ongoing_no_project_success(client):
    headers = get_auth_headers(client)
    payload = {
        "title": "Test Meeting",
        "status": "ongoing",
        "goals": "Discuss X",
        "meetingDate": "2026-03-07T15:37:06+00:00",
        "meetingLocation": "Room A",
        "animatorId": 1,
        "participantsIds": [1, 2],
        "themes": [],
    }
    response = client.post("/meeting-agendas", json=payload, headers=headers)
    assert response.status_code == 201


def test_create_meeting_ongoing_missing_goals(client):
    headers = get_auth_headers(client)
    payload = {
        "title": "Test Meeting",
        "status": "ongoing",
        "meetingDate": "2026-03-07T15:37:06+00:00",
        "meetingLocation": "Room A",
        "animatorId": 1,
        "participantsIds": [1, 2],
        "themes": ["Tech"],
        "projectId": 1,
    }
    response = client.post("/meeting-agendas", json=payload, headers=headers)
    assert response.status_code == 400
    assert "goals" in response.get_json()


def test_create_meeting_ongoing_missing_animator(client):
    headers = get_auth_headers(client)
    payload = {
        "title": "Test Meeting",
        "status": "ongoing",
        "goals": "Discuss X",
        "meetingDate": "2026-03-07T15:37:06+00:00",
        "meetingLocation": "Room A",
        "participantsIds": [1],
        "themes": ["Tech"],
        "projectId": 1,
    }
    response = client.post("/meeting-agendas", json=payload, headers=headers)
    assert response.status_code == 400
    assert "animatorId" in response.get_json()


def test_create_meeting_ongoing_invalid_participants(client):
    headers = get_auth_headers(client)
    payload = {
        "title": "Test Meeting",
        "status": "ongoing",
        "goals": "Discuss X",
        "meetingDate": "2026-03-07T15:37:06+00:00",
        "meetingLocation": "Room A",
        "animatorId": 1,
        "participantsIds": "not_a_list",
        "themes": ["Tech"],
        "projectId": 1,
    }
    response = client.post("/meeting-agendas", json=payload, headers=headers)
    assert response.status_code == 400
    assert "participantsIds" in response.get_json()


def test_create_meeting_ongoing_invalid_project(client):
    headers = get_auth_headers(client)
    payload = {
        "title": "Test Meeting",
        "status": "ongoing",
        "goals": "Discuss X",
        "meetingDate": "2026-03-07T15:37:06+00:00",
        "meetingLocation": "Room A",
        "animatorId": 1,
        "participantsIds": [1],
        "themes": ["Tech"],
        "projectId": "not_an_id",
    }
    response = client.post("/meeting-agendas", json=payload, headers=headers)
    assert response.status_code == 400
    assert "projectId" in response.get_json()


def test_create_meeting_ongoing_not_found_project(client):
    headers = get_auth_headers(client)
    payload = {
        "title": "Test Meeting",
        "status": "ongoing",
        "goals": "Discuss X",
        "meetingDate": "2026-03-07T15:37:06+00:00",
        "meetingLocation": "Room A",
        "animatorId": 1,
        "participantsIds": [1],
        "themes": ["Tech"],
        "projectId": 125,
    }
    response = client.post("/meeting-agendas", json=payload, headers=headers)
    assert response.status_code == 400
    assert "projectId" in response.get_json()


def test_create_meeting_invalid_status(client):
    headers = get_auth_headers(client)
    payload = {
        "title": "Test Meeting",
        "status": "invalid_status",
        "goals": "Discuss X",
        "meetingDate": "2026-03-07T15:37:06+00:00",
        "meetingLocation": "Room A",
        "animatorId": 1,
        "participantsIds": [1],
        "themes": ["Tech"],
        "projectId": 1,
    }
    response = client.post("/meeting-agendas", json=payload, headers=headers)
    assert response.status_code == 400
    assert "status" in response.get_json()


def test_create_meeting_review(client):
    headers = get_auth_headers(client, user_id=2)
    payload = {
        "objective": 4,
        "smoothRunning": 5,
        "preparation": 3,
        "length": 4,
        "respect": 5,
        "comments": "Strong teamwork and clear follow-up",
        "isAnonymous": True
    }

    response = client.post("/meeting-agendas/3/reviews", json=payload, headers=headers)
    assert response.status_code == 201

    response = client.get("/meeting-agendas/3/reviews", headers=headers)
    assert response.status_code == 200
    reviews = response.get_json()

    assert len(reviews) == 1
    review = reviews[0]
    assert review["meetingId"] == 3
    assert review["userId"] == 2
    assert review["objective"] == 4
    assert review["smoothRunning"] == 5
    assert review["preparation"] == 3
    assert review["length"] == 4
    assert review["respect"] == 5
    assert review["comments"] == "Strong teamwork and clear follow-up"


def test_get_meeting_reviews_empty(client):
    headers = get_auth_headers(client)
    response = client.get("/meeting-agendas/1/reviews", headers=headers)

    assert response.status_code == 200
    assert response.get_json() == []
