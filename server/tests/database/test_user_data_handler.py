import pytest

from flaskr.database import UserDataHandler
from flaskr.database.postgres import get_db_access
from flaskr.models import User


def test_create_user(app):
    user_created = UserDataHandler.create_user("John", "Doe", "user1@gmail.com", "12345")

    user = UserDataHandler.get_user_by_id(user_created.id)
    assert user == user_created

    assert isinstance(user, User)

    assert user.id == 5
    assert user.firstName == "John"
    assert user.lastName == "Doe"
    assert user.email == "user1@gmail.com"
    assert user.passwordHash == "12345"

    permissions = UserDataHandler.get_user_permissions(user.id)
    assert permissions == (False,)*3

def test_create_user_duplicate_email(app):
    user = UserDataHandler.create_user("Alice", "Smith", "alice@example.com", "StrongPassword!")

    assert user is None


def test_get_not_found_user_by_id(app):
    user = UserDataHandler.get_user_by_id(5)
    assert user is None


def test_get_not_found_user_by_email(app):
    user = UserDataHandler.get_user_by_email("hi@gmail.com")
    assert user is None

def test_get_permissions(app):
    permissions_user1 = UserDataHandler.get_user_permissions(1)
    assert permissions_user1 == (True, True, True)

    permissions_user3 = UserDataHandler.get_user_permissions(3)
    assert permissions_user3 == (True, False, False)

def test_update_role(app):
    UserDataHandler.update_user_role(3, 1)
    permissions = UserDataHandler.get_user_permissions(3)
    assert permissions == (True, True, True)

    UserDataHandler.update_user_role(3, 3)
    permissions = UserDataHandler.get_user_permissions(3)
    assert permissions == (True, True, False)

def test_get_user_role_id(app):
    roleId = UserDataHandler.get_user_role_id(3)
    assert roleId == 4

    UserDataHandler.update_user_role(3, 1)
    roleId = UserDataHandler.get_user_role_id(3)
    assert roleId == 1


def test_delete_no_org_user(app):
    user = UserDataHandler.create_user(
        "No",
        "Organization",
        "no-org@example.com",
        "12345",
    )
    assert user is not None

    with get_db_access() as conn:
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO public.invitations (orgId, email, roleId) VALUES (1, %s, 1);",
            (user.email,),
        )
        cur.execute(
            "INSERT INTO public.emailVerificationRequests (email, code) VALUES (%s, %s);",
            (user.email, "123456"),
        )

    UserDataHandler.delete_no_org_user(user.id)

    assert UserDataHandler.get_user_by_id(user.id) is None
    with get_db_access() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT 1 FROM public.invitations WHERE email = %s;",
            (user.email,),
        )
        assert cur.fetchone() is None
        cur.execute(
            "SELECT 1 FROM public.emailVerificationRequests WHERE email = %s;",
            (user.email,),
        )
        assert cur.fetchone() is None


def test_delete_no_org_user_rejects_user_in_org(app):
    with pytest.raises(ValueError, match="User should not have any organization"):
        UserDataHandler.delete_no_org_user(1)

    assert UserDataHandler.get_user_by_id(1) is not None


def test_delete_no_org_user_rejects_missing_user(app):
    with pytest.raises(ValueError, match="User could not be found"):
        UserDataHandler.delete_no_org_user(999)
