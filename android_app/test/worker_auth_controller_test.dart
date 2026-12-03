import 'dart:async';

import 'package:apna_mistri/core/network/api_client.dart';
import 'package:apna_mistri/core/network/tcp_client.dart';
import 'package:apna_mistri/core/session/session_store.dart';
import 'package:apna_mistri/features/worker/worker_auth_controller.dart';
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
  late FakeWorkerTransport transport;
  late FakeWorkerSessionStore store;
  late ApiClient api;
  late WorkerAuthController controller;

  setUp(() {
    transport = FakeWorkerTransport();
    store = FakeWorkerSessionStore();
    api = ApiClient(transport);
    controller = WorkerAuthController(
      apiClient: api,
      sessionStore: store,
    );
  });

  tearDown(() async {
    controller.dispose();
    await transport.close();
  });

  test('registration sends worker payload and enters pending state', () async {
    await controller.initialized;
    transport.responses['auth.register'] = response('flutter-1', {
      'user_id': 41,
      'name': 'Ali Raza',
      'verification_status': 'Pending',
    });

    final registered = await controller.register(
      name: 'Ali Raza',
      phone: '0300 1234567',
      password: 'password123',
      cnic: '3520212345671',
      serviceCategoryId: 'electrician',
      areaId: 'gulberg',
      experience: 4,
    );

    expect(registered, isTrue);
    expect(controller.status, WorkerAuthStatus.pending);
    expect(controller.name, 'Ali Raza');
    expect(store.token, isNull);

    final request = transport.requests.single;
    expect(request['action'], 'auth.register');
    expect(request['payload'], {
      'name': 'Ali Raza',
      'phone': '03001234567',
      'password': 'password123',
      'role': 'worker',
      'cnic': '3520212345671',
      'service_category_id': 'electrician',
      'area_id': 'gulberg',
      'experience': '4 years',
    });
  });

  test('approved worker login enters approved state and stores token', () async {
    await controller.initialized;
    transport.responses['auth.login'] = response('flutter-1', {
      'user_id': 42,
      'name': 'Hassan',
      'phone': '03001234567',
      'role': 'worker',
      'token': 'worker-token',
      'verification_status': 'Approved',
      'trust_score': 87,
      'availability': 'Busy',
    });

    final signedIn = await controller.signIn('03001234567', 'password123');

    expect(signedIn, isTrue);
    expect(controller.status, WorkerAuthStatus.approved);
    expect(controller.name, 'Hassan');
    expect(controller.trustScore, 87);
    expect(controller.availability, 'Busy');
    expect(store.token, 'worker-token');
    expect(api.sessionToken, 'worker-token');
  });

  test('pending worker login stays on pending state', () async {
    await controller.initialized;
    transport.responses['auth.login'] = response('flutter-1', {
      'user_id': 43,
      'name': 'Bilal',
      'role': 'worker',
      'token': 'pending-token',
      'verification_status': 'Pending',
      'trust_score': 50,
      'availability': 'Available',
    });

    expect(await controller.signIn('03001234567', 'password123'), isTrue);
    expect(controller.status, WorkerAuthStatus.pending);
  });

  test('wrong role is rejected with Roman Urdu message', () async {
    await controller.initialized;
    transport.responses['auth.login'] = response('flutter-1', {
      'user_id': 44,
      'name': 'Customer',
      'role': 'customer',
      'token': 'customer-token',
      'verification_status': 'Approved',
    });

    expect(await controller.signIn('03001234567', 'password123'), isFalse);
    expect(controller.status, WorkerAuthStatus.error);
    expect(controller.errorMessage, 'Yeh account worker ka nahi hai.');
    expect(store.token, isNull);
    expect(api.sessionToken, isNull);
  });

  test('setAvailability sends Available and Busy values', () async {
    await controller.initialized;
    transport.responses['auth.login'] = response('flutter-1', {
      'user_id': 45,
      'name': 'Usman',
      'role': 'worker',
      'token': 'available-token',
      'verification_status': 'Approved',
      'trust_score': 70,
      'availability': 'Available',
    });
    expect(await controller.signIn('03001234567', 'password123'), isTrue);

    expect(await controller.setAvailability(false), isTrue);
    expect(await controller.setAvailability(true), isTrue);

    final availabilityRequests = transport.requests
        .where((item) => item['action'] == 'worker.availability.set')
        .toList();
    expect(availabilityRequests, hasLength(2));
    expect(availabilityRequests[0]['payload'], {
      'availability': 'Busy',
      'token': 'available-token',
    });
    expect(availabilityRequests[1]['payload'], {
      'availability': 'Available',
      'token': 'available-token',
    });
  });
}
