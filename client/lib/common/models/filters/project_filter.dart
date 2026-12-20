import 'package:qfqq/common/models/filters/filter_model.dart';
import 'package:qfqq/common/models/project.dart';

class ProjectFilter implements FilterModel<ProjectFilter> {
  int? supervisorId;
  ProjectStatus? status;

  ProjectFilter({this.supervisorId, this.status});

  @override
  ProjectFilter copy() => ProjectFilter(supervisorId: supervisorId, status: status);

  @override
  ProjectFilter empty() => ProjectFilter();

  bool get isEmpty => supervisorId == null && status == null;

  int get activeCount {
    var count = 0;
    if (supervisorId != null) count++;
    if (status != null) count++;
    return count;
  }
}
