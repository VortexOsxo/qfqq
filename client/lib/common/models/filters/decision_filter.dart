import 'package:qfqq/common/models/decision.dart';
import 'package:qfqq/common/models/filters/filter_model.dart';

class DecisionFilter implements FilterModel<DecisionFilter> {
  int? projectId;
  int? responsibleId;
  DecisionStatus? status;

  DecisionFilter({this.projectId, this.responsibleId, this.status});

  @override
  DecisionFilter copy() => DecisionFilter(projectId: projectId, responsibleId: responsibleId, status: status);

  @override
  DecisionFilter empty() => DecisionFilter();

  bool get isEmpty => projectId == null && responsibleId == null && status == null;

  int get activeCount {
    var count = 0;
    if (projectId != null) count++;
    if (responsibleId != null) count++;
    if (status != null) count++;
    return count;
  }

  Map<String, String> toQueryParams() => {
    if (projectId != null) 'projectId': projectId.toString(),
    if (responsibleId != null) 'responsibleId': responsibleId.toString(),
    if (status != null) 'status': status!.name,
  };
}
