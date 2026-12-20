import 'package:flutter/material.dart';
import 'package:qfqq/common/models/filters/project_filter.dart';
import 'package:qfqq/common/theme/styles.dart';
import 'package:qfqq/common/widgets/dropdowns/project_status_dropdown_menu.dart';
import 'package:qfqq/common/widgets/dropdowns/user_dropdown_menu.dart';
import 'package:qfqq/generated/l10n.dart';

class ProjectFilterInput extends StatelessWidget {
  final ProjectFilter filters;

  const ProjectFilterInput({super.key, required this.filters});

  @override
  Widget build(BuildContext context) {
    final loc = S.of(context);
    final theme = Theme.of(context);

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      mainAxisSize: MainAxisSize.min,
      children: [
        buildSectionHeading(loc.commonFilters, Icons.filter_list, theme),
        const SizedBox(height: 6),
        Text(loc.attributeStatus, style: theme.textTheme.labelLarge),
        const SizedBox(height: 6),
        ProjectStatusDropdownMenu(
          initialStatus: filters.status,
          width: null,
          valueChanged: (value) => filters.status = value,
        ),
        Text(loc.projectSupervisor, style: theme.textTheme.labelLarge),
        const SizedBox(height: 6),
        UserDropdownMenu(
          initialUserId: filters.supervisorId,
          anyLabel: loc.commonAllSupervisors,
          width: null,
          valueChanged: (value) => filters.supervisorId = value,
        ),
      ],
    );
  }
}
