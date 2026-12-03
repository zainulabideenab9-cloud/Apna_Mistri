import 'dart:async';

import 'package:apna_mistri/core/network/api_client.dart';
import 'package:apna_mistri/core/network/tcp_client.dart';
import 'package:apna_mistri/core/session/session_store.dart';
import 'package:apna_mistri/features/worker/pending_verification_screen.dart';
import 'package:apna_mistri/features/worker/worker_auth_controller.dart';
import 'package:apna_mistri/features/worker/worker_home_screen.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

class FakeWorkerTransport implements RequestTransport {
  final Map<String, Map<String, Object?>> responses = {};
  final List<Map<String, Object?>> requests = [];
  final StreamController<Map<String, Object?>> eventController =
      StreamController<Map<String, Object?>>.broadcast();

  @override
  Stream<Map<String, Object?>> get events => eventController.stream;

  @override
  Future<Map<String, Object?>> send(
    Map<String, Object?> request, {
    Duration? timeout,
  }) async {
    requests.add(Map<String, Object?>.from(request));
    return responses[request['action']] ??
        {
          'request_id': request['request_id'],
          'success': true,
          'data': <String, Object?>{},
          'error': null,
        };
  }

  @override
  Future<void> close() async => eventController.close();
}

class FakeWorkerSessionStore implements SessionStore {
  String? token;

  @override
  Future<String?> readToken() async => token;

  @override
  Future<void> writeToken(String value) async {
    token = value;
  }

  @override
  Future<void> clear() async {
    token = null;
  }
}

Map<String, Object?> response(
  String requestId,
  Map<String, Object?> data,
) =>
    {
      'request_id': requestId,
      'success': true,
      'data': data,
      'error': null,
    };

void main() {
  testWidgets('approved worker home shows trust score and availability toggle',
      (tester) async {
    final transport = FakeWorkerTransport();
    final api = ApiClient(transport);
    final store = FakeWorkerSessionStore();
    final controller = WorkerAuthController(
      apiClient: api,
      sessionStore: store,
    );
    await controller.initialized;

    transport.responses['auth.login'] = response('flutter-1', {
      'user_id': 51,
      'name': 'Ahmed',
      'role': 'worker',
      'token': 'approved-token',
      'verification_status': 'Approved',
      'trust_score': 92,
      'availability': 'Available',
    });
    transport.responses['worker.availability.get'] = response('flutter-2', {
      'worker_user_id': 51,
      'availability': 'Available',
    });

    expect(await controller.signIn('03001234567', 'password123'), isTrue);
    await tester.pumpWidget(
      MaterialApp(home: WorkerHomeScreen(controller: controller)),
    );
    await tester.pumpAndSettle();

    expect(find.text('Assalam-o-Alaikum, Ahmed'), findsOneWidget);
    expect(find.text('92'), findsOneWidget);
    expect(find.text('/ 100'), findsOneWidget);
    expect(find.byKey(const Key('worker_availability_switch')), findsOneWidget);
    expect(find.text('Online Hain'), findsOneWidget);

    controller.dispose();
    await transport.close();
  });

  testWidgets('pending verification screen shows pending message',
      (tester) async {
    final transport = FakeWorkerTransport();
    final api = ApiClient(transport);
    final store = FakeWorkerSessionStore();
    final controller = WorkerAuthController(
      apiClient: api,
      sessionStore: store,
    );
    await controller.initialized;

    transport.responses['auth.login'] = response('flutter-1', {
      'user_id': 52,
      'name': 'Pending Worker',
      'role': 'worker',
      'token': 'pending-token',
      'verification_status': 'Pending',
      'trust_score': 50,
      'availability': 'Available',
    });
    expect(await controller.signIn('03001234567', 'password123'), isTrue);

    await tester.pumpWidget(
      MaterialApp(home: PendingVerificationScreen(controller: controller)),
    );
    await tester.pumpAndSettle();

    expect(find.text('Tasdeeq Jaari Hai'), findsOneWidget);
    expect(find.textContaining('Admin team'), findsOneWidget);

    controller.dispose();
    await transport.close();
  });
}
