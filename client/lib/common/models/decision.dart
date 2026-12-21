import 'package:qfqq/common/utils/date.dart';
import 'package:qfqq/common/utils/is_id_valid.dart';

enum DecisionStatus { inProgress, pending, cancelled, completed }

class Decision {
  int id;
  int number;
  String description;
  DecisionStatus status;

  DateTime initialDate;
  DateTime? dueDate;
  DateTime? completedDate;
  String? completedMessage;

  int? responsibleId;
  int? meetingId;

  List<int> assistantsIds;
  int? projectId;

  Decision({
    required this.id,
    required this.number,
    required this.description,
    required this.status,
    required this.initialDate,
    required this.dueDate,
    required this.completedDate,
    this.completedMessage,
    required this.responsibleId,
    required this.meetingId,
    required this.assistantsIds,
    required this.projectId,
  });

  Decision.empty()
    : id = 0,
      number = 0,
      description = '',
      status = DecisionStatus.inProgress,
      initialDate = DateTime.now(),
      completedMessage = null,
      assistantsIds = [];

  Map<String, dynamic> toJson() {
    return {
      if (isIdValid(id)) 'id': id,
      'description': description,
      'status': status.name,
      'initialDate': initialDate.toUtc().toIso8601String(),
      if (dueDate != null) 'dueDate': dueDate!.toUtc().toIso8601String(),
      if (completedDate != null) 'completedDate': completedDate!.toUtc().toIso8601String(),
      if (completedMessage != null) 'completionMessage': completedMessage,
      if (isIdValid(responsibleId)) 'responsibleId': responsibleId,
      if (isIdValid(meetingId)) 'meetingId': meetingId,
      'assistantsIds': assistantsIds,
      if (isIdValid(projectId)) 'projectId': projectId,
    };
  }

  Decision.fromJson(dynamic data)
    : id = data['id'],
      number = data['number'],
      description = data['description'],
      status = DecisionStatus.values.firstWhere(
        (e) => e.toString().split('.').last == data['status'],
      ),
      initialDate = parseDate(data, 'initialDate'),
      completedDate = parseNullableDate(data, 'completedDate'),
      completedMessage = data['completionMessage'],
      dueDate = parseNullableDate(data, 'dueDate'), // Nullable ?? shouldn't be
      responsibleId = data['responsibleId'],
      meetingId = data['meetingId'],
      assistantsIds =
          data['assistantsIds'] != null
              ? List<int>.from(data['assistantsIds'])
              : [],
      projectId = data['projectId'];

  Decision copyWith({DecisionStatus? newStatus}) {
    return Decision(
      id: id,
      number: number,
      description: description,
      status: newStatus ?? status,
      initialDate: initialDate,
      dueDate: dueDate,
      completedDate: completedDate,
      completedMessage: completedMessage,
      responsibleId: responsibleId,
      meetingId: meetingId,
      assistantsIds: List<int>.from(assistantsIds),
      projectId: projectId,
    );
  }
}
