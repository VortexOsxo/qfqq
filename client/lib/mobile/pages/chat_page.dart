import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:qfqq/common/providers/chats_provider.dart';
import 'package:qfqq/common/widgets/chat_page/chat_header.dart';
import 'package:qfqq/common/widgets/chat_page/chat_list.dart';
import 'package:qfqq/common/widgets/chat_page/chat_message_input.dart';
import 'package:qfqq/common/widgets/chat_page/chat_messages.dart';
import 'package:qfqq/generated/l10n.dart';

class MobileChatListPage extends ConsumerWidget {
  const MobileChatListPage({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final chats = ref.watch(chatsProvider);
    final loc = S.of(context);

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Expanded(child: ChatSidebar(chats: chats)),
        Padding(
            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
            child: FilledButton.icon(
              onPressed: () => context.push('/chat/create'),
              label: Text(loc.chatCreateNew),
            ),
          ),
      ],
    );
  }
}

class MobileChatPage extends ConsumerWidget {
  const MobileChatPage({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final chatId = ref.watch(chatUiProvider.select((s) => s.chatId));

    return Column(
      children: [
        ChatHeader(),
        const Divider(height: 1),
        Expanded(child: ChatMessages(chatId: chatId!)),
        ChatMessageInput(),
      ],
    );
  }
}
