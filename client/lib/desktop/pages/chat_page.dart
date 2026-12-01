import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:qfqq/common/providers/chats_provider.dart';
import 'package:qfqq/common/widgets/chat_page/chat_header.dart';
import 'package:qfqq/common/widgets/chat_page/chat_list.dart';
import 'package:qfqq/common/widgets/chat_page/chat_message_input.dart';
import 'package:qfqq/common/widgets/chat_page/chat_messages.dart';
import 'package:qfqq/common/widgets/chat_page/create_chat_form.dart';

class ChatPage extends ConsumerStatefulWidget {
  const ChatPage({super.key});

  @override
  ConsumerState<ChatPage> createState() => _ChatPageState();
}

class _ChatPageState extends ConsumerState<ChatPage> {
  @override
  Widget build(BuildContext context) {
    final chats = ref.watch(chatsProvider);

    final selectedChat = ref.watch(selectedChatProvider);
    final showCreation = selectedChat == null || ref.watch(chatUiProvider).showCreation;

    final chatContent =
        showCreation
            ? const CreateChatForm()
            : Column(
              children: [
                ChatHeader(),
                const Divider(height: 1),
                Expanded(child: ChatMessages(chatId: selectedChat.id)),
                const ChatMessageInput(),
              ],
            );

    return Row(
      children: [
        SizedBox(width: 240, child: ChatSidebar(chats: chats)),
        const VerticalDivider(width: 1),
        Expanded(child: chatContent),
      ],
    );
  }
}
