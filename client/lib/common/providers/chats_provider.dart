import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:qfqq/common/models/chat.dart';
import 'package:qfqq/common/services/auth_service.dart';
import 'package:qfqq/common/services/chat_messages_service.dart';
import 'package:qfqq/common/services/chat_service.dart';
import 'package:qfqq/common/services/qfqq_http_client.dart';

final StateNotifierProvider<ChatService, List<Chat>> chatsProvider =
    StateNotifierProvider<ChatService, List<Chat>>(
  (ref) => ChatService(
    ref.read(qfqqHttpClientProvider),
    ref.read(authStateProvider.notifier),
  ),
);

const chatMessagesPageSize = 25;

final chatMessagesProvider = StateNotifierProvider
    .family<ChatMessagesService, ChatMessagesState, int>((ref, chatId) {
      final userId = ref.watch(authStateProvider.select((s) => s.user?.id)) ?? 0;
      return ChatMessagesService(
        ref.read(qfqqHttpClientProvider),
        userId: userId,
        chatId: chatId,
        pageSize: chatMessagesPageSize,
      );
    });

final chatUiProvider = StateNotifierProvider<ChatUiService, ChatUiState>((ref) => ChatUiService());

final selectedChatProvider = Provider<Chat?>((ref) {
  final chats = ref.watch(chatsProvider);
  final uiState = ref.watch(chatUiProvider);

  if (uiState.showCreation) {
    return null;
  }

  for (final chat in chats) {
    if (chat.id == uiState.chatId) return chat;
  }

  return null;
});
