import 'package:flutter/material.dart';
import 'package:qfqq/common/providers/notification_settings_provider.dart';
import 'package:qfqq/common/services/notification_settings_service.dart';
import 'package:qfqq/generated/l10n.dart';

class NotificationTile extends StatefulWidget {
  final NotificationOffset setting;
  final bool isSavingOffset;
  final bool isSavingActive;
  final ValueChanged<bool> onToggleActive;
  final Future<void> Function(Duration) onSelectOffset;

  const NotificationTile({
    super.key,
    required this.setting,
    required this.isSavingOffset,
    required this.isSavingActive,
    required this.onToggleActive,
    required this.onSelectOffset,
  });

  @override
  State<NotificationTile> createState() => _NotificationTileState();
}

class _NotificationTileState extends State<NotificationTile> {
  static const _maxOffsetMicroseconds = 31 * Duration.microsecondsPerDay;

  late final TextEditingController _controller;
  late final FocusNode _focusNode;
  bool _invalid = false;
  String? _pendingText;
  Future<void>? _pendingSave;

  @override
  void initState() {
    super.initState();
    _controller = TextEditingController(
      text: _formatOffset(widget.setting.offset),
    );
    _focusNode = FocusNode()..addListener(_onFocusChange);
  }

  @override
  void didUpdateWidget(NotificationTile oldWidget) {
    super.didUpdateWidget(oldWidget);
    if ((oldWidget.isSavingOffset && !widget.isSavingOffset) ||
        (oldWidget.setting.offset != widget.setting.offset &&
            !_focusNode.hasFocus)) {
      _controller.text = _formatOffset(widget.setting.offset);
      _pendingText = null;
      _invalid = false;
    }
  }

  @override
  void dispose() {
    _focusNode.removeListener(_onFocusChange);
    _focusNode.dispose();
    _controller.dispose();
    super.dispose();
  }

  void _onFocusChange() {
    if (!_focusNode.hasFocus) _saveOffset();
  }

  void _saveOffset() {
    final text = _controller.text.trim();
    if (text == _pendingText || widget.isSavingOffset) return;
    if (text == _formatOffset(widget.setting.offset)) {
      setState(() => _invalid = false);
      return;
    }

    final offset = _parseOffset(text);
    if (offset == null) {
      setState(() => _invalid = true);
      return;
    }

    setState(() => _invalid = false);
    if (offset == widget.setting.offset) {
      _controller.text = _formatOffset(offset);
      return;
    }
    _pendingText = text;
    final save = widget.onSelectOffset(offset);
    _pendingSave = save;
    _finishSave(save);
  }

  Future<void> _finishSave(Future<void> save) async {
    await save;
    if (!mounted) return;
    setState(() {
      _pendingSave = null;
      _pendingText = null;
      _controller.text = _formatOffset(widget.setting.offset);
    });
  }

  static String _formatOffset(Duration offset) {
    if (offset.inMicroseconds % Duration.microsecondsPerMinute != 0 ||
        offset.isNegative) {
      final microseconds = offset.inMicroseconds.abs();
      final seconds = microseconds ~/ Duration.microsecondsPerSecond;
      final fraction = microseconds % Duration.microsecondsPerSecond;
      final decimal =
          fraction == 0
              ? ''
              : '.${fraction.toString().padLeft(6, '0').replaceFirst(RegExp(r'0+$'), '')}';
      return '${offset.isNegative ? '-' : ''}$seconds${decimal}s';
    }
    final hours = offset.inMinutes ~/ 60;
    final minutes = offset.inMinutes % 60;
    if (hours == 0) return '${minutes}m';
    return minutes == 0 ? '${hours}h' : '${hours}h ${minutes}m';
  }

  static Duration? _parseOffset(String input) {
    const maxMicroseconds = 9223372036854775807;
    final text = input.trim().toLowerCase();
    final clock = RegExp(r'^(\d+):(\d{1,2})$').firstMatch(text);
    if (clock != null) {
      final hours = int.tryParse(clock[1]!);
      final minutes = int.tryParse(clock[2]!);
      if (hours == null ||
          minutes == null ||
          minutes >= 60 ||
          hours > (maxMicroseconds ~/ Duration.microsecondsPerHour)) {
        return null;
      }
      final hourMicros = hours * Duration.microsecondsPerHour;
      final minuteMicros = minutes * Duration.microsecondsPerMinute;
      if (minuteMicros > maxMicroseconds - hourMicros) return null;
      final total = hourMicros + minuteMicros;
      if (total > _maxOffsetMicroseconds) return null;
      return Duration(microseconds: total);
    }

    if (RegExp(r'^\d+$').hasMatch(text)) {
      final minutes = int.tryParse(text);
      if (minutes == null ||
          minutes > _maxOffsetMicroseconds ~/ Duration.microsecondsPerMinute) {
        return null;
      }
      return Duration(minutes: minutes);
    }

    final token = RegExp(
      r'(\d+(?:\.\d{1,6})?)\s*(days?|jours?|d|j|hours?|heures?|h|minutes?|mins?|m|secondes?|seconds?|secs?|s)',
    );
    var position = 0;
    var total = 0;
    final usedUnits = <int>{};
    for (final match in token.allMatches(text)) {
      if (text.substring(position, match.start).trim().isNotEmpty) return null;
      final unit = match[2]!;
      final multiplier = switch (unit[0]) {
        'd' || 'j' => Duration.microsecondsPerDay,
        'h' => Duration.microsecondsPerHour,
        'm' => Duration.microsecondsPerMinute,
        _ => Duration.microsecondsPerSecond,
      };
      if (!usedUnits.add(multiplier)) return null;
      final parts = match[1]!.split('.');
      if (parts.length > 1 && multiplier != Duration.microsecondsPerSecond) {
        return null;
      }
      final amount = int.tryParse(parts[0]);
      if (amount == null || amount > (maxMicroseconds - total) ~/ multiplier) {
        return null;
      }
      total += amount * multiplier;
      if (parts.length > 1) {
        final fraction = int.parse(parts[1].padRight(6, '0'));
        if (fraction > maxMicroseconds - total) return null;
        total += fraction;
      }
      position = match.end;
    }
    if (position == 0 || text.substring(position).trim().isNotEmpty) {
      return null;
    }
    if (total > _maxOffsetMicroseconds) return null;
    return Duration(microseconds: total);
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final loc = S.of(context);
    final isSaving = widget.isSavingOffset || widget.isSavingActive;
    final title = switch (widget.setting.type) {
      NotificationType.meetingStart => loc.profilePageNotificationMeetingStart,
      NotificationType.decisionDue => loc.profilePageNotificationDecisionDue,
      NotificationType.meetingStarted =>
        loc.profilePageNotificationMeetingStarted,
      NotificationType.chatMessageSent =>
        loc.profilePageNotificationChatMessageSent,
    };
    final subtitle = switch (widget.setting.type) {
      NotificationType.meetingStart =>
        loc.profilePageNotificationMeetingStartSubtitle,
      NotificationType.decisionDue =>
        loc.profilePageNotificationDecisionDueSubtitle,
      NotificationType.meetingStarted =>
        loc.profilePageNotificationMeetingStartedSubtitle,
      NotificationType.chatMessageSent =>
        loc.profilePageNotificationChatMessageSentSubtitle,
    };

    return Card(
      elevation: 0,
      margin: const EdgeInsets.only(bottom: 12),
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(14),
        side: BorderSide(
          color: theme.colorScheme.outlineVariant.withAlpha(120),
        ),
      ),
      color: theme.colorScheme.surface,
      child: Padding(
        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 10),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Row(
              children: [
                Expanded(
                  child: Tooltip(
                    message: subtitle,
                    waitDuration: const Duration(milliseconds: 300),
                    child: Text(
                      title,
                      style: theme.textTheme.titleMedium?.copyWith(
                        fontWeight: FontWeight.w600,
                        fontSize: 15,
                      ),
                    ),
                  ),
                ),
                const SizedBox(width: 8),
                if (widget.isSavingActive)
                  const SizedBox(
                    width: 28,
                    height: 28,
                    child: Padding(
                      padding: EdgeInsets.all(4),
                      child: CircularProgressIndicator(strokeWidth: 2),
                    ),
                  )
                else
                  Tooltip(
                    message:
                        widget.setting.isActive
                            ? loc.profilePageNotificationSilenceTooltip
                            : loc.profilePageNotificationEnableTooltip,
                    waitDuration: const Duration(milliseconds: 150),
                    child: Switch(
                      value: widget.setting.isActive,
                      onChanged:
                          isSaving
                              ? null
                              : (active) async {
                                if (_focusNode.hasFocus) _saveOffset();
                                _focusNode.unfocus();
                                final pendingSave = _pendingSave;
                                if (pendingSave != null) await pendingSave;
                                if (mounted) widget.onToggleActive(active);
                              },
                    ),
                  ),
              ],
            ),
            if (widget.setting.isActive &&
                NotificationSettingsNotifier.hasOffset(widget.setting.type))
              TextField(
                controller: _controller,
                focusNode: _focusNode,
                enabled: !isSaving,
                onChanged: (_) {
                  if (_invalid) setState(() => _invalid = false);
                },
                onSubmitted: (_) => _saveOffset(),
                onTapOutside: (_) => _focusNode.unfocus(),
                decoration: InputDecoration(
                  hintText: loc.profilePageNotificationOffsetLabel,
                  prefixText: '${loc.profilePageNotificationOffsetLabel} ',
                  errorText:
                      _invalid
                          ? '${loc.profilePageNotificationOffsetInvalid}\n'
                              '${loc.profilePageNotificationOffsetHint}'
                          : null,
                  errorMaxLines: 4,
                  suffixIcon:
                      widget.isSavingOffset
                          ? const Padding(
                            padding: EdgeInsets.all(14),
                            child: CircularProgressIndicator(strokeWidth: 2),
                          )
                          : null,
                ),
              ),
          ],
        ),
      ),
    );
  }
}
