import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:qfqq/common/models/enums/id_selection_enum.dart';
import 'package:qfqq/common/models/filters/decision_filter.dart';
import 'package:qfqq/common/providers/projects_provider.dart';
import 'package:qfqq/common/theme/styles.dart';
import 'package:qfqq/common/widgets/dropdowns/decision_status_dropdown_menu.dart';
import 'package:qfqq/common/widgets/dropdowns/default_dropdown_menu.dart';
import 'package:qfqq/common/widgets/dropdowns/user_dropdown_menu.dart';
import 'package:qfqq/generated/l10n.dart';

class DecisionFilterInput extends ConsumerWidget {
  final DecisionFilter filters;
  final bool showStatusFilter;
  final bool showProjectFilter;
  final bool showResponsibleFilter;
  final bool allowNull;

  const DecisionFilterInput({
    super.key,
    required this.filters,
    this.showStatusFilter = true,
    this.showProjectFilter = true,
    this.showResponsibleFilter = true,
    this.allowNull = true,
  });

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final loc = S.of(context);
    final theme = Theme.of(context);

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      mainAxisSize: MainAxisSize.min,
      children: [
        buildSectionHeading(loc.commonFilters, Icons.filter_list, theme),
        const SizedBox(height: 6),

        if (showStatusFilter) ..._statusFilter(loc, theme),
        if (showResponsibleFilter) ..._responsibleFilter(loc, theme),
        if (showProjectFilter) ..._projectFilter(loc, theme, ref),
      ],
    );
  }

  List<Widget> _statusFilter(S loc, ThemeData theme) {
    return [
      Text(loc.attributeStatus, style: theme.textTheme.labelLarge),
      const SizedBox(height: 6),
      DecisionStatusDropdownMenu(
        initialStatus: filters.status,
        width: null,
        valueChanged: (value) => filters.status = value,
      ),
    ];
  }

  List<Widget> _responsibleFilter(S loc, ThemeData theme) {
    return [
      Text(loc.decisionListResponsible, style: theme.textTheme.labelLarge),
      const SizedBox(height: 6),
      UserDropdownMenu(
        initialUserId: filters.responsibleId,
        anyLabel: loc.decisionListAnyResponsible,
        width: null,
        valueChanged: (value) => filters.responsibleId = value,
      ),
    ];
  }

  List<Widget> _projectFilter(S loc, ThemeData theme, WidgetRef ref) {
    final projects = ref.watch(projectsProvider);
    return [
      Text(loc.commonProject, style: theme.textTheme.labelLarge),
      const SizedBox(height: 6),
      DefaultDropdownMenu<int?>(
        initialSelection:
            allowNull || filters.projectId != IdSelection.noId.value
                ? filters.projectId
                : null,
        width: null,
        onSelected: (value) => filters.projectId = value,
        entries: [
          DropdownMenuEntry<int?>(value: null, label: loc.agendaListAnyProject),
          if (allowNull)
            DropdownMenuEntry<int?>(
              value: IdSelection.noId.value,
              label: loc.agendaListNoProject,
            ),
          ...projects.map(
            (project) => DropdownMenuEntry<int?>(
              value: project.id,
              label: '${loc.commonProject}: ${project.title}',
            ),
          ),
        ],
      ),
    ];
  }
}
