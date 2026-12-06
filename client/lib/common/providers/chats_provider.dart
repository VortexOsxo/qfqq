import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:qfqq/common/models/chat.dart';
import 'package:qfqq/common/providers/router_provider.dart';
import 'package:qfqq/common/services/auth_service.dart';
import 'package:qfqq/common/services/chat_messages_service.dart';
import 'package:qfqq/common/services/chat_service.dart';
import 'package:qfqq/common/services/qfqq_http_client.dart';
import 'package:qfqq/common/services/web_socket_service.dart';

final StateNotifierProvider<ChatService, List<Chat>> chatsProvider =
    StateNotifierProvider<ChatService, List<Chat>>(
  (ref) => ChatService(
    ref.read(qfqqHttpClientProvider),
    ref.read(authStateProvider.notifier),
  ),
);

const chatMessagesPageSize = 25;

final chatMessagesLimitProvider = StateProvider.autoDispose.family<int, int>(
  (ref, chatId) => chatMessagesPageSize,
);

final chatMessagesProvider = StateNotifierProvider
    .family<ChatMessagesService, ChatMessagesState, int>((ref, chatId) {
      final userId = ref.watch(authStateProvider.select((s) => s.user?.id)) ?? 0;
      return ChatMessagesService(
        ref.read(qfqqHttpClientProvider),
        userId: userId,
        chatId: chatId,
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


final initializeChatWebsocketHandlerProvider = Provider((ref) {
  void handler(event) {
    if (event["type"] == "receiveMessage") {
      final chatId = event["chatId"] as int;
      final chatMsgsService = ref.read(chatMessagesProvider(chatId).notifier);
      chatMsgsService.onMessageReceived();

      final currentPath = ref.read(routerProvider).routeInformationProvider.value.uri.path;
      final isOnChatPage = (currentPath == '/chat' || currentPath == '/chat/view');
      final isOutdated = ref.read(chatUiProvider.select((s) => s.chatId)) != chatId || !isOnChatPage;

      ref.read(chatsProvider.notifier).onMessageReceived(chatId, isOutdated);
    } else if (event["type"] == "chatCreated") {
      ref.read(chatsProvider.notifier).loadChats();
    }
  }

  WebSocketService.registerHandler('chat', handler);
  return null;
});
