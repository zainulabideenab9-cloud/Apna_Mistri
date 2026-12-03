import 'dart:async';

import 'package:apna_mistri/core/network/api_client.dart';
import 'package:apna_mistri/core/network/tcp_client.dart';
import 'package:apna_mistri/core/session/session_store.dart';
import 'package:apna_mistri/features/auth/auth_controller.dart';
import 'package:flutter_test/flutter_test.dart';

class FakeTransport implements RequestTransport {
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

class FakeSessionStore implements SessionStore {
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

Map<String, Object?> success(String id, Map<String, Object?> data) => {
      'request_id': id,
      'success': true,
      'data': data,
      'error': null,
    };

void main() {
  late FakeTransport transport;
  late FakeSessionStore store;
  late ApiClient api;
  late AuthController controller;

  setUp(() {
    transport = FakeTransport();
    store = FakeSessionStore();
    api = ApiClient(transport);
    controller = AuthController(apiClient: api, sessionStore: store);
  });

  tearDown(() async {
    controller.dispose();
    await transport.close();
  });

  test('sign-in success stores token and customer identity', () async {
    await controller.initialized;
    transport.responses['auth.login'] = success('flutter-1', {
      'user_id': 21,
      'role': 'customer',
      'name': 'Ayesha Khan',
      'token': 'customer-session-token',
    });

    final signedIn = await controller.signIn('0300 1234567', 'password123');

    expect(signedIn, isTrue);
    expect(controller.status, AuthStatus.signedIn);
    expect(controller.customerName, 'Ayesha Khan');
    expect(store.token, 'customer-session-token');
    expect(api.sessionToken, 'customer-session-token');
    expect(transport.requests.single['payload'], {
      'phone': '03001234567',
      'password': 'password123',
    });
  });

  test('wrong account role is rejected and token is not retained', () async {
    await controller.initialized;
    transport.responses['auth.login'] = success('flutter-1', {
      'user_id': 22,
      'role': 'worker',
      'name': 'Worker Account',
      'token': 'worker-token',
    });

    final signedIn = await controller.signIn('03001234567', 'password123');

    expect(signedIn, isFalse);
    expect(controller.status, AuthStatus.error);
    expect(
      controller.errorMessage,
      'This account is not a customer account.',
    );
    expect(store.token, isNull);
    expect(api.sessionToken, isNull);
  });

  test('sign-out clears the stored and in-memory token', () async {
    await controller.initialized;
    transport.responses['auth.login'] = success('flutter-1', {
      'user_id': 23,
      'role': 'customer',
      'name': 'Sara',
      'token': 'token-to-clear',
    });
    expect(await controller.signIn('03001234567', 'password123'), isTrue);

    transport.responses['auth.logout'] = success('flutter-2', {
      'logged_out': true,
    });
    await controller.signOut();

    expect(controller.status, AuthStatus.signedOut);
    expect(store.token, isNull);
    expect(api.sessionToken, isNull);
  });

  test('restores a previously stored token during initialization', () async {
    store.token = 'restored-token';
    final restored = AuthController(apiClient: api, sessionStore: store);
    await restored.initialized;

    expect(restored.status, AuthStatus.signedIn);
    expect(api.sessionToken, 'restored-token');
    restored.dispose();
  });
}
