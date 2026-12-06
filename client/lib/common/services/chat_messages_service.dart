import 'dart:convert';

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:qfqq/common/models/chat_message.dart';
import 'package:qfqq/common/models/enums/id_selection_enum.dart';
import 'package:qfqq/common/services/qfqq_http_client.dart';
import 'package:qfqq/common/services/web_socket_service.dart';
import 'package:qfqq/common/utils/is_id_valid.dart';

class ChatMessagesState {
  final List<ChatMessage> messages;
  final LastMessageSeen? lastSeen;

  const ChatMessagesState({required this.messages, this.lastSeen});

  ChatMessagesState copyWith({
    List<ChatMessage>? messages,
    LastMessageSeen? lastSeen,
  }) {
    return ChatMessagesState(
      messages: messages ?? this.messages,
      lastSeen: lastSeen ?? this.lastSeen,
    );
  }

  ChatMessagesState addMessage(ChatMessage message) {
    return ChatMessagesState(
      messages: [message, ...messages],
      lastSeen: LastMessageSeen(messageId: message.id, sentAt: DateTime.now()),
    );
  }
}

const limit = 50;

class ChatMessagesService extends StateNotifier<ChatMessagesState> {
  final QfqqHttpClient _http;
  final int chatId;
  final int userId;

  ChatMessagesService(this._http, {required this.chatId, required this.userId})
    : super(ChatMessagesState(messages: [])) {
    _load();
  }

  Future<int> sendMessage(int chatId, String content) async {
    final newMsg = ChatMessage(
      id: IdSelection.unset.value,
      senderId: userId,
      content: content,
      sentAt: DateTime.now(),
    );
    state = state.addMessage(newMsg);

    final response = await _http.post(
      _http.getUri('chats/$chatId/messages'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({'content': content}),
    );
    if (response.statusCode == 201) {
      WebSocketService.send('chat', 'sendMessage', {'chatId': chatId});
      final createdMsg = ChatMessage.fromJson(jsonDecode(response.body));
      final updatedMessages =
          state.messages
              .map(
                (message) => identical(message, newMsg) ? createdMsg : message,
              )
              .toList();
      state = state.copyWith(
        messages: [
          ...updatedMessages.where((message) => isIdValid(message.id)),
          ...updatedMessages.where((message) => !isIdValid(message.id)),
        ],
        lastSeen: LastMessageSeen(messageId: createdMsg.id, sentAt: createdMsg.sentAt)
      );
    } else {
      // TODO: add an error message or something
      final cleanedMessages = state.messages.where(
        (m) => m.id != IdSelection.unset.value || m.content != content,
      );
      state = state.copyWith(messages: cleanedMessages.toList());
    }
    return response.statusCode;
  }

  void onMessageReceived() async {
    final uri = _http
        .getUri('chats/$chatId/messages/unseen')
        .replace(queryParameters: {'limit': '$limit'});

    final response = await _http.get(uri);
    if (response.statusCode != 200) return;

    final body = jsonDecode(response.body);
    final messages = body['messages'] as List<dynamic>;

    final newMessages = messages.map((item) => ChatMessage.fromJson(item)).toList();
    final newLastSeen = body['lastSeen'] != null ? LastMessageSeen.fromJson(body['lastSeen']) : null;

    if (newMessages.length == limit) {
      state = state.copyWith(messages: newMessages, lastSeen: newLastSeen);
      return;
    }

    final currentMessages = state.messages;

    bool foundLastSeen = false;
    bool removedAllUnverified = false;

    int index = 0;

    while (currentMessages.length > index &&
        (!foundLastSeen || !removedAllUnverified)) {
      final nextMessage = currentMessages[index];

      removedAllUnverified = isIdValid(nextMessage.id);
      foundLastSeen = nextMessage.id == newLastSeen?.messageId;
      if (foundLastSeen && removedAllUnverified) break;

      index += 1;
    }

    final keptMessages = [...newMessages, ...currentMessages.sublist(index)];
    state = state.copyWith(
      messages: keptMessages,
      lastSeen: newLastSeen,
    );
  }

  Future<void> updateLastSeen(int messageId) async {
    await _http.put(
      _http.getUri('chats/$chatId/participants/me/last-seen'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({'messageId': messageId}),
    );
    if (!mounted) return;
    state = state.copyWith(lastSeen: LastMessageSeen(messageId: messageId, sentAt: DateTime.now()));
  }

  void _load() async {
    final messagesUri = _http
        .getUri('chats/$chatId/messages')
        .replace(queryParameters: {'limit': '$limit'});

    final messagesResponse = await _http.get(messagesUri);
    if (messagesResponse.statusCode != 200) return;

    final data = jsonDecode(messagesResponse.body) as List<dynamic>;
    final messages = data.map((item) => ChatMessage.fromJson(item)).toList();

    final lastUri = _http.getUri('chats/$chatId/participants/me/last-seen');
    final lastResponse = await _http.get(lastUri);

    LastMessageSeen? last;
    if (lastResponse.statusCode == 200) {
      final lastSeenData = jsonDecode(lastResponse.body);
      if (lastSeenData != null) {
        last = LastMessageSeen.fromJson(lastSeenData);
      }
    }

    state = ChatMessagesState(messages: messages, lastSeen: last);
  }
}
