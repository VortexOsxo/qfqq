import 'dart:convert';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:qfqq/common/models/decision.dart';
import 'package:qfqq/common/models/errors/decision_errors.dart';
import 'package:qfqq/common/services/auth_service.dart';
import 'package:qfqq/common/services/qfqq_http_client.dart';
import 'package:qfqq/common/services/sockets/web_socket_service.dart';

class DecisionsService extends StateNotifier<List<Decision>> {
  final QfqqHttpClient _http;

  DecisionsService(this._http, AuthService auth) : super([]) {
    auth.connectionNotifier.subscribe((_) => _loadDecisions());
    auth.disconnectionNotifier.subscribe((_) => _clearDecisions());
  }

  Future<void> reload() async {
    await _loadDecisions();
  }

  Future<void> _loadDecisions() async {
    final response = await _http.get(
      _http.getUri('decisions/'),
      headers: {'Content-Type': 'application/json'},
    );

    if (response.statusCode != 200) return;

    final List<dynamic> data = jsonDecode(response.body);
    state = data.map((item) => Decision.fromJson(item)).toList();
  }

  void _clearDecisions() {
    state = [];
  }

  Future<DecisionErrors> createDecision(Decision decision) async {
    final response = await _http.post(
      _http.getUri('decisions'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode(decision),
    );

    dynamic data = jsonDecode(response.body);

    if (response.statusCode == 201) {
      state = [...state, Decision.fromJson(data)];
      WebSocketService.send("meeting", "decision", {});
      return DecisionErrors();
    }
    return DecisionErrors.fromJson(data);
  }

  Future<bool> updateDecisionStatus(
    int decisionId,
    DecisionStatus status,
  ) async {
    final response = await _http.patch(
      _http.getUri('decisions/$decisionId/status'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({'status': status.name}),
    );
    if (response.statusCode != 204) return false;

    Decision update(Decision decision) {
      if (decision.id != decisionId) {
        return decision;
      }

      decision = decision.copyWith(newStatus: status);
      if (status == DecisionStatus.completed) {
        decision.completedDate = DateTime.now().copyWith(
          hour: 0,
          minute: 0,
          second: 0,
          millisecond: 0,
          microsecond: 0,
        );
      }
      return decision;
    }

    state = state.map(update).toList();
    return true;
  }

  Future<bool> updateDecisionCompletionMessage(
    int decisionId,
    String message,
  ) async {
    final response = await _http.patch(
      _http.getUri('decisions/$decisionId/completion-message'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({'message': message}),
    );
    if (response.statusCode != 204) return false;

    for (final decision in state) {
      if (decision.id == decisionId) {
        decision.completedMessage = message;
      }
    }
    state = [...state];
    return true;
  }

  Future<bool> addComment(int decisionId, String commentContent) async {
    final response = await _http.post(
      _http.getUri('decisions/$decisionId/comment'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({'commentContent': commentContent}),
    );
    return response.statusCode == 201;
  }

  Future<bool> deleteDecision(int decisionId) async {
    final response = await _http.delete(
      _http.getUri('decisions/$decisionId'),
      headers: {'Content-Type': 'application/json'},
    );

    if (response.statusCode == 204) {
      state = state.where((decision) => decision.id != decisionId).toList();
      return true;
    }
    return false;
  }

  void meetingRemoved(int meetingId) {
    state = state.where((decision) => decision.meetingId != meetingId).toList();
  }
}
