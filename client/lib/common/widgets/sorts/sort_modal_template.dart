import 'package:flutter/material.dart';
import 'package:qfqq/common/theme/styles.dart';
import 'package:qfqq/common/widgets/dropdowns/default_dropdown_menu.dart';
import 'package:qfqq/generated/l10n.dart';

class SortModalTemplate<T extends Object> extends StatefulWidget {
  final String title;
  final T initialSort;
  final T defaultSort;
  final List<(T, String)> options;

  const SortModalTemplate({
    super.key,
    required this.title,
    required this.initialSort,
    required this.defaultSort,
    required this.options,
  });

  @override
  State<SortModalTemplate<T>> createState() => _SortModalTemplateState<T>();
}

class _SortModalTemplateState<T extends Object>
    extends State<SortModalTemplate<T>> {
  late T selectedSort = widget.initialSort;

  @override
  Widget build(BuildContext context) {
    final loc = S.of(context);

    return AlertDialog(
      scrollable: true,
      content: SizedBox(
        width: 360,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          mainAxisSize: MainAxisSize.min,
          children: [
            buildSectionHeading(widget.title, Icons.sort, Theme.of(context)),
            const SizedBox(height: 6),
            DefaultDropdownMenu<T>(
              width: null,
              initialSelection: selectedSort,
              onSelected: (value) {
                if (value != null) setState(() => selectedSort = value);
              },
              entries: [
                for (final (value, label) in widget.options)
                  DropdownMenuEntry<T>(value: value, label: label),
              ],
            ),
          ],
        ),
      ),
      actions: [
        TextButton(
          onPressed: () => Navigator.pop<T>(context, widget.defaultSort),
          child: Text(loc.commonReset),
        ),
        TextButton(
          onPressed: () => Navigator.pop<T>(context, selectedSort),
          child: Text(loc.commonConfirm),
        ),
      ],
    );
  }
}
