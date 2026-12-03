import 'dart:async';

import 'package:apna_mistri/core/network/api_client.dart';
import 'package:apna_mistri/core/network/tcp_client.dart';
import 'package:apna_mistri/features/customer/booking_history_screen.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

class FakeHistoryTransport implements RequestTransport {
  FakeHistoryTransport(this.rows);

  final List<Object?> rows;
  final StreamController<Map<String, Object?>> eventController =
      StreamController<Map<String, Object?>>.broadcast();

  @override
  Stream<Map<String, Object?>> get events => eventController.stream;

  @override
  Future<Map<String, Object?>> send(
    Map<String, Object?> request, {
    Duration? timeout,
  }) async {
    return {
      'request_id': request['request_id'],
      'success': true,
      'data': rows,
      'error': null,
    };
  }

  @override
  Future<void> close() async => eventController.close();
}

Map<String, Object?> booking(
  int id,
  String status,
  String createdAt,
) =>
    {
      'booking_id': id,
      'worker_user_id': id + 100,
      'worker_name': 'Worker $id',
      'category_id': 'electrician',
      'category_name': 'Electrician',
      'area_id': 'gulberg',
      'area_name': 'Gulberg',
      'status': status,
      'created_at': createdAt,
    };

void main() {
  testWidgets('renders booking statuses newest first', (tester) async {
    final transport = FakeHistoryTransport([
      booking(1, 'Pending', '2026-12-01T10:00:00'),
      booking(2, 'Completed', '2026-12-03T10:00:00'),
      booking(3, 'Cancelled', '2026-12-02T10:00:00'),
    ]);
    final api = ApiClient(transport, sessionToken: 'customer-token');

    await tester.pumpWidget(
      MaterialApp(home: BookingHistoryScreen(apiClient: api)),
    );
    await tester.pumpAndSettle();

    expect(find.text('Completed'), findsOneWidget);
    expect(find.text('Cancelled'), findsOneWidget);
    expect(find.text('Pending'), findsOneWidget);
    expect(find.text('Worker 2'), findsOneWidget);

    final worker2Y = tester.getTopLeft(find.text('Worker 2')).dy;
    final worker3Y = tester.getTopLeft(find.text('Worker 3')).dy;
    final worker1Y = tester.getTopLeft(find.text('Worker 1')).dy;
    expect(worker2Y, lessThan(worker3Y));
    expect(worker3Y, lessThan(worker1Y));

    await transport.close();
  });
}
