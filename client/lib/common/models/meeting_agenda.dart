import 'package:flutter/foundation.dart';

enum MeetingAgendaStatus { draft, planned, ongoing, canceled, completed }

class MeetingAgenda {
  final int id;
  int number;
  String title;
  String? goals;
  MeetingAgendaStatus status;

  final DateTime redactionDate;
  DateTime? meetingDate;
  String? meetingLocation;

  int? animatorId;
  int? projectId;
  int? nextMeetingId;

  List<int> participantsIds = [];
  List<String> themes = [];

  MeetingAgenda({
    this.id = 0,
    this.number = 0,
    required this.title,
    required this.redactionDate,
    required this.status,
    this.goals = '',
  });

  MeetingAgenda copyWith({MeetingAgendaStatus? newStatus, int? newNextMeetingId}) {
    return MeetingAgenda(
        id: id,
        number: number,
        title: title,
        goals: goals,
        redactionDate: redactionDate,
        status: newStatus ?? status,
      )
      ..meetingDate = meetingDate
      ..meetingLocation = meetingLocation
      ..animatorId = animatorId
      ..projectId = projectId
      ..nextMeetingId = newNextMeetingId ?? nextMeetingId
      ..participantsIds = List<int>.from(participantsIds)
      ..themes = List<String>.from(themes);
  }

  MeetingAgenda.empty()
    : id = 0,
      number = 0,
      title = '',
      goals = '',
      status = MeetingAgendaStatus.draft,
      redactionDate = DateTime.now();

  MeetingAgenda.fromJson(dynamic data)
    : id = data['id'],
      number = data['number'],
      title = data['title'],
      goals = data['goals'],
      redactionDate = DateTime.parse(data['redactionDate']),
      status = MeetingAgendaStatus.values.firstWhere(
        (e) => e.toString().split('.').last == data['status'],
      ),
      meetingDate =
          data['meetingDate'] != null
              ? DateTime.parse(data['meetingDate'])
              : null,
      meetingLocation = data['meetingLocation'],
      animatorId = data['animatorId'],
      participantsIds = List<int>.from(data['participantsIds']),
      themes = List<String>.from(data['themes']),
      projectId = data['projectId'],
      nextMeetingId = data['nextMeetingId'];

  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'number': number,
      'title': title,
      'redactionDate': redactionDate.toIso8601String(),
      'status': status.toString().split('.').last,

      if (goals != null) 'goals': goals,
      if (meetingDate != null) 'meetingDate': meetingDate!.toIso8601String(),
      if (meetingLocation != null) 'meetingLocation': meetingLocation,
      if (animatorId != null) 'animatorId': animatorId,
      if (participantsIds.isNotEmpty) 'participantsIds': participantsIds,
      'themes': themes,
      if (projectId != null) 'projectId': projectId,
      if (nextMeetingId != null) 'nextMeetingId': nextMeetingId,
    };
  }

  @override
  bool operator ==(Object other) {
    return other is MeetingAgenda &&
           other.id == id &&
           other.number == number &&
           other.title == title &&
           other.goals == goals &&
           other.status == status &&
           other.redactionDate == redactionDate &&
           other.meetingDate == meetingDate &&
           other.meetingLocation == meetingLocation &&
           other.animatorId == animatorId &&
           other.projectId == projectId &&
           other.nextMeetingId == nextMeetingId &&
           listEquals(other.participantsIds, participantsIds) &&
           listEquals(other.themes, themes);
  }

  @override
  int get hashCode =>
      id.hashCode ^
      number.hashCode ^
      title.hashCode ^
      goals.hashCode ^
      status.hashCode ^
      redactionDate.hashCode ^
      meetingDate.hashCode ^
      meetingLocation.hashCode ^
      animatorId.hashCode ^
      projectId.hashCode;
}
