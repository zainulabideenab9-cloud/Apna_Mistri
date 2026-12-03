import 'dart:async';

import 'package:apna_mistri/core/network/api_client.dart';
import 'package:apna_mistri/core/network/tcp_client.dart';
import 'package:apna_mistri/features/customer/booking_controller.dart';
import 'package:apna_mistri/features/customer/worker_results_screen.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

class FakeResultsTransport implements RequestTransport {
  FakeResultsTransport(this.workers);

  final List<Object?> workers;
  bool empty = false;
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
    Object? data;
    if (action == 'customer.workers.search') {
      data = {'workers': empty ? <Object?>[] : workers};
    } else if (action == 'customer.pricing.estimate') {
      data = {
        'category_id': 'electrician',
        'category_name': 'Electrician',
        'area_id': 'gulberg',
        'area_name': 'Gulberg',
        'estimated_min_pkr': 1200,
        'estimated_max_pkr': 1800,
        'currency': 'PKR',
        'is_estimate': true,
      };
    } else {
      data = <String, Object?>{};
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

Map<String, Object?> worker() => {
      'worker_user_id': 9,
      'name': 'Usman Mistri',
      'category_id': 'electrician',
      'category_name': 'Electrician',
      'area_id': 'gulberg',
      'area_name': 'Gulberg',
      'distance_km': 1.26,
      'match_tier': 0,
      'trust_score': 91,
      'availability': 'Available',
      'average_rating': 4.8,
      'completed_jobs': 34,
    };

void main() {
  testWidgets('renders worker card fields and PKR estimate', (tester) async {
    final transport = FakeResultsTransport([worker()]);
    final api = ApiClient(transport, sessionToken: 'token');
    final controller = BookingController(
      apiClient: api,
      categoryId: 'electrician',
      areaId: 'gulberg',
    );

    await tester.pumpWidget(
      MaterialApp(
        home: WorkerResultsScreen(
          controller: controller,
          categoryId: 'electrician',
          categoryName: 'Electrician',
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('Usman Mistri'), findsOneWidget);
    expect(find.text('Gulberg'), findsOneWidget);
    expect(find.text('1.3 km'), findsOneWidget);
    expect(find.text('91/100 trust'), findsOneWidget);
    expect(find.text('★ 4.8 / 5'), findsOneWidget);
    expect(find.text('34 jobs'), findsOneWidget);
    expect(find.text('PKR 1,200 - 1,800'), findsOneWidget);

    controller.dispose();
    await transport.close();
  });

  testWidgets('shows empty state when no workers are returned',
      (tester) async {
    final transport = FakeResultsTransport([]);
    transport.empty = true;
    final api = ApiClient(transport, sessionToken: 'token');
    final controller = BookingController(
      apiClient: api,
      categoryId: 'electrician',
      areaId: 'gulberg',
    );

    await tester.pumpWidget(
      MaterialApp(
        home: WorkerResultsScreen(
          controller: controller,
          categoryId: 'electrician',
          categoryName: 'Electrician',
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(
      find.text('Is area mein abhi koi verified worker available nahi'),
      findsOneWidget,
    );

    controller.dispose();
    await transport.close();
  });
}
