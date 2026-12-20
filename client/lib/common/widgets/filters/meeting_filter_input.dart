import 'package:flutter/material.dart';
import 'package:qfqq/common/models/filters/meeting_filter.dart';
import 'package:qfqq/common/theme/styles.dart';
import 'package:qfqq/common/widgets/dropdowns/agenda_status_dropdown_menu.dart';
import 'package:qfqq/common/widgets/dropdowns/project_dropdown_menu.dart';
import 'package:qfqq/common/widgets/dropdowns/user_dropdown_menu.dart';
import 'package:qfqq/generated/l10n.dart';

class MeetingFilterInput extends StatelessWidget {
  final MeetingFilter filters;

  const MeetingFilterInput({super.key, required this.filters});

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
        AgendaStatusDropdownMenu(
          initialStatus: filters.status,
          width: null,
          valueChanged: (value) => filters.status = value,
        ),
        Text(loc.attributeAnimator, style: theme.textTheme.labelLarge),
        const SizedBox(height: 6),
        UserDropdownMenu(
          initialUserId: filters.animatorId,
          anyLabel: loc.agendaListAnyAnimator,
          noneLabel: loc.commonNoAnimatorSet,
          width: null,
          valueChanged: (value) => filters.animatorId = value,
        ),
        Text(loc.commonProject, style: theme.textTheme.labelLarge),
        const SizedBox(height: 6),
        ProjectDropdownMenu(
          initialProject: filters.projectId,
          width: null,
          valueChanged: (value) => filters.projectId = value,
        ),
      ],
    );
  }
}
