import 'package:flutter/material.dart';
import 'package:qfqq/common/models/permissions.dart';
import 'package:qfqq/common/theme/styles.dart';
import 'package:qfqq/common/view_models/agenda_list_page_view_model.dart';
import 'package:qfqq/common/widgets/filters/agenda_filter_widget.dart';
import 'package:qfqq/common/widgets/permission_required.dart';
import 'package:qfqq/desktop/widgets/filters/filter_container.dart';
import 'package:qfqq/common/widgets/decisions/agendas_list_widget.dart';
import 'package:qfqq/generated/l10n.dart';

class AgendasListPage extends StatelessWidget {
  const AgendasListPage({super.key});

  @override
  Widget build(BuildContext context) {
    return AgendaListPageViewModel(builder: (vm) => _AgendaPageView(vm: vm));
  }
}

class _AgendaPageView extends StatelessWidget {
  final AgendaListPageViewModelState vm;

  const _AgendaPageView({required this.vm});

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.only(top: 16, left: 16, right: 16),
          child: Row(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Expanded(
                flex: 12,
                child: FilterContainer(child: AgendaFilterWidget(vm: vm)),
              ),
              const Expanded(flex: 1, child: SizedBox()),
              PermissionRequired(
                neededPermissions: Permissions(contribute: true),
                child: ElevatedButton(
                  onPressed: vm.goToAgendaCreation,
                  style: squareButtonStyle(context),
                  child: Text(S.of(context).buttonCreateAgenda),
                ),
              ),
            ],
          ),
        ),
        Expanded(
          child: AgendasListWidget(
            agendas: vm.filteredAgendas,
            animatorName: vm.animatorName,
            goToAgenda: vm.goToAgenda,
            onRefresh: vm.refreshAgendas,
            isRefreshing: vm.isRefreshing,
          ),
        ),
      ],
    );
  }
}
