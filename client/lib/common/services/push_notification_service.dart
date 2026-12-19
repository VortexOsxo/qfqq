import 'dart:async';
import 'dart:convert';
import 'package:firebase_messaging/firebase_messaging.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:qfqq/common/models/states/auth_state.dart';
import 'package:qfqq/common/providers/chats_provider.dart';
import 'package:qfqq/common/providers/locale_provider.dart';
import 'package:qfqq/common/providers/router_provider.dart';
import 'package:qfqq/common/services/auth_service.dart';
import 'package:qfqq/common/services/qfqq_http_client.dart';
import 'package:qfqq/common/utils/is_id_valid.dart';
import 'package:qfqq/common/utils/platform.dart';

final pushNotificationServiceProvider = Provider((ref) {
  return PushNotificationService(
    ref.read(qfqqHttpClientProvider),
    ref.read(authStateProvider.notifier),
    ref.read(localeProvider.notifier),
    ref
  );
});

class PushNotificationService {
  static final FirebaseMessaging _messaging = FirebaseMessaging.instance;
  final QfqqHttpClient _http;
  final LocaleNotifier _locale;
  final Ref ref;
  
  int? userId;

  StreamSubscription<RemoteMessage>? _openedAppSubscription;
  StreamSubscription<String>? _tokenRefreshSubscription;

  PushNotificationService(this._http, AuthService authService, this._locale, this.ref) {
    authService.connectionNotifier.subscribe(_initialize);
    authService.disconnectionNotifier.subscribe((_) => _clear(null));
  }

  Future<void> _initialize(AuthState auth) async {
    _clear(auth.user?.id);
    _openedAppSubscription = FirebaseMessaging.onMessageOpenedApp.listen(_onMessageOpened);

    _requestPermissions();
    _checkInitialMessage();
  }

  void _clear(int? newUserId) {
    userId = newUserId;
    _openedAppSubscription?.cancel();
    _tokenRefreshSubscription?.cancel();
  }

  Future<void> _requestPermissions() async {
    final int? requestingUserId = userId;

    final permission = await _messaging.requestPermission(alert: true, badge: true, sound: true);
    if (permission.authorizationStatus == AuthorizationStatus.denied) return;

    _tokenRefreshSubscription = _messaging.onTokenRefresh
      .listen((newToken) async { await _registerToken(requestingUserId); });

    if (isIOS) {
      _handleRequestPermissionsIos(requestingUserId);
    } else {
      _handleRequestPermissionsAndroid(requestingUserId);
    }
  }

  Future<void> _handleRequestPermissionsAndroid(int? requestingId) async => await _registerToken(requestingId);

  Future<void> _handleRequestPermissionsIos(int? requestingId) async {
    await _messaging.setForegroundNotificationPresentationOptions(alert: true, badge: true, sound: true);
    while (userId == requestingId) {
      try {
        if (await _messaging.getAPNSToken() != null) {
          await _registerToken(requestingId);
          return;
        }
      } on Exception { }
      await Future<void>.delayed(const Duration(seconds: 3));
    }
  }

  Future<void> _registerToken(int? requestingId) async {
    final token = await _messaging.getToken();
    if (token == null || !isIdValid(userId) || userId != requestingId) return;

    await _http.post(
      _http.getUri('users/$requestingId/fcm'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({'fcm': token, 'locale': _locale.getLocaleCode()}),
    );
  }

  Future<void> _checkInitialMessage() async {
    final message = await FirebaseMessaging.instance.getInitialMessage();

    if (message != null) {
      _onMessageOpened(message);
    }
  }

  void _onMessageOpened(RemoteMessage message) {
    final data = message.data;
    final type = data['type'];
    final id = data['id'];

    if (id == null) return;

    final router = ref.read(routerProvider);
    if (type == 'MeetingStart' || type == 'MeetingStarted') {
      router.go('/agendas/$id');
    } else if (type == 'DecisionDue') {
      router.go('/decisions/$id');
    } else if (type == 'ChatMessageSent') {
      final chatService = ref.read(chatUiProvider.notifier);
      int chatId = int.parse(data['chatId']);
      chatService.selectChat(chatId);

      final messagesService = ref.read(chatMessagesProvider(chatId).notifier);
      messagesService.onMessageReceived();

      router.go(isMobile ? '/chat/view' : '/chat');
    }
  }
}
