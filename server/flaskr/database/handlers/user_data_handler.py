from psycopg import sql, errors

from ..postgres import read_query, write_query, get_db_access
from flaskr.models import User


class UserDataHandler:
    @classmethod
    def create_user(cls, firstName: str, lastName: str, email: str, passwordHash: str) -> User:
        try:
            with get_db_access() as conn:
                cur = conn.cursor()

                query = f"INSERT INTO public.users (firstName, lastName, passwordHash, email) values (%s, %s, %s, %s) RETURNING id;"
                params = (firstName, lastName, passwordHash, email)
                cur.execute(query, params)
                userId = cur.fetchone()[0]

                return User(userId, *params)
        except Exception as e:
            # TODO: Logging
            pass
        return None

    @classmethod
    def add_user_to_org(cls, userId, orgId, roleId=1):
        try:
            with get_db_access() as conn:
                cur = conn.cursor()

                query = "INSERT INTO public.memberships (userId, orgId) values (%s, %s);"
                params = (userId, orgId)
                cur.execute(query, params)

                cur.execute(
                    sql.SQL("SET search_path TO {}, public;").format(sql.Identifier(str(orgId)))
                )

                query = """
                    INSERT INTO usersRoles (userId, roleId) VALUES (%s, %s)
                    ON CONFLICT (userId) DO UPDATE SET roleId = EXCLUDED.roleId;
                """
                cur.execute(query, (userId, roleId))

                return True
        except Exception as e:
            pass
        return False

    @classmethod
    def get_users(cls, orgId: int):
        query = """
            SELECT u.* FROM public.users u
            JOIN public.memberships m ON u.id = m.userId
            WHERE m.orgId = %s;
        """
        users = read_query(query, (orgId,))
        return [User(*user) for user in users]

    @classmethod
    def get_all_users(cls):
        users = read_query("SELECT u.* FROM public.users u;")
        return [User(*user) for user in users]

    @classmethod
    def get_user_by_id(cls, id: int):
        query = f"SELECT * from users WHERE id = %s LIMIT 1;"
        params = (id,)
        users = read_query(query, params)
        return User(*users[0]) if users else None

    @classmethod
    def get_user_orgs(cls, userId: int):
        query = """
            SELECT o.id, o.slug, o.name FROM public.organizations o
            JOIN public.memberships m ON o.id = m.orgId
            WHERE m.userId = %s;
        """
        orgs = read_query(query, (userId,))
        return [org for org in orgs]

    @classmethod
    def get_user_by_email(cls, email: str):
        query = f"SELECT * from users WHERE email = %s LIMIT 1;"
        params = (email,)
        users = read_query(query, params)
        return User(*users[0]) if users else None

    @classmethod
    def update_user_password(cls, email: str, newPasswordHash: str):
        query = "UPDATE users SET passwordHash = %s WHERE email = %s"
        params = (newPasswordHash, email)
        write_query(query, params)

    @classmethod
    def get_users_role(cls):
        query = """
            SELECT ur.userId as userId, r.id as id, r.name FROM roles r
            JOIN usersRoles ur ON ur.roleId = r.id;
        """
        return [
            {"userId": r[0], "roleId": r[1], "roleName": r[2]}
            for r in read_query(query)
        ]

    @classmethod
    def update_user_role(cls, userId, roleId):
        query = "UPDATE usersRoles SET roleId = %s WHERE userId = %s;"
        try:
            write_query(query, (roleId, userId))
            return True
        except:
            return False

    @classmethod
    def get_user_role(cls, userId: int):
        query = """
            SELECT r.contribute, r.deleteContent, r.manageTeam 
            FROM roles r
            JOIN usersRoles ur ON ur.roleId = r.id
            WHERE ur.userId = %s;
        """
        result = read_query(query, (userId,))
        return result[0] if result else (False, False, False)

    @classmethod
    def get_user_role_id(cls, userId: int) -> int | None:
        query = "SELECT roleId FROM usersRoles WHERE userId = %s;"
        result = read_query(query, (userId,))
        return result[0][0] if result else None

    @classmethod
    def get_users_permissions(cls):
        query = """
            SELECT ur.userId, r.contribute, r.deleteContent, r.manageTeam FROM roles r
            JOIN usersRoles ur ON ur.roleId = r.id;
        """
        return read_query(query)

    @classmethod
    def get_user_permissions(cls, userId: int):
        result = None
        try:
            query = """
                SELECT r.contribute, r.deleteContent, r.manageTeam FROM roles r
                JOIN usersRoles ur ON ur.roleId = r.id WHERE userId = %s;
            """
            result = read_query(query, (userId,))
        except errors.UndefinedTable:
            result = None

        return result[0] if result else (False, False, False)

    @classmethod
    def upsert_user_fcm(cls, userId: int, fcm: str, locale: str = 'fr'):
        query = """
            INSERT INTO usersFCM (userId, FCM, locale) 
            VALUES (%s, %s, %s)
            ON CONFLICT (userId) 
            DO UPDATE SET fcm = EXCLUDED.FCM, locale = EXCLUDED.locale;
        """

        params = (userId, fcm, locale)
        write_query(query, params)

    @classmethod
    def get_user_fcm(cls, userId: int):
        query = "SELECT FCM, locale FROM usersFCM WHERE userId = %s;"
        params = (userId,)
        result = read_query(query, params)
        if not result:
            return None, 'fr'
        fcm, locale = result[0]
        return fcm, locale

    @classmethod
    def delete_no_org_user(cls, userId: int):
        orgIds = cls.get_user_orgs(userId)
        if orgIds:
            raise ValueError("User should not have any organization")

        with get_db_access() as conn:
            cur = conn.cursor()
            cur.execute("SET LOCAL search_path TO public;")

            cur.execute(
                "SELECT email FROM public.users WHERE id = %s FOR UPDATE;",
                (userId,),
            )
            account = cur.fetchone()
            if account is None:
                raise ValueError("User could not be found")

            email = account[0]

            cur.execute("DELETE FROM public.invitations WHERE email = %s;", (email,))
            cur.execute(
                "DELETE FROM public.emailVerificationRequests WHERE email = %s;",
                (email,),
            )
            cur.execute("DELETE FROM public.users WHERE id = %s;", (userId,))

    @classmethod
    def delete_user(cls, userId: int) -> bool:
        with get_db_access() as conn:
            cur = conn.cursor()
            cur.execute("SET LOCAL search_path TO public;")
            cur.execute(
                "SELECT email FROM public.users WHERE id = %s FOR UPDATE;",
                (userId,),
            )
            account = cur.fetchone()
            if account is None:
                return False

            email = account[0]
            cur.execute(
                "SELECT orgId FROM public.memberships WHERE userId = %s;",
                (userId,),
            )
            org_ids = [row[0] for row in cur.fetchall()]

            for org_id in org_ids:
                cur.execute(
                    sql.SQL("SET LOCAL search_path TO {}, public;").format(
                        sql.Identifier(str(org_id))
                    )
                )
                cur.execute(
                    """
                    WITH deleted_meetings AS (
                        SELECT id FROM meetings
                        WHERE animatorId = %s
                           OR projectId IN (
                               SELECT id FROM projects WHERE supervisorId = %s
                           )
                    )
                    UPDATE meetings SET nextMeetingId = NULL
                    WHERE nextMeetingId IN (SELECT id FROM deleted_meetings);
                    """,
                    (userId, userId),
                )
                cur.execute(
                    "DELETE FROM meetingsParticipants WHERE userId = %s;",
                    (userId,),
                )
                cur.execute(
                    "DELETE FROM meetingsReviews WHERE userId = %s;",
                    (userId,),
                )
                cur.execute(
                    "DELETE FROM decisionsAssistants WHERE userId = %s;",
                    (userId,),
                )
                cur.execute(
                    "DELETE FROM decisions WHERE responsibleId = %s;",
                    (userId,),
                )
                cur.execute(
                    "DELETE FROM projects WHERE supervisorId = %s;",
                    (userId,),
                )
                cur.execute(
                    "DELETE FROM meetings WHERE animatorId = %s;",
                    (userId,),
                )
                cur.execute("DELETE FROM usersRoles WHERE userId = %s;", (userId,))
                cur.execute("DELETE FROM usersFCM WHERE userId = %s;", (userId,))

            cur.execute(
                "DELETE FROM public.invitations WHERE email = %s;", (email,)
            )
            cur.execute(
                "DELETE FROM public.emailVerificationRequests WHERE email = %s;", (email,)
            )
            cur.execute("DELETE FROM public.users WHERE id = %s;", (userId,))
            return cur.rowcount == 1
