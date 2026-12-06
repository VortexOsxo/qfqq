import 'dart:async';

import 'package:flutter/material.dart';

class ChatReadTracker extends StatefulWidget {
  final int chatId;
  final int? lastMessageId;
  final Future<void> Function(int messageId) saveLastSeen;
  final Widget child;

  const ChatReadTracker({
    super.key,
    required this.chatId,
    required this.lastMessageId,
    required this.saveLastSeen,
    required this.child,
  });

  @override
  State<ChatReadTracker> createState() => _ChatReadTrackerState();
}

class _ChatReadTrackerState extends State<ChatReadTracker> {
  void _save(ChatReadTracker tracker) {
    final messageId = tracker.lastMessageId;
    if (messageId == null) return;

    unawaited(tracker.saveLastSeen(messageId));
  }

  @override
  void didUpdateWidget(ChatReadTracker oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.chatId != widget.chatId) {
      _save(oldWidget);
    }
  }

  @override
  void dispose() {
    _save(widget);
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => widget.child;
}
