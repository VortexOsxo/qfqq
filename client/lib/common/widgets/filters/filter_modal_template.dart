import 'package:flutter/material.dart';
import 'package:qfqq/common/models/filters/filter_model.dart';
import 'package:qfqq/generated/l10n.dart';

class FilterModalTemplate<T extends FilterModel<T>> extends StatelessWidget {
  final T filters;
  final Widget Function(BuildContext, T) builder;

  FilterModalTemplate({super.key, required T filters, required this.builder})
    : filters = filters.copy();

  @override
  Widget build(BuildContext context) {
    final loc = S.of(context);

    return AlertDialog(
      content: SizedBox(width: 360, child: builder(context, filters)),
      scrollable: true,
      actions: [
        TextButton(
          onPressed: () => Navigator.pop<T>(context, filters.empty()),
          child: Text(loc.commonReset),
        ),
        TextButton(
          onPressed: () => Navigator.pop<T>(context, filters.copy()),
          child: Text(loc.commonConfirm),
        ),
      ],
    );
  }
}
