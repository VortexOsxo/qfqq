import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:qfqq/common/models/decision.dart';
import 'package:qfqq/common/models/enums/id_selection_enum.dart';
import 'package:qfqq/common/models/filters/decision_filter.dart';
import 'package:qfqq/common/providers/decisions_provider.dart';
import 'package:qfqq/common/providers/users_provider.dart';
import 'package:qfqq/common/templates/card_template.dart';
import 'package:qfqq/common/widgets/filters/filter_modal_template.dart';
import 'package:qfqq/common/theme/styles.dart';
import 'package:qfqq/common/utils/fromatting.dart';
import 'package:qfqq/common/utils/get_status_ui.dart';
import 'package:qfqq/common/utils/is_id_valid.dart';
import 'package:qfqq/common/utils/platform.dart';
import 'package:qfqq/common/utils/text.dart';
import 'package:qfqq/common/widgets/empty_list_widget.dart';
import 'package:qfqq/common/widgets/filters/decision_filter_input.dart';
import 'package:qfqq/common/widgets/icon_status_chip.dart';
import 'package:qfqq/common/widgets/navigation/navigation_arrow_icon.dart';
import 'package:qfqq/common/widgets/projects/project_clickable_text_widget.dart';
import 'package:qfqq/common/widgets/reusables/default_text_field.dart';
import 'package:qfqq/desktop/widgets/filters/filter_container.dart' as desktop_filter;
import 'package:qfqq/mobile/widgets/filters/filter_container.dart' as mobile_filter;
import 'package:qfqq/common/widgets/status_chip.dart';
import 'package:qfqq/generated/l10n.dart';

class DecisionsListWidget extends ConsumerStatefulWidget {
  final bool isProjectFilterEnabled;
  final bool showDetails;

  final bool Function(Decision)? filterFunction;

  const DecisionsListWidget({
    super.key,
    this.isProjectFilterEnabled = true,
    this.filterFunction,
    this.showDetails = false,
  });

  @override
  ConsumerState<DecisionsListWidget> createState() => _DecisionsListPageState();
}

class _DecisionsListPageState extends ConsumerState<DecisionsListWidget> {
  final TextEditingController _searchController = TextEditingController();
  String _searchQuery = '';
  DecisionFilter filters = DecisionFilter();

  @override
  void dispose() {
    _searchController.dispose();
    super.dispose();
  }

  List<Decision> _getFilteredDecisions() {
    Iterable<Decision> decisions = ref.watch(decisionsProvider);

    if (_searchQuery.isNotEmpty) {
      decisions = decisions
              .where(
                (decision) =>
                    decision.description.toLowerCase().contains(
                      _searchQuery.toLowerCase(),
                    ) ||
                    decision.number.toString().contains(_searchQuery),
              );
    }

    if (filters.status != null) {
      decisions = decisions.where((decision) => decision.status == filters.status);
    }

    if (widget.isProjectFilterEnabled) {
      if (filters.projectId == IdSelection.noId.value) {
        decisions = decisions.where((decision) => !isIdValid(decision.projectId));
      } else if (isIdValid(filters.projectId)) {
        decisions = decisions .where((decision) => decision.projectId == filters.projectId);
      }
    }

    if (isIdValid(filters.responsibleId)) {
      decisions = decisions.where((decision) => decision.responsibleId == filters.responsibleId);
    }

    if (widget.filterFunction != null) {
      decisions = decisions.where(widget.filterFunction!);
    }

    return decisions.toList();
  }

  @override
  Widget build(BuildContext context) {
    final decisions = _getFilteredDecisions();

    return Column(
      children: [
        _buildSearchAndFilterSection(context, ref),
        Expanded(child: _buildDecisionsList(context, ref, decisions)),
      ],
    );
  }

  Widget _buildSearchAndFilterSection(BuildContext context, WidgetRef ref) {
    final loc = S.of(context);
    final colorScheme = Theme.of(context).colorScheme;

    final options = Padding(
      padding: const EdgeInsets.all(8),
      child: IntrinsicHeight(
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Expanded(
              child: DefaultTextField(
                controller: _searchController,
                onChanged: (value) => setState(() => _searchQuery = value),
                hintText: loc.searchDescriptionIdHint,
              ),
            ),
            SizedBox(width: 8),
            AspectRatio(
              aspectRatio: 1,
              child: IconButton.filled(
                style: IconButton.styleFrom(
                  backgroundColor: colorScheme.primary,
                  foregroundColor: colorScheme.onPrimary,
                  shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(6)),
                ),
                tooltip: loc.commonFilters,
                onPressed: () async {
                  final result = await showDialog<DecisionFilter>(
                    context: context,
                    builder: (context) => FilterModalTemplate<DecisionFilter>(
                      filters: filters,
                      builder: (context, filters) => DecisionFilterInput(
                        filters: filters,
                        showProjectFilter: widget.isProjectFilterEnabled,
                      ),
                    ),
                  );
                  if (result != null) setState(() => filters = result);
                },
                icon: Badge(
                  isLabelVisible: !filters.isEmpty,
                  label: Text(filters.activeCount.toString()),
                  child: const Icon(Icons.manage_search),
                ),
              ),
            ),
          ],
        ),
      ),
    );

    return Padding(
      padding: const EdgeInsets.only(right: 16, left: 16, bottom: 16),
      child:
          platformType == PlatformType.mobile
              ? mobile_filter.FilterContainer(child: options)
              : desktop_filter.FilterContainer(child: options),
    );
  }

  Widget _buildDecisionsList(
    BuildContext context,
    WidgetRef ref,
    List<Decision> decisions,
  ) {
    final loc = S.of(context);
    final theme = Theme.of(context);

    if (decisions.isEmpty) {
      Widget cardContent = EmptyListWidget(
        text: S.of(context).decisionsListPageEmpty,
      );
      return buildContentListCardTemplate(cardContent);
    }
    Widget cardContent = Column(
      children: [
        Row(
          children: [
            SizedBox(width: widget.showDetails ? 16 : 8),
            SizedBox(width: 40, child: Text(loc.attributeNumber)),
            Expanded(flex: 3, child: Text(loc.decisionListDescription)),
            SizedBox(width: 100, child: Text(loc.decisionListDueDate)),
            if (widget.showDetails)
              Expanded(flex: 3, child: Text(loc.decisionListResponsible)),
            if (widget.showDetails)
              Expanded(flex: 3, child: Text(loc.decisionListProject)),
            if (widget.showDetails) ...[
              SizedBox(
                width: 120,
                child: Center(child: Text(S.of(context).attributeStatus)),
              ),
              SizedBox(
                width: 80,
                child: Center(child: Text(S.of(context).commonAction)),
              ),
            ] else
              const SizedBox(width: 48),
            SizedBox(width: widget.showDetails ? 16 : 8),
          ],
        ),
        Divider(color: theme.colorScheme.primary, thickness: 2),
        Expanded(
          child: ListView.separated(
            itemCount: decisions.length,
            separatorBuilder:
                (BuildContext context, int index) => const Divider(),
            itemBuilder: (context, index) {
              final loc = S.of(context);
              final decision = decisions[index];
              final responsible =
                  isIdValid(decision.responsibleId)
                      ? ref.watch(userByIdProvider(decision.responsibleId!))
                      : null;

              final statusUIData = getDecisionStatusUI(
                S.of(context),
                decision.status,
              );

              return Row(
                children: [
                  SizedBox(width: widget.showDetails ? 16 : 8),
                  SizedBox(width: 40, child: Text(decision.number.toString())),
                  Expanded(flex: 3, child: listText(decision.description)),
                  SizedBox(
                    width: 100,
                    child: Text(
                      formatDateDayIfPresent(context, decision.dueDate),
                    ),
                  ),
                  if (widget.showDetails)
                    Expanded(
                      flex: 3,
                      child: listText(
                        responsible != null
                            ? responsible.displayName
                            : loc.decisionListNoResponsibleSet,
                      ),
                    ),
                  if (widget.showDetails)
                    Expanded(
                      flex: 3,
                      child: ProjectClickableTextWidget(
                        projectId: decision.projectId,
                      ),
                    ),
                  if (widget.showDetails)
                    ..._desktopOther(context, loc, decision, statusUIData)
                  else
                    ..._mobileOther(context, loc, decision, statusUIData),
                  SizedBox(width: widget.showDetails ? 16 : 8),
                ],
              );
            },
          ),
        ),
      ],
    );
    return buildContentListCardTemplate(cardContent);
  }

  List<Widget> _mobileOther(BuildContext context, loc, decision, uiData) {
    return [
      SizedBox(
        width: 48,
        child: Row(
          children: [
            Center(child: IconStatusChip(statusUIData: uiData)),
            NavigationArrowIcon(
              tooltip: loc.agendaListView,
              onPressed: () => context.push('/decisions/${decision.id}'),
            ),
          ],
        ),
      ),
    ];
  }

  List<Widget> _desktopOther(BuildContext context, loc, decision, uiData) {
    return [
      SizedBox(
        width: 120,
        child: StatusChip(statusUIData: uiData, alignement: Alignment.center),
      ),
      SizedBox(
        width: 80,
        child: Align(
          alignment: Alignment.center,
          child: TextButton(
            style: inplaceTextButtonStyle(context),
            onPressed: () => context.push('/decisions/${decision.id}'),
            child: Text(loc.agendaListView),
          ),
        ),
      ),
    ];
  }
}
