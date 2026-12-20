import 'package:flutter/material.dart';
import 'package:qfqq/common/models/filters/project_filter.dart';
import 'package:qfqq/common/view_models/project_page_view_model.dart';
import 'package:qfqq/common/widgets/filters/filter_modal_template.dart';
import 'package:qfqq/common/widgets/filters/project_filter_input.dart';
import 'package:qfqq/common/widgets/reusables/default_text_field.dart';
import 'package:qfqq/generated/l10n.dart';

class ProjectFilterWidget extends StatelessWidget {
  final ProjectPageViewModelState vm;

  const ProjectFilterWidget({super.key, required this.vm});

  @override
  Widget build(BuildContext context) {
    final loc = S.of(context);
    final colorScheme = Theme.of(context).colorScheme;

    return Padding(
      padding: const EdgeInsets.all(8),
      child: IntrinsicHeight(
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Expanded(
              child: DefaultTextField(
                initialValue: vm.searchQuery,
                onChanged: vm.onSearchQueryChanged,
                hintText: loc.searchTitleIdHint,
              ),
            ),
            const SizedBox(width: 8),
            AspectRatio(
              aspectRatio: 1,
              child: IconButton.filled(
                style: IconButton.styleFrom(
                  backgroundColor: colorScheme.primary,
                  foregroundColor: colorScheme.onPrimary,
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(6),
                  ),
                ),
                tooltip: loc.commonFilters,
                onPressed: () async {
                  final result = await showDialog<ProjectFilter>(
                    context: context,
                    builder:
                        (context) => FilterModalTemplate<ProjectFilter>(
                          filters: vm.filters,
                          builder:
                              (context, filters) =>
                                  ProjectFilterInput(filters: filters),
                        ),
                  );
                  if (result != null && vm.mounted) vm.onFiltersChanged(result);
                },
                icon: Badge(
                  isLabelVisible: !vm.filters.isEmpty,
                  label: Text(vm.filters.activeCount.toString()),
                  child: const Icon(Icons.manage_search),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
