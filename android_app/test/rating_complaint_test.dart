import 'dart:async';

import 'package:apna_mistri/core/network/api_client.dart';
import 'package:apna_mistri/core/network/tcp_client.dart';
import 'package:apna_mistri/features/customer/complaint_screen.dart';
import 'package:apna_mistri/features/customer/rating_screen.dart';
import 'package:flutter_test/flutter_test.dart';

class FakeCustomerActionsTransport implements RequestTransport {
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
    Object? data;
    if (request['action'] == 'customer.complaints.list') {
      data = {'complaints': []};
    } else {
      data = {'created': true};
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
  late FakeCustomerActionsTransport transport;
  late ApiClient api;

  setUp(() {
    transport = FakeCustomerActionsTransport();
    api = ApiClient(transport, sessionToken: 'customer-token');
  });

  tearDown(() async {
    await transport.close();
  });

  test('rating 0 is invalid and does not send request', () async {
    final form = RatingFormController(apiClient: api, bookingId: 101);
    form.rating = 0;

    expect(form.isValid, isFalse);
    expect(await form.submit(), isFalse);
    expect(transport.requests, isEmpty);
    expect(form.errorMessage, contains('1 se 5'));
  });

  test('rating 5 sends correct customer rating payload', () async {
    final form = RatingFormController(apiClient: api, bookingId: 102);
    form.rating = 5;
    form.review = 'Great work';

    expect(form.isValid, isTrue);
    expect(await form.submit(), isTrue);
    expect(transport.requests.single['action'], 'customer.ratings.create');
    expect(transport.requests.single['payload'], {
      'booking_id': 102,
      'rating': 5,
      'review': 'Great work',
      'token': 'customer-token',
    });
  });

  test('empty complaint is blocked before API request', () async {
    final form = ComplaintFormController(apiClient: api, bookingId: 103);
    form.description = '   ';

    expect(form.isValid, isFalse);
    expect(await form.submit(), isFalse);
    expect(transport.requests, isEmpty);
    expect(form.errorMessage, contains('zaroori'));
  });

  test('non-empty complaint sends booking_id and description', () async {
    final form = ComplaintFormController(apiClient: api, bookingId: 104);
    form.description = 'Worker did not complete the agreed repair.';

    expect(await form.submit(), isTrue);
    expect(transport.requests.single['action'], 'customer.complaints.create');
    expect(transport.requests.single['payload'], {
      'booking_id': 104,
      'description': 'Worker did not complete the agreed repair.',
      'token': 'customer-token',
    });
  });
}
