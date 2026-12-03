import 'dart:async';

import 'package:apna_mistri/core/network/api_client.dart';
import 'package:apna_mistri/core/network/tcp_client.dart';
import 'package:apna_mistri/features/customer/booking_controller.dart';
import 'package:apna_mistri/features/customer/booking_models.dart';
import 'package:flutter_test/flutter_test.dart';

class FakeBookingTransport implements RequestTransport {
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

Map<String, Object?> ok(String id, Object? data) => {
      'request_id': id,
      'success': true,
      'data': data,
      'error': null,
    };

Map<String, Object?> fail(
  String id,
  String code,
  String message, [
  int status = 503,
]) =>
    {
      'request_id': id,
      'success': false,
      'data': null,
      'error': {
        'code': code,
        'message': message,
        'status': status,
      },
    };

Map<String, Object?> workerJson() => {
      'worker_user_id': 7,
      'name': 'Ali Electrician',
      'category_id': 'electrician',
      'category_name': 'Electrician',
      'area_id': 'gulberg',
      'area_name': 'Gulberg',
      'distance_km': 1.26,
      'match_tier': 0,
      'trust_score': 88.5,
      'availability': 'Available',
      'average_rating': 4.7,
      'completed_jobs': 23,
    };

void main() {
  late FakeBookingTransport transport;
  late ApiClient api;
  late BookingController controller;

  setUp(() {
    transport = FakeBookingTransport();
    api = ApiClient(transport, sessionToken: 'customer-token');
    controller = BookingController(
      apiClient: api,
      categoryId: 'electrician',
      areaId: 'gulberg',
    );
  });

  tearDown(() async {
    controller.dispose();
    await transport.close();
  });

  test('search parses worker results from workers envelope', () async {
    transport.responses['customer.workers.search'] =
        ok('flutter-1', {'workers': [workerJson()]});

    await controller.loadWorkers('electrician');

    expect(controller.state, BookingLoadState.ready);
    expect(controller.workers, hasLength(1));
    expect(controller.workers.single.workerUserId, 7);
    expect(controller.workers.single.name, 'Ali Electrician');
    expect(controller.workers.single.distanceKm, 1.26);
    expect(controller.workers.single.averageRating, 4.7);

    final request = transport.requests.single;
    expect(request['action'], 'customer.workers.search');
    expect(request['payload'], {
      'category_id': 'electrician',
      'area_id': 'gulberg',
      'limit': 20,
      'token': 'customer-token',
    });
  });

  test('estimate parses PKR range', () async {
    transport.responses['customer.pricing.estimate'] = ok('flutter-1', {
      'category_id': 'electrician',
      'category_name': 'Electrician',
      'area_id': 'gulberg',
      'area_name': 'Gulberg',
      'estimated_min_pkr': 1200,
      'estimated_max_pkr': 1800,
      'currency': 'PKR',
      'is_estimate': true,
    });

    await controller.loadEstimate('electrician');

    expect(controller.estimate?.minimumPkr, 1200);
    expect(controller.estimate?.maximumPkr, 1800);
    expect(controller.estimate?.displayRange, 'PKR 1,200 - 1,800');
  });

  test('MODEL_NOT_AVAILABLE is a soft estimate failure', () async {
    transport.responses['customer.pricing.estimate'] = fail(
      'flutter-1',
      'MODEL_NOT_AVAILABLE',
      'Price model is not ready.',
    );

    await controller.loadEstimate('electrician');

    expect(controller.estimate, isNull);
    expect(controller.estimateUnavailable, isTrue);
    expect(controller.errorMessage, isNull);
  });

  test('create booking sends exact payload and parses booking', () async {
    transport.responses['customer.bookings.create'] = ok('flutter-1', {
      'booking_id': 501,
      'worker_user_id': 7,
      'category_id': 'electrician',
      'area_id': 'gulberg',
      'job_description': 'Ceiling fan repair',
      'estimated_min_pkr': 1200,
      'estimated_max_pkr': 1800,
      'status': 'Pending',
    });
    const worker = WorkerResult(
      workerUserId: 7,
      name: 'Ali Electrician',
      categoryId: 'electrician',
      categoryName: 'Electrician',
      areaId: 'gulberg',
      areaName: 'Gulberg',
      distanceKm: 1.2,
      matchTier: 0,
      trustScore: 88,
      availability: 'Available',
      averageRating: 4.7,
      completedJobs: 23,
    );

    final booking = await controller.createBooking(worker, 'Ceiling fan repair');

    expect(booking?.bookingId, 501);
    expect(booking?.status, 'Pending');
    expect(transport.requests.single['action'], 'customer.bookings.create');
    expect(transport.requests.single['payload'], {
      'worker_user_id': 7,
      'category_id': 'electrician',
      'area_id': 'gulberg',
      'job_description': 'Ceiling fan repair',
      'token': 'customer-token',
    });
  });

  test('cancel sends booking_id and authenticated token', () async {
    transport.responses['customer.bookings.cancel'] =
        ok('flutter-1', {'cancelled': true});
    transport.responses['customer.bookings.list'] =
        ok('flutter-2', {'bookings': []});

    expect(await controller.cancelBooking(501), isTrue);
    expect(transport.requests.first['action'], 'customer.bookings.cancel');
    expect(transport.requests.first['payload'], {
      'booking_id': 501,
      'token': 'customer-token',
    });
  });
}
