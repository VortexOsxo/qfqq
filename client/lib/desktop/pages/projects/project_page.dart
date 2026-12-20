import 'package:flutter/material.dart';
import 'package:qfqq/common/models/permissions.dart';
import 'package:qfqq/common/theme/styles.dart';
import 'package:qfqq/common/view_models/project_page_view_model.dart';
import 'package:qfqq/common/widgets/filters/project_filter_widget.dart';
import 'package:qfqq/common/widgets/permission_required.dart';
import 'package:qfqq/common/utils/help_util.dart';
import 'package:qfqq/common/widgets/help_page/help_button.dart';
import 'package:qfqq/common/widgets/projects/project_list_widget.dart';
import 'package:qfqq/desktop/widgets/filters/filter_container.dart';
import 'package:qfqq/generated/l10n.dart';

class ProjectPage extends StatelessWidget {
  const ProjectPage({super.key});

  @override
  Widget build(BuildContext context) {
    return ProjectPageViewModel(builder: (vm) => _ProjectPageView(vm: vm));
  }
}

class _ProjectPageView extends StatelessWidget {
  final ProjectPageViewModelState vm;

  const _ProjectPageView({required this.vm});

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        _buildSearchSection(context),
        Expanded(
          child: ProjectListWidget(
            projects: vm.filteredProjects,
            supervisorName: vm.supervisorName,
            onViewProject: vm.goToProject,
            onRefresh: vm.refreshProjects,
            isRefreshing: vm.isRefreshing,
            showGoals: true,
          ),
        ),
      ],
    );
  }

  Widget _buildSearchSection(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.all(16),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Expanded(
            flex: 12,
            child: FilterContainer(child: ProjectFilterWidget(vm: vm)),
          ),
          Expanded(flex: 1, child: SizedBox()),
          PermissionRequired(
            neededPermissions: Permissions(contribute: true),
            child: Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                ElevatedButton(
                  onPressed: vm.goToProjectCreation,
                  style: squareButtonStyle(context),
                  child: Text(S.of(context).buttonCreateProject),
                ),
                HelpButton(
                  helpLink: ProjectEvaluationHelpLink(loc: S.of(context)),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

}
