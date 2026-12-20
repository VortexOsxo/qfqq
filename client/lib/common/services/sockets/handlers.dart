import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:qfqq/common/providers/chats_provider.dart';
import 'package:qfqq/common/providers/decisions_provider.dart';
import 'package:qfqq/common/providers/meeting_agendas_provider.dart';
import 'package:qfqq/common/providers/router_provider.dart';
import 'package:qfqq/common/services/auth_service.dart';
import 'package:qfqq/common/services/sockets/web_socket_service.dart';

abstract class SocketHandlerService {
  final Ref ref;
  bool isActive;
  
  SocketHandlerService(this.ref, this.isActive);

  void handleEvent(dynamic event);
  void activate();
  void deactivate();
  Future<void> refresh();
}

class ChatHandlerService extends SocketHandlerService {
  ChatHandlerService({required Ref ref}) : super(ref, true);

  @override
  void handleEvent(event) {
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

  @override
  void activate() {
    final userId = ref.read(authStateProvider.select((s) => s.user?.id));
    if (userId == null) return;

    WebSocketService.send('chat', 'join', {"userId": userId});
  }

  @override
  void deactivate() {
    WebSocketService.send('chat', 'leave', {});
  }

  @override
  Future<void> refresh() async {
    await ref.read(chatsProvider.notifier).loadChats();
    ref.invalidate(chatMessagesProvider);
  }
}

class MeetingHandlerService extends SocketHandlerService {
  MeetingHandlerService({required Ref ref}) : super(ref, false);

  int _activation = 0;

  @override
  void handleEvent(event) {
    final meetingService = ref.read(meetingAgendaServiceProvider);

    if (event["type"] == "decision") {
      ref.read(decisionsServiceProvider).reload();
    } else if (event["type"] == "start") {
      meetingService.onMeetingStart();
    } else if (event["type"] == "end") {
      meetingService.onMeetingEnd();
    }
  }

  @override
  void activate() async {
    final activation = ++_activation;

    final code = await ref.read(meetingAgendaServiceProvider).getMeetingCode();
    if (activation != _activation || !isActive) return;

    WebSocketService.send("meeting", "join", {"code": code});
  }

  @override
  void deactivate() {
    _activation++;
    WebSocketService.send("meeting", "leave", {});
  }

  @override
  Future<void> refresh() async {
    await Future.wait([
      ref.read(meetingAgendaServiceProvider).refreshMeetingAgendas(),
      ref.read(decisionsServiceProvider).reload(),
    ]);
  }
}
