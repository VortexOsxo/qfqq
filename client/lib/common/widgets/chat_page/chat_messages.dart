import 'package:collection/collection.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:qfqq/common/models/chat_message.dart';
import 'package:qfqq/common/models/user.dart';
import 'package:qfqq/common/providers/chats_provider.dart';
import 'package:qfqq/common/providers/users_provider.dart';
import 'package:qfqq/common/services/auth_service.dart';
import 'package:qfqq/common/utils/fromatting.dart';
import 'package:qfqq/common/utils/is_id_valid.dart';
import 'package:qfqq/common/widgets/chat_page/chat_read_tracker.dart';
import 'package:qfqq/generated/l10n.dart';

class ChatMessages extends ConsumerWidget {
  final int chatId;

  const ChatMessages({super.key, required this.chatId});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final loc = S.of(context);
    final users = ref.watch(usersProvider);
    final currentUser = ref.watch(authStateProvider.select((state) => state.user));

    final messagesState = ref.watch(chatMessagesProvider(chatId));
    final messages = messagesState.messages;
    final lastSeen = messagesState.lastSeen;
    final messagesService = ref.read(chatMessagesProvider(chatId).notifier);
    final chatsService = ref.read(chatsProvider.notifier);
    final authService = ref.read(authStateProvider.notifier);
    final sessionId = authService.getSessionId();

    ChatMessage? latestMessage = findLatestValidMessage(messages);

    final content = messages.isEmpty ? Center(child: Text(loc.chatMessagesEmpty)) : ListView.builder(
      reverse: true,
      padding: const EdgeInsets.all(16),
      itemCount: messages.length + (messagesState.hasMore ? 1 : 0),
      itemBuilder: (context, index) {
        if (index == messages.length) {
          return _expandButton(ref, loc, messagesState.isLoadingMore);
        }
        final message = messages[index];


        final messageWidget = _message(context, users, currentUser, message);

        if (index + 1 == messages.length && lastSeen == null) {
          return Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [_unseenDivider(context, loc), messageWidget],
          );
        } else if (lastSeen?.messageId == message.id && index != 0) {
          return Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [messageWidget, _unseenDivider(context, loc)],
          );
        }

        return messageWidget;
      },
    );
    return ChatReadTracker(
      chatId: chatId,
      lastMessageId: latestMessage?.id,
      saveLastSeen: (int messageId) async {
        if (sessionId.isEmpty || !authService.mounted ||
            authService.getSessionId() != sessionId || !messagesService.mounted) {
          return;
        }
        await messagesService.updateLastSeen(messageId);
        if (authService.mounted && authService.getSessionId() == sessionId &&
            chatsService.mounted) {
          chatsService.updateIsUpToDate(chatId, true);
        }
      },
      child: content,
    );
  }

  Widget _unseenDivider(BuildContext context, S loc) {
    final theme = Theme.of(context);
    final color = theme.colorScheme.primary;
    return Row(
      children: [
        Expanded(child: Divider(color: color)),
        Padding(
          padding: const EdgeInsets.symmetric(horizontal: 8),
          child: Text(
            loc.chatMessagesUnseen,
            style: theme.textTheme.labelMedium?.copyWith(color: color),
          ),
        ),
        Expanded(child: Divider(color: color)),
      ],
    );
  }

  Widget _expandButton(WidgetRef ref, S loc, bool isLoadingMore) {
    return TextButton(
      onPressed: isLoadingMore
          ? null
          : () => ref.read(chatMessagesProvider(chatId).notifier).loadMore(),
      child: isLoadingMore
          ? const SizedBox(
              width: 16,
              height: 16,
              child: CircularProgressIndicator(strokeWidth: 2),
            )
          : Text(loc.chatMessagesLoadOlder),
    );
  }

  Widget _message(BuildContext context, List<User> users, User? currentUser, ChatMessage message) {

    final isOwnMessage = message.senderId == currentUser?.id;
    final colorScheme = Theme.of(context).colorScheme;

    final sender = users.firstWhereOrNull((user) => user.id == message.senderId);
    final senderName = sender?.displayName;

    return Padding(
      padding: const EdgeInsets.only(bottom: 12),
      child: Column(
        crossAxisAlignment:
            isOwnMessage ? CrossAxisAlignment.end : CrossAxisAlignment.start,
        children: [
          Text(
            '$senderName · ${formatDate(context, message.sentAt.toLocal())}',
            style: Theme.of(context).textTheme.bodySmall,
          ),
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
            decoration: BoxDecoration(
              color:
                  isOwnMessage
                      ? colorScheme.primaryContainer
                      : colorScheme.surfaceContainerHighest,
              borderRadius: BorderRadius.circular(12),
            ),
            child: Text(
              message.content,
              style: TextStyle(
                color:
                    isOwnMessage
                        ? colorScheme.onPrimaryContainer
                        : colorScheme.onSurface,
              ),
            ),
          ),
        ],
      ),
    );
  }

  ChatMessage? findLatestValidMessage(List<ChatMessage> messages) {
    for (var message in messages) {
      if (isIdValid(message.id)) {
        return message;
      }
    }
    return null;
  }
}
