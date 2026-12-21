DROP TABLE IF EXISTS roles,
usersRoles,
usersFCM,
projects,
meetings,
meetingsReviews,
meetingsThemes,
meetingsParticipants,
decisions,
decisionsAssistants,
decisionEvents,
reportsConfigs,
messages,
chatsUsers,
chats CASCADE;

DROP TYPE IF EXISTS projectStatus,
meetingStatus,
decisionStatus CASCADE;

CREATE TYPE projectStatus AS ENUM ('inProgress', 'completed');

CREATE TYPE meetingStatus AS ENUM ('draft', 'planned', 'ongoing', 'canceled', 'completed');

CREATE TYPE decisionStatus AS ENUM ('inProgress', 'pending', 'cancelled', 'completed');

CREATE TABLE
  roles (
    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name TEXT UNIQUE NOT NULL,
    contribute BOOLEAN,
    deleteContent BOOLEAN,
    manageTeam BOOLEAN
  );

CREATE TABLE
  usersRoles (
    userId INTEGER PRIMARY KEY REFERENCES users (id),
    roleId INTEGER NOT NULL REFERENCES roles (id)
  );

CREATE TABLE 
  usersFCM (
    userId INTEGER REFERENCES users (id),
    FCM TEXT NOT NULL,
    locale TEXT NOT NULL DEFAULT 'fr',
    PRIMARY KEY (userId)
  );

CREATE TABLE
  projects (
    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nb INTEGER GENERATED ALWAYS AS IDENTITY,
    title TEXT NOT NULL,
    goals TEXT NOT NULL,
    status projectStatus NOT NULL DEFAULT 'inProgress',
    supervisorId INTEGER REFERENCES users (id)
  );

CREATE TABLE
  meetings (
    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nb INTEGER GENERATED ALWAYS AS IDENTITY,
    title TEXT NOT NULL,
    goals TEXT,
    status meetingStatus NOT NULL,
    redactionDate TIMESTAMPTZ NOT NULL,
    meetingDate TIMESTAMPTZ,
    meetingLocation TEXT,
    animatorId INTEGER REFERENCES users (id),
    projectId INTEGER REFERENCES projects (id) ON DELETE CASCADE,
    nextMeetingId INTEGER REFERENCES meetings (id)
  );

CREATE TABLE
  meetingsThemes (
    meetingId INTEGER REFERENCES meetings (id) ON DELETE CASCADE,
    theme TEXT NOT NULL,
    PRIMARY KEY (meetingId, theme)
  );

CREATE TABLE
  meetingsParticipants (
    meetingId INTEGER REFERENCES meetings (id) ON DELETE CASCADE,
    userId INTEGER REFERENCES users (id),
    PRIMARY KEY (meetingId, userId)
  );

CREATE TABLE
  meetingsReviews (
    -- Could reference a participant instead ?
    meetingId INTEGER REFERENCES meetings (id) ON DELETE CASCADE,
    userId INTEGER REFERENCES users (id),

    isAnonymous BOOLEAN NOT NULL,
    objective INTEGER NOT NULL,
    smoothRunning INTEGER NOT NULL,
    preparation INTEGER NOT NULL,
    length INTEGER NOT NULL,
    respect INTEGER NOT NULL,

    comments TEXT NOT NULL,

    PRIMARY KEY (meetingId, userId)
  );

CREATE VIEW
  meetingsComplete AS
SELECT
  m.*,
  mp.participantsIds,
  mt.themes
FROM
  meetings m
  LEFT JOIN (
    SELECT
      meetingId,
      array_agg (userId) AS participantsIds
    FROM
      meetingsParticipants
    GROUP BY
      meetingId
  ) mp ON mp.meetingId = m.id
  LEFT JOIN (
    SELECT
      meetingId,
      array_agg (theme) AS themes
    FROM
      meetingsThemes
    GROUP BY
      meetingId
  ) mt ON mt.meetingId = m.id;

CREATE TABLE
  decisions (
    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nb INTEGER GENERATED ALWAYS AS IDENTITY,
    description TEXT NOT NULL,
    status decisionStatus NOT NULL,
    initialDate TIMESTAMPTZ NOT NULL,
    dueDate TIMESTAMPTZ,
    completedDate TIMESTAMPTZ,
    completionMessage TEXT DEFAULT NULL,
    responsibleId INTEGER REFERENCES users (id),
    meetingId INTEGER REFERENCES meetings (id) ON DELETE CASCADE
  );

CREATE TABLE
  decisionsAssistants (
    decisionId INTEGER REFERENCES decisions (id) ON DELETE CASCADE,
    userId INTEGER REFERENCES users (id),
    PRIMARY KEY (decisionId, userId)
  );

CREATE TABLE
  decisionEvents (
    decisionId INTEGER NOT NULL REFERENCES decisions (id) ON DELETE CASCADE,
    userId INTEGER NOT NULL REFERENCES public.users (id) ON DELETE CASCADE,
    date TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    type TEXT NOT NULL,
    data JSONB
  );

CREATE VIEW
  decisionsComplete AS
SELECT
  d.*,
  da.assistantsIds,
  m.projectId
FROM
  decisions d
  LEFT JOIN (
    SELECT
      decisionId,
      array_agg (userId) as assistantsIds
    FROM
      decisionsAssistants
    GROUP BY
      decisionId
  ) da ON da.decisionId = d.id
  JOIN meetings m on m.id = d.meetingId;

INSERT INTO
  roles (name, contribute, deleteContent, manageTeam)
VALUES
  ('default', true, false, false),
  ('admin', true, true, true);

CREATE TABLE
  reportsConfigs (
    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name TEXT NOT NULL,
    encodedColumns TEXT NOT NULL,
    encodedFilters TEXT NOT NULL,
    showReviews BOOLEAN NOT NULL
  );

CREATE TABLE
  chats (
    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    chatName TEXT NOT NULL,
    createdAt TIMESTAMPTZ NOT NULL DEFAULT NOW()
  );

CREATE TABLE
  chatsUsers (
    chatId INTEGER NOT NULL REFERENCES chats (id) ON DELETE CASCADE,
    userId INTEGER NOT NULL REFERENCES public.users (id) ON DELETE CASCADE,
    joinedAt TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    leftAt TIMESTAMPTZ,
    lastReadMessageId INTEGER,
    PRIMARY KEY (chatId, userId)
  );

CREATE TABLE
  messages (
    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    chatId INTEGER NOT NULL REFERENCES chats (id) ON DELETE CASCADE,
    content TEXT NOT NULL,
    sentAt TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    senderId INTEGER NOT NULL,
    FOREIGN KEY (chatId, senderId) REFERENCES chatsUsers (chatId, userId) ON DELETE CASCADE
  );

ALTER TABLE chatsUsers
  ADD CONSTRAINT chatsusers_lastreadmessageid_fkey
  FOREIGN KEY (lastReadMessageId) REFERENCES messages (id) ON DELETE SET NULL;
