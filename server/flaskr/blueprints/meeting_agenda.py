from datetime import datetime, timezone
from flask import Blueprint, request, jsonify, g

from flaskr.models import MeetingAgendaStatus
from flaskr.database import MeetingDataHandler
from flaskr.services.inputs import (
    input_middleware,
    LambdaBuilder,
    CreateMeetingAgendaBuilder,
    LiteralValidator,
    IntValidator,
    StringValidator,
    BooleanValidator
)
from flaskr.services.notifications.notification_service import NotificationService
from flaskr.services.notifications.notification_type import NotificationType
from flaskr.blueprints.before_request import login_required, on_exception
from flaskr.blueprints.middlewares import permission_middleware, Permission
from flaskr.utils.time import string_to_time

meeting_agendas_bp = Blueprint("meeting_agendas", __name__, url_prefix="/meeting-agendas")
meeting_agendas_bp.before_request(login_required)


@meeting_agendas_bp.route("", methods=["POST", "PUT"])
@input_middleware(CreateMeetingAgendaBuilder())
def create_meeting_agenda(**obj):
    data = request.get_json()

    meetingDate = string_to_time(data["meetingDate"]) if data.get("meetingDate") is not None else None
    status = data.get('status')

    kwargs = {
        'title': data["title"],
        'goals': data.get("goals", ""),
        'status': status,
        'redactionDate': datetime.now(timezone.utc),
        'meetingDate': meetingDate,
        'meetingLocation': data["meetingLocation"] if "meetingLocation" in data else None,
        'animatorId': data["animatorId"] if "animatorId" in data else None,
        'participantsIds': data["participantsIds"] if "participantsIds" in data else [],
        'themes': data["themes"] if "themes" in data else [],
        'projectId': data["projectId"] if "projectId" in data else None,
    }

    if request.method == "POST":
        previousMeetingId = data.get("previousMeetingId", -1)
        meeting = MeetingDataHandler.create_meeting_agenda(previousMeetingId=previousMeetingId, **kwargs)

        if status == "planned":
            NotificationService.add_notification(NotificationType.MeetingStart.value, g.org_id, meeting)

        return (jsonify(meeting.to_dict()), 201) if meeting is not None else ("", 400)

    elif request.method == "PUT":
        # TODO: Handle concurrent update reflects that could cause conflicts ?
        if not "id" in data:
            return jsonify({"error": "Missing/Invalid fields: id"}), 400
        id = data.get("id")

        previousMeeting = MeetingDataHandler.get_meeting_agenda(id)
        MeetingDataHandler.update_meeting_agenda(meetingId=id, **kwargs)
        meeting = MeetingDataHandler.get_meeting_agenda(id)

        if previousMeeting.status != "planned" and meeting.status == "planned":
            NotificationService.add_notification(NotificationType.MeetingStart.value, g.org_id, meeting)
        elif (previousMeeting.status == "planned" and meeting.status == "planned"):
            NotificationService.update_notification(NotificationType.MeetingStart.value, g.org_id, meeting.id, meeting)
        if previousMeeting.status == "planned" and meeting.status != "planned":
            NotificationService.remove_notification(NotificationType.MeetingStart.value, g.org_id, meeting.id)

        return "", 204
    return "", 405

@meeting_agendas_bp.route("/", methods=["GET"])
def get_meeting_agendas():
    participantId = request.args.get("participantId")

    if participantId:
        participantId = g.user_id if participantId == 'me' else participantId
        meeting_agendas = MeetingDataHandler.get_meetings_by_participant(participantId)
    else:
        meeting_agendas = MeetingDataHandler.get_meeting_agendas()

    return jsonify([meeting_agenda.to_dict() for meeting_agenda in meeting_agendas]), 200

@meeting_agendas_bp.route("/<string:id>", methods=["GET"])
def get_meeting_agenda(id: str):
    meeting_agenda = MeetingDataHandler.get_meeting_agenda(id)
    if not meeting_agenda:
        return jsonify({"error": "Meeting agenda not found"}), 404
    return jsonify(meeting_agenda.to_dict()), 200


@meeting_agendas_bp.get("/<int:id>/reviews")
def get_meeting_reviews(id: int):
    reviews = MeetingDataHandler.get_meeting_reviews(id)
    return jsonify([review.to_dict() for review in reviews]), 200


@meeting_agendas_bp.post("/<int:id>/reviews")
@input_middleware(
    LambdaBuilder(
        ("objective", IntValidator(1,5)),
        ("smoothRunning", IntValidator(1,5)),
        ("preparation", IntValidator(1,5)),
        ("length", IntValidator(1,5)),
        ("respect", IntValidator(1,5)),
        ("comments", StringValidator(allow_empty=True)),
        ("isAnonymous", BooleanValidator())
    )
)
@on_exception(statusCode=400)
def create_meeting_review(objective, smoothRunning, preparation, length, respect, comments, isAnonymous, id: int):
    MeetingDataHandler.create_review(
        meetingId=id,
        userId=g.user_id,
        objective=objective,
        smoothRunning=smoothRunning,
        preparation=preparation,
        length=length,
        respect=respect,
        comments=comments,
        isAnonymous=isAnonymous
    )
    return "", 201


@meeting_agendas_bp.patch("/<string:id>/status")
@input_middleware(LambdaBuilder(("status", LiteralValidator(MeetingAgendaStatus))))
def patch_meeting_agenda_status(status, id: str):
    if status == "planned":
        meeting = MeetingDataHandler.get_meeting_agenda(id)
        meeting.status = "planned"
        res, errors = CreateMeetingAgendaBuilder().build(meeting.to_dict())
        if not res: return jsonify(errors), 404

    result = MeetingDataHandler.update_meeting_status(id, status)
    if not result:
        return jsonify({"error": "Meeting agenda not found"}), 404
    
    meeting = MeetingDataHandler.get_meeting_agenda(id)
    if status=="planned":
        NotificationService.add_notification(NotificationType.MeetingStart.value, g.org_id, meeting)
    elif status == "ongoing":
        NotificationService.remove_notification(NotificationType.MeetingStart.value, g.org_id, meeting.id)
        NotificationService.add_notification(NotificationType.MeetingStarted.value, g.org_id, meeting.id)
    elif status == "canceled":
        NotificationService.remove_notification(NotificationType.MeetingStart.value, g.org_id, meeting.id)

    return '', 204


@meeting_agendas_bp.delete("/<int:id>")
@permission_middleware(Permission.DeleteContent)
@on_exception(statusCode=500)
def delete_meeting(id):
    MeetingDataHandler.delete_meeting(id)
    return "", 204
    
@meeting_agendas_bp.route("/<int:id>/code", methods=["GET"])
def get_meeting_code(id):
    # TODO: Obfuscate
    return f"{g.org_id}-{id}", 200