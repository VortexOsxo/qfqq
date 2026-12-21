from datetime import timedelta
import pytest

from tests.api.utils import get_auth_headers
from flaskr.database.handlers.notification_offset_data_handler import NotificationOffsetDataHandler
from flaskr.services.notifications.notification_type import NotificationType
from flaskr.database.handlers import UserDataHandler


def test_admin_delete_no_org_user(client):
    user = UserDataHandler.create_user(
        "Deleted",
        "User",
        "deleted-user@example.com",
        "12345",
    )
    assert user is not None

    response = client.delete(
        f"/users/{user.id}",
        headers=get_auth_headers(client, user_id="admin"),
    )

    assert response.status_code == 204
    assert UserDataHandler.get_user_by_id(user.id) is None


def test_delete_no_org_user_requires_admin(client):
    response = client.delete(
        "/users/1",
        headers=get_auth_headers(client),
    )

    assert response.status_code == 401


def test_delete_user_rejects_user_in_organization(client):
    response = client.delete(
        "/users/1",
        headers=get_auth_headers(client, user_id="admin"),
    )

    assert response.status_code == 400
    assert UserDataHandler.get_user_by_id(1) is not None

def test_get_users_permissions(client):
    headers = get_auth_headers(client)
    response = client.get("/users/permissions", headers=headers)
    assert response.status_code == 200

    body = response.json
    assert body == [
        [1, True, True, True],
        [2, True, True, False],
        [3, True, False, False],
        [4, False, False, False],
    ]


def test_get_user_permissions(client):
    headers = get_auth_headers(client)
    response = client.get("/users/1/permissions", headers=headers)
    assert response.status_code == 200

    body = response.json
    assert body == [True, True, True]


def test_get_users_roles(client):
    headers = get_auth_headers(client, user_id=1)
    response = client.get("/users/roles", headers=headers)
    assert response.status_code == 200

    roles = response.get_json()
    assert roles == [
        {"roleId": 2, "roleName": "Admin", "userId": 1},
        {"roleId": 3, "roleName": "Manager", "userId": 2},
        {"roleId": 4, "roleName": "Contributor", "userId": 3},
        {"roleId": 5, "roleName": "Viewer", "userId": 4},
    ]


def test_update_user_notification_offset(client):
    headers = get_auth_headers(client, user_id=1)
    response = client.post(
        "/users/settings/notifications-offset",
        json={"type": "meeting_start", "offset": "900.0 seconds"},
        headers=headers,
    )

    assert response.status_code == 204


def test_update_user_notification_offset_is_active(client):
    headers = get_auth_headers(client, user_id=1)
    client.post(
        "/users/settings/notifications-offset",
        json={"type": "meeting_start", "offset": "900.0 seconds"},
        headers=headers,
    )

    response = client.patch(
        "/users/settings/notifications-offset/is-active",
        json={"type": "meeting_start", "isActive": False},
        headers=headers,
    )

    assert response.status_code == 204
    assert NotificationOffsetDataHandler.get_notification_offset(
        userId=1,
        type="meeting_start",
    ) == (timedelta(minutes=15), False)


def test_get_user_notification_offset(client):
    headers = get_auth_headers(client, user_id=1)
    client.post(
        "/users/settings/notifications-offset",
        json={"type": "meeting_start", "offset": "900.0 seconds"},
        headers=headers,
    )

    response = client.get(
        "/users/settings/notifications-offset/meeting_start",
        headers=headers,
    )

    assert response.status_code == 200
    body = response.get_json()
    assert body['type'] == 'meeting_start'
    assert body['offset'] == 15*60
    assert body['isActive']


def test_get_user_notifications_offset(client):
    headers = get_auth_headers(client, user_id=1)
    client.post(
        "/users/settings/notifications-offset",
        json={"type": "MeetingStart", "offset": "900.0 seconds"},
        headers=headers,
    )

    client.post(
        "/users/settings/notifications-offset",
        json={"type": "MeetingEnd", "offset": "600.0 seconds"},
        headers=headers,
    )

    response = client.get(
        "/users/settings/notifications-offset",
        headers=headers,
    )

    assert response.status_code == 200
    body = response.get_json()

    assert len(body) == 1 + len(NotificationType)

    assert body[0]['type'] == 'DecisionDue'
    assert body[0]['offset'] == 60*60*16
    assert body[0]['isActive']
    assert body[1]['type'] == 'MeetingStarted'
    assert body[1]['offset'] == 0
    assert body[1]['isActive']

@pytest.mark.parametrize(("offset", "expected"), [
    ("0.0 seconds", timedelta(0)),
    ("0.000001 seconds", timedelta(microseconds=1)),
    ("2678400.0 seconds", timedelta(days=31)),
])
def test_notification_offset_api_accepts_supported_seconds(client, offset, expected):
    response = client.post(
        "/users/settings/notifications-offset",
        json={"type": "meeting_start", "offset": offset},
        headers=get_auth_headers(client),
    )

    assert response.status_code == 204
    assert NotificationOffsetDataHandler.get_notification_offset(
        userId=1,
        type="meeting_start",
    ) == (expected, True)


def test_notification_offset_api_rejects_more_than_31_days(client):
    headers = get_auth_headers(client)
    initial = client.post(
        "/users/settings/notifications-offset",
        json={"type": "meeting_start", "offset": "900.0 seconds"},
        headers=headers,
    )
    assert initial.status_code == 204

    response = client.post(
        "/users/settings/notifications-offset",
        json={"type": "meeting_start", "offset": "2678400.000001 seconds"},
        headers=headers,
    )

    assert response.status_code == 400
    assert NotificationOffsetDataHandler.get_notification_offset(
        userId=1,
        type="meeting_start",
    ) == (timedelta(minutes=15), True)


@pytest.mark.parametrize("offset", [
    "15 minutes",
    "31 days",
    "-1 seconds",
    "1e3 seconds",
    "0.0000001 seconds",
    "1 seconds 1 seconds",
    "not-a-duration",
])
def test_notification_offset_api_rejects_invalid_interval(client, offset):
    response = client.post(
        "/users/settings/notifications-offset",
        json={"type": "meeting_start", "offset": offset},
        headers=get_auth_headers(client),
    )

    assert response.status_code == 400