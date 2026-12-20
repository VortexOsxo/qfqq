import 'package:qfqq/common/models/filters/filter_model.dart';
import 'package:qfqq/common/models/meeting_agenda.dart';

class MeetingFilter implements FilterModel<MeetingFilter> {
  int? projectId;
  int? animatorId;
  MeetingAgendaStatus? status;

  MeetingFilter({this.projectId, this.animatorId, this.status});

  @override
  MeetingFilter copy() => MeetingFilter(projectId: projectId, animatorId: animatorId, status: status);

  @override
  MeetingFilter empty() => MeetingFilter();

  bool get isEmpty => projectId == null && animatorId == null && status == null;

  int get activeCount {
    var count = 0;
    if (projectId != null) count++;
    if (animatorId != null) count++;
    if (status != null) count++;
    return count;
  }
}
