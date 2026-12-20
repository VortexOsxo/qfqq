import 'package:flutter/material.dart';
import 'package:qfqq/common/utils/platform.dart';

// Buttons

ButtonStyle squareButtonStyle(BuildContext context) {
  final theme = Theme.of(context);

  return ElevatedButton.styleFrom(
    backgroundColor: theme.primaryColor,
    foregroundColor: Colors.white,
    elevation: 8,
    padding: EdgeInsets.symmetric(horizontal: 24, vertical: 16),
    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(8)),
    textStyle: TextStyle(fontSize: 18, fontWeight: FontWeight.w600),
  );
}

ButtonStyle squareButtonStyleSmall(BuildContext context) {
  return squareButtonStyle(context).copyWith(
    padding: WidgetStateProperty.all(EdgeInsets.symmetric(horizontal: 16, vertical: 12)),
    textStyle: WidgetStateProperty.all(
      TextStyle(fontSize: 14, fontWeight: FontWeight.w500),
    ),
  );
}

ButtonStyle inplaceTextButtonStyle(BuildContext context) {
  return TextButton.styleFrom(padding: EdgeInsets.zero);
}

TextStyle pageTitleTextStyle(ThemeData theme) {
  return TextStyle(
    fontWeight: FontWeight.bold,
    fontSize: isMobile ? 16 : 24,
    color: theme.primaryColor,
  );
}

TextStyle contentSectionTitleTextStyle(ThemeData theme) {
  return theme.textTheme.titleMedium!.copyWith(fontWeight: FontWeight.bold);
}

InputDecoration chatInputDecoration(
  ColorScheme colorScheme,
  void Function()? onPressed,
  String hint,
  String tooltip,
) {
  return InputDecoration(
    hintText: hint,
    filled: true,
    fillColor: colorScheme.surface,
    border: OutlineInputBorder(
      borderRadius: BorderRadius.circular(12),
      borderSide: BorderSide(width: 2),
    ),
    focusedBorder: OutlineInputBorder(
      borderRadius: BorderRadius.circular(12),
      borderSide: BorderSide(color: colorScheme.primary, width: 2),
    ),
    suffixIcon: Padding(
      padding: EdgeInsetsGeometry.directional(end: 8),
      child: IconButton.filled(
        style: IconButton.styleFrom(
          backgroundColor: colorScheme.primary,
          foregroundColor: colorScheme.onPrimary,
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(6)),
        ),
        tooltip: tooltip,
        onPressed: onPressed,
        icon: const Icon(Icons.near_me_rounded),
      ),
    ),
  );
}

Widget buildSectionHeading(String title, IconData icon, ThemeData theme) {
  return Padding(
    padding: const EdgeInsets.only(bottom: 12),
    child: Row(
      children: [
        Icon(icon, size: 20, color: theme.colorScheme.primary),
        const SizedBox(width: 8),
        Text(
          title,
          style: theme.textTheme.titleSmall?.copyWith(
            fontWeight: FontWeight.w600,
          ),
        ),
      ],
    ),
  );
}
