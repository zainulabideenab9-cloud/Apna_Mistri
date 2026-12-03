import 'dart:async';

import 'package:apna_mistri/core/network/api_client.dart';
import 'package:apna_mistri/core/network/tcp_client.dart';
import 'package:apna_mistri/features/worker/worker_booking_controller.dart';
import 'package:flutter_test/flutter_test.dart';

class FakeWorkerTransport implements RequestTransport {
  final List<Map<String, Object?>> requests = [];
  final StreamController<Map<String, Object?>> eventController =
      StreamController<Map<String, Object?>>.broadcast();
  List<Object?> bookingRows = [
    {'booking_id': 1, 'status': 'Pending', 'created_at': '2026-12-03T10:00:00'},
    {'booking_id': 2, 'status': 'Accepted', 'created_at': '2026-12-03T09:00:00'},
    {'booking_id': 3, 'status': 'InProgress', 'created_at': '2026-12-03T08:00:00'},
    {'booking_id': 4, 'status': 'Completed', 'created_at': '2026-12-02T10:00:00'},
    {'booking_id': 5, 'status': 'Declined', 'created_at': '2026-12-01T10:00:00'},
    {'booking_id': 6, 'status': 'Cancelled', 'created_at': '2026-11-30T10:00:00'},
  ];

  @override
  Stream<Map<String, Object?>> get events => eventController.stream;

  @override
  Future<Map<String, Object?>> send(
    Map<String, Object?> request, {
    Duration? timeout,
  }) async {
    requests.add(Map<String, Object?>.from(request));
    final action = request['action'];
    Object? data;
    if (action == 'worker.bookings.list') {
      data = bookingRows;
    } else {
      data = {'ok': true};
    }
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

void main() {
  late FakeWorkerTransport transport;
  late ApiClient api;
  late WorkerBookingController controller;

  setUp(() {
    transport = FakeWorkerTransport();
    api = ApiClient(transport, sessionToken: 'worker-token');
    controller = WorkerBookingController(apiClient: api);
  });

  tearDown(() async {
    controller.dispose();
    await transport.close();
  });

  test('load groups Pending, active work and history statuses', () async {
    await controller.load();

    expect(controller.pendingBookings.map((e) => e['booking_id']), [1]);
    expect(controller.acceptedBookings.map((e) => e['booking_id']), [2]);
    expect(controller.inProgressBookings.map((e) => e['booking_id']), [3]);
    expect(
      controller.historyBookings.map((e) => e['status']).toSet(),
      {'Completed', 'Declined', 'Cancelled'},
    );
  });

  test('accept sends booking_id payload', () async {
    await controller.accept(21);
    expect(transport.requests.first['action'], 'worker.bookings.accept');
    expect(transport.requests.first['payload'], {
      'booking_id': 21,
      'token': 'worker-token',
    });
  });

  test('decline sends booking_id payload', () async {
    await controller.decline(22);
    expect(transport.requests.first['action'], 'worker.bookings.decline');
    expect(transport.requests.first['payload'], {
      'booking_id': 22,
      'token': 'worker-token',
    });
  });

  test('start sends booking_id payload', () async {
    await controller.start(23);
    expect(transport.requests.first['action'], 'worker.bookings.start');
    expect(transport.requests.first['payload'], {
      'booking_id': 23,
      'token': 'worker-token',
    });
  });

  test('complete sends booking_id payload', () async {
    await controller.complete(24);
    expect(transport.requests.first['action'], 'worker.bookings.complete');
    expect(transport.requests.first['payload'], {
      'booking_id': 24,
      'token': 'worker-token',
    });
  });
}
