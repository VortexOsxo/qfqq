import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:qfqq/common/providers/chats_provider.dart';
import 'package:qfqq/generated/l10n.dart';

class ChatMessageInput extends ConsumerStatefulWidget {
  const ChatMessageInput({super.key});

  @override
  ConsumerState<ChatMessageInput> createState() => _ChatMessageInputState();
}

class _ChatMessageInputState extends ConsumerState<ChatMessageInput> {
  final _controller = TextEditingController();

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  Future<void> _send() async {
    final chatId = ref.read(chatUiProvider).chatId;
    final content = _controller.text.trim();
    if (chatId == null || content.isEmpty) return;

    try {
      ref.read(chatMessagesProvider(chatId).notifier).sendMessage(chatId, content);
      _controller.clear();
    } finally { }
  }

  @override
  Widget build(BuildContext context) {
    final loc = S.of(context);
    final canSend = _controller.text.trim().isNotEmpty;

    return Padding(
      padding: const EdgeInsets.all(12),
      child: Row(
        children: [
          Expanded(
            child: TextField(
              controller: _controller,
              onChanged: (_) => setState(() {}),
              onEditingComplete: () {},
              onSubmitted: (_) => _send(),
              decoration: InputDecoration(
                hintText: loc.chatMessageHint,
                border: const OutlineInputBorder(),
              ),
            ),
          ),
          IconButton(
            tooltip: loc.chatMessageSend,
            onPressed: canSend ? _send : null,
            icon: const Icon(Icons.send),
          ),
        ],
      ),
    );
  }
}
