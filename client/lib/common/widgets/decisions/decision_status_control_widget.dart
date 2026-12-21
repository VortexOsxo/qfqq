import 'package:flutter/material.dart';
import 'package:qfqq/common/models/decision.dart';
import 'package:qfqq/common/utils/get_status_ui.dart';
import 'package:qfqq/common/view_models/decision_view_page_view_model.dart';
import 'package:qfqq/generated/l10n.dart';

class DecisionsStatusControlWidget extends StatelessWidget {
  final DecisionViewPageViewModelState vm;
  const DecisionsStatusControlWidget({super.key, required this.vm});

  @override
  Widget build(BuildContext context) {
    final loc = S.of(context);
    final decision = vm.decision;
    if (decision == null) return const SizedBox.shrink();

    final theme = Theme.of(context);
    final statusUI = getDecisionStatusUI(loc, decision.status);
    final canChangeStatus = vm.isInProgress || vm.isPending;
    final chip = Container(
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 4),
      decoration: BoxDecoration(
        color: statusUI.color.withAlpha(26),
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: statusUI.color),
      ),
      child: Text(
        statusUI.label,
        style: TextStyle(
          color: statusUI.color,
          fontSize: 12,
          fontWeight: FontWeight.w500,
        ),
      ),
    );

    if (!canChangeStatus) return chip;

    PopupMenuItem<DecisionStatus> statusItem(
      DecisionStatus status,
      String label,
    ) {
      final itemUI = getDecisionStatusUI(loc, status);
      return PopupMenuItem<DecisionStatus>(
        value: status,
        child: Row(
          children: [
            Icon(itemUI.icon, color: itemUI.color, size: 20),
            const SizedBox(width: 12),
            Expanded(child: Text(label)),
          ],
        ),
      );
    }

    final menu = PopupMenuButton<DecisionStatus>(
      tooltip: loc.attributeStatus,
      icon: Icon(Icons.edit, color: theme.colorScheme.primary),
      position: PopupMenuPosition.under,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(12),
        side: BorderSide(
          color: theme.colorScheme.outlineVariant.withAlpha(100),
        ),
      ),
      onSelected: (status) {
        switch (status) {
          case DecisionStatus.completed:
            vm.markAsCompleted();
          case DecisionStatus.cancelled:
            vm.markAsCancelled();
          case DecisionStatus.pending:
            vm.markAsPending();
          case DecisionStatus.inProgress:
            vm.markAsInProgress();
        }
      },
      itemBuilder:
          (context) => [
            statusItem(
              DecisionStatus.completed,
              loc.decisionViewPageMarkAsCompleted,
            ),
            statusItem(
              DecisionStatus.cancelled,
              loc.decisionViewPageMarkAsCancelled,
            ),
            if (!vm.isPending)
              statusItem(
                DecisionStatus.pending,
                loc.decisionViewPageMarkAsPending,
              ),
            if (vm.isPending)
              statusItem(
                DecisionStatus.inProgress,
                loc.decisionViewPageMarkAsInProgress,
              ),
          ],
    );

    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [Flexible(child: chip), menu],
    );
  }
}
