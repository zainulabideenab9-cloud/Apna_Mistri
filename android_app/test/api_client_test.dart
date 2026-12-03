import 'dart:async';

import 'package:apna_mistri/core/network/api_client.dart';
import 'package:apna_mistri/core/network/tcp_client.dart';
import 'package:flutter_test/flutter_test.dart';

class FakeTransport implements RequestTransport {
  final List<Map<String, Object?>> requests = [];
  Map<String, Object?> nextResponse = {
    'request_id': 'flutter-1',
    'success': true,
    'data': {'status': 'ok'},
    'error': null,
  };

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
    return nextResponse;
  }

  @override
  Future<void> close() async {
    await eventController.close();
  }
}

void main() {
  late FakeTransport transport;
  late ApiClient api;

  setUp(() {
    transport = FakeTransport();
    api = ApiClient(transport, sessionToken: 'session-abc');
  });

  tearDown(() async {
    await transport.close();
  });

  test('sends request_id/action/payload with token inside payload', () async {
    await api.searchWorkers(
      categoryId: 'electrician',
      areaId: 'gulberg',
      limit: 10,
    );

    expect(transport.requests, hasLength(1));
    final request = transport.requests.single;
    expect(request.keys.toSet(), {'request_id', 'action', 'payload'});
    expect(request['request_id'], isA<String>());
    expect(request['action'], 'customer.workers.search');
    expect(request['payload'], {
      'category_id': 'electrician',
      'area_id': 'gulberg',
      'limit': 10,
      'token': 'session-abc',
    });
  });

  test('does not inject a token for unauthenticated actions', () async {
    await api.ping();
    expect(transport.requests.single['action'], 'system.ping');
    expect(transport.requests.single['payload'], isEmpty);
  });

  test('maps backend error response to ApiException', () async {
    transport.nextResponse = {
      'request_id': 'flutter-1',
      'success': false,
      'data': null,
      'error': {
        'code': 'INVALID_AREA',
        'message': 'Area is invalid.',
        'status': 404,
      },
    };

    await expectLater(
      api.listAreas(),
      throwsA(
        isA<ApiException>()
            .having((error) => error.code, 'code', 'INVALID_AREA')
            .having((error) => error.message, 'message', 'Area is invalid.')
            .having((error) => error.status, 'status', 404),
      ),
    );
  });

  test('login stores token from success data and logout clears it', () async {
    transport.nextResponse = {
      'request_id': 'flutter-1',
      'success': true,
      'data': {
        'token': 'new-token',
        'user_id': 7,
        'role': 'customer',
        'name': 'Test Customer',
      },
      'error': null,
    };
    await api.login({'phone': '03000000000', 'password': 'secret'});
    expect(api.sessionToken, 'new-token');
    expect(transport.requests.last['payload'], {
      'phone': '03000000000',
      'password': 'secret',
    });

    transport.nextResponse = {
      'request_id': 'flutter-2',
      'success': true,
      'data': {'logged_out': true},
      'error': null,
    };
    await api.logout();
    expect(api.sessionToken, isNull);
    expect(transport.requests.last['payload'], {'token': 'new-token'});
  });
}
