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

    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Flexible(child: chip),
        PopupMenuButton<DecisionStatus>(
          tooltip: loc.attributeStatus,
          icon: Icon(Icons.edit, color: Theme.of(context).colorScheme.primary),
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
                PopupMenuItem(
                  value: DecisionStatus.completed,
                  child: Text(loc.decisionViewPageMarkAsCompleted),
                ),
                PopupMenuItem(
                  value: DecisionStatus.cancelled,
                  child: Text(loc.decisionViewPageMarkAsCancelled),
                ),
                if (!vm.isPending)
                  PopupMenuItem(
                    value: DecisionStatus.pending,
                    child: Text(loc.decisionViewPageMarkAsPending),
                  ),
                if (vm.isPending)
                  PopupMenuItem(
                    value: DecisionStatus.inProgress,
                    child: Text(loc.decisionViewPageMarkAsInProgress),
                  ),
              ],
        ),
      ],
    );
  }
}
