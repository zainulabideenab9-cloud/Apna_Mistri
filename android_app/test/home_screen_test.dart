import 'dart:async';

import 'package:apna_mistri/core/network/api_client.dart';
import 'package:apna_mistri/core/network/tcp_client.dart';
import 'package:apna_mistri/core/session/session_store.dart';
import 'package:apna_mistri/features/auth/auth_controller.dart';
import 'package:apna_mistri/features/customer/home_screen.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

class FakeTransport implements RequestTransport {
  final StreamController<Map<String, Object?>> eventController =
      StreamController<Map<String, Object?>>.broadcast();

  @override
  Stream<Map<String, Object?>> get events => eventController.stream;

  @override
  Future<Map<String, Object?>> send(
    Map<String, Object?> request, {
    Duration? timeout,
  }) async {
    final action = request['action'];
    final data = action == 'categories.list'
        ? [
            {
              'category_id': 'electrician',
              'category_name': 'Electrician Service',
              'is_active': 1,
            },
            {
              'category_id': 'plumber',
              'category_name': 'Plumbing Service',
              'is_active': 1,
            },
          ]
        : <Object?>[];
    return {
      'request_id': request['request_id'],
      'success': true,
      'data': data,
      'error': null,
    };
  }

  @override
  Future<void> close() async => eventController.close();
}

class TestSessionStore implements SessionStore {
  @override
  Future<String?> readToken() async => null;

  @override
  Future<void> writeToken(String token) async {}

  @override
  Future<void> clear() async {}
}

void main() {
  testWidgets('renders backend category tiles and area selection prompt',
      (tester) async {
    final transport = FakeTransport();
    final api = ApiClient(transport);
    final controller = AuthController(
      apiClient: api,
      sessionStore: TestSessionStore(),
    );
    await controller.initialized;

    await tester.pumpWidget(
      MaterialApp(
        home: HomeScreen(
          controller: controller,
          apiClient: api,
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('Electrician Service'), findsOneWidget);
    expect(find.text('Plumbing Service'), findsOneWidget);
    expect(find.byKey(const Key('area_prompt')), findsOneWidget);
    expect(find.text('Select your area'), findsOneWidget);

    controller.dispose();
    await transport.close();
  });
}
