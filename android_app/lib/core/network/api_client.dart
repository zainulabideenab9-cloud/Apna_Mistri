import 'tcp_client.dart';

/// Safe representation of a backend protocol error.
class ApiException implements Exception {
  const ApiException(this.message, {this.code, this.status});

  final String message;
  final String? code;
  final int? status;

  @override
  String toString() => 'ApiException(${code ?? 'UNKNOWN'}): $message';
}

/// Typed facade over the backend's documented action names and wire contract.
class ApiClient {
  ApiClient(this._transport, {this.sessionToken});

  final RequestTransport _transport;
  String? sessionToken;
  int _requestSequence = 0;

  Stream<Map<String, Object?>> get events => _transport.events;

  Future<Object?> _request(
    String action, [
    Map<String, Object?> params = const {},
    bool authenticated = false,
  ]) async {
    final payload = <String, Object?>{...params};
    if (authenticated && sessionToken != null) {
      payload['token'] = sessionToken;
    }

    final request = <String, Object?>{
      'request_id': 'flutter-${++_requestSequence}',
      'action': action,
      'payload': payload,
    };

    final response = await _transport.send(request);
    if (response['success'] != true) {
      final error = response['error'];
      final errorMap = error is Map
          ? error.map<String, Object?>(
              (key, value) => MapEntry(key.toString(), value),
            )
          : <String, Object?>{};

      throw ApiException(
        errorMap['message']?.toString() ??
            'The request could not be completed.',
        code: errorMap['code']?.toString(),
        status: errorMap['status'] is int ? errorMap['status'] as int : null,
      );
    }

    return response['data'];
  }

  Future<Object?> ping() => _request('system.ping');

  Future<Object?> register(Map<String, Object?> params) =>
      _request('auth.register', params);

  Future<Object?> login(Map<String, Object?> params) async {
    final result = await _request('auth.login', params);
    if (result is Map && result['token'] is String) {
      sessionToken = result['token'] as String;
    }
    return result;
  }

  Future<Object?> logout() async {
    final result = await _request('auth.logout', const {}, true);
    sessionToken = null;
    return result;
  }

  Future<Object?> listAreas() => _request('areas.list');
  Future<Object?> listCategories() => _request('categories.list');

  Future<Object?> searchWorkers({
    required String categoryId,
    required String areaId,
    int limit = 20,
  }) =>
      _request('customer.workers.search', {
        'category_id': categoryId,
        'area_id': areaId,
        'limit': limit,
      }, true);

  Future<Object?> estimatePrice({
    required String categoryId,
    required String areaId,
  }) =>
      _request('customer.pricing.estimate', {
        'category_id': categoryId,
        'area_id': areaId,
      }, true);

  Future<Object?> createBooking(Map<String, Object?> params) =>
      _request('customer.bookings.create', params, true);

  Future<Object?> listCustomerBookings() =>
      _request('customer.bookings.list', const {}, true);

  Future<Object?> getCustomerBooking(int bookingId) =>
      _request('customer.bookings.get', {'booking_id': bookingId}, true);

  Future<Object?> cancelBooking(int bookingId) =>
      _request('customer.bookings.cancel', {'booking_id': bookingId}, true);

  Future<Object?> createRating(Map<String, Object?> params) =>
      _request('customer.ratings.create', params, true);

  Future<Object?> createComplaint(Map<String, Object?> params) =>
      _request('customer.complaints.create', params, true);

  Future<Object?> listCustomerComplaints() =>
      _request('customer.complaints.list', const {}, true);

  Future<Object?> listWorkerBookings({String? status}) =>
      _request('worker.bookings.list', {
        if (status != null) 'status': status,
      }, true);

  Future<Object?> acceptBooking(int bookingId) =>
      _request('worker.bookings.accept', {'booking_id': bookingId}, true);

  Future<Object?> declineBooking(int bookingId) =>
      _request('worker.bookings.decline', {'booking_id': bookingId}, true);

  Future<Object?> startBooking(int bookingId) =>
      _request('worker.bookings.start', {'booking_id': bookingId}, true);

  Future<Object?> completeBooking(int bookingId) =>
      _request('worker.bookings.complete', {'booking_id': bookingId}, true);

  Future<Object?> setAvailability(String availability) =>
      _request('worker.availability.set', {'availability': availability}, true);

  Future<Object?> getAvailability() =>
      _request('worker.availability.get', const {}, true);

  Future<Object?> listWorkerSubscriptions() =>
      _request('worker.subscriptions.list', const {}, true);

  Future<Object?> getActiveWorkerSubscription() =>
      _request('worker.subscriptions.active', const {}, true);

  Future<void> close() => _transport.close();
}
