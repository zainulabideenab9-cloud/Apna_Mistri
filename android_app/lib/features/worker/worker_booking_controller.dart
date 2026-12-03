import 'dart:async';

import 'package:flutter/foundation.dart';

import '../../core/network/api_client.dart';

enum WorkerBookingState { idle, loading, ready, error }

/// Loads assigned worker bookings and performs the lifecycle transitions.
class WorkerBookingController extends ChangeNotifier {
  WorkerBookingController({required ApiClient apiClient})
      : _apiClient = apiClient;

  final ApiClient _apiClient;
  WorkerBookingState _state = WorkerBookingState.idle;
  List<Map<String, Object?>> _bookings = [];
  String? _errorMessage;

  WorkerBookingState get state => _state;
  List<Map<String, Object?>> get bookings =>
      List.unmodifiable(_bookings);
  String? get errorMessage => _errorMessage;

  List<Map<String, Object?>> get pendingBookings =>
      _byStatus('Pending');
  List<Map<String, Object?>> get acceptedBookings =>
      _byStatus('Accepted');
  List<Map<String, Object?>> get inProgressBookings =>
      _byStatus('InProgress');
  List<Map<String, Object?>> get historyBookings => _bookings
      .where((booking) =>
          const {'Completed', 'Declined', 'Cancelled'}
              .contains(booking['status']))
      .toList(growable: false);

  Future<void> load() async {
    _state = WorkerBookingState.loading;
    _errorMessage = null;
    notifyListeners();
    try {
      final response = await _apiClient.listWorkerBookings();
      final raw = response is Map ? response['bookings'] : response;
      if (raw is! List) {
        throw const FormatException('Invalid worker bookings response.');
      }
      _bookings = raw.whereType<Map>().map(_asMap).toList();
      _bookings.sort((a, b) => _dateValue(b['created_at'])
          .compareTo(_dateValue(a['created_at'])));
      _state = WorkerBookingState.ready;
      notifyListeners();
    } on ApiException catch (error) {
      _setError(error.message);
    } catch (_) {
      _setError('Bookings load nahi ho sakin. Dobara koshish karein.');
    }
  }

  Future<bool> accept(int bookingId) =>
      _perform(bookingId, _apiClient.acceptBooking);

  Future<bool> decline(int bookingId) =>
      _perform(bookingId, _apiClient.declineBooking);

  Future<bool> start(int bookingId) =>
      _perform(bookingId, _apiClient.startBooking);

  Future<bool> complete(int bookingId) =>
      _perform(bookingId, _apiClient.completeBooking);

  Future<bool> _perform(
    int bookingId,
    Future<Object?> Function(int) action,
  ) async {
    try {
      await action(bookingId);
      await load();
      return true;
    } on ApiException catch (error) {
      _errorMessage = error.message;
      notifyListeners();
      return false;
    } catch (_) {
      _errorMessage = 'Action mukammal nahi ho saka.';
      notifyListeners();
      return false;
    }
  }

  List<Map<String, Object?>> _byStatus(String status) => _bookings
      .where((booking) => booking['status'] == status)
      .toList(growable: false);

  void _setError(String message) {
    _state = WorkerBookingState.error;
    _errorMessage = message;
    notifyListeners();
  }

  static Map<String, Object?> _asMap(Map item) => item.map<String, Object?>(
        (key, value) => MapEntry(key.toString(), value),
      );

  static DateTime _dateValue(Object? value) =>
      DateTime.tryParse(value?.toString() ?? '') ?? DateTime(1970);
}
