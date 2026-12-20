import 'dart:async';
import 'dart:convert';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:qfqq/common/services/auth_service.dart';
import 'package:qfqq/common/services/sockets/handlers.dart';
import 'package:web_socket_channel/web_socket_channel.dart';

const _websocketUrl = String.fromEnvironment("WEBSOCKET_URL");

// Lowkey, should make the handlers always active and then use the service to know whether to update the data
// The event should also be clear as to what needs to be updated, right now a started meeting could not match the meeting updated

class WebSocketService {
  static WebSocketChannel? channel;
  static Map<String, SocketHandlerService> handlers = {};
  static Ref? ref;
  static bool _needsRefresh = false;

  static void connect() {
    _createHandlers();
    resume();
  }

  static void disconnect() {
    pause();
    _clearHandlers();
  }

  static Future<void> resume() async {
    if (channel != null) return;

    void onDisconnect(WebSocketChannel ws) {
      if (identical(channel, ws)) {
        channel = null;
        _needsRefresh = true;
      }
    }

    final ws = WebSocketChannel.connect(Uri.parse(_websocketUrl));
    channel = ws;

    try {
      await ws.ready;
    } catch (_, _) {
      onDisconnect(ws);
      return;
    }

    if (!identical(channel, ws)) return;

    _activateActiveHandlers();

    ws.stream.listen(
      _onEvent,
      onError: (_) => onDisconnect(ws),
      onDone: () => onDisconnect(ws),
      cancelOnError: true,
    );

    if (_needsRefresh) {
      _needsRefresh = false;
      if (ref!.read(authStateProvider).isAuthenticated) {
        for (final handler in handlers.values) {
          unawaited(handler.refresh());
        }
      }
    }
  }

  static void pause() {
    _needsRefresh = true;
    _deactivateActiveHandlers();
    final ws = channel;
    channel = null;
    ws?.sink.close();
  }

  static void send(String handler, String type, Map<String, dynamic> data) {
    final event = jsonEncode({'handler': handler, 'type': type, ...data});
    channel?.sink.add(event);
  }

  static void _activateActiveHandlers() {
    for (final handler in handlers.values) {
      if (handler.isActive) handler.activate();
    }
  }

  static void activateHandler(String key) {
    final handler = handlers[key]!;
    if (handler.isActive) return;

    handler.isActive = true;
    handler.activate();
  }

  static void _deactivateActiveHandlers() {
    for (final handler in handlers.values) {
      if (handler.isActive) handler.deactivate();
    }
  }

  static void deactivateHandler(String key) {
    final handler = handlers[key];
    if (handler == null || !handler.isActive) return;

    handler.isActive = false;
    handler.deactivate();
  }

  static void _onEvent(dynamic message) {
    final dynamic event;
    try {
      event = jsonDecode(message as String);
    } catch (_) {
      return;
    }

    final handlerKey = event['handler'];

    if (handlerKey == null || !handlers.containsKey(handlerKey)) {
      return;
    }

    final handler = handlers[handlerKey];
    handler?.handleEvent(event);
  }

  static void userConnected() {
    _createHandlers();
    _activateActiveHandlers();
  }

  static void userDisconnected() {
    _deactivateActiveHandlers();
    _clearHandlers();
  }

  static void _createHandlers() {
    handlers = {
      'meeting': MeetingHandlerService(ref: ref!),
      'chat': ChatHandlerService(ref: ref!),
    };
  }

  static void _clearHandlers() => handlers.clear();
}
