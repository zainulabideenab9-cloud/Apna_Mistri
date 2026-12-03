import 'package:flutter/foundation.dart';

import '../../core/network/api_client.dart';
import 'booking_models.dart';

enum BookingLoadState { idle, loading, ready, error }

/// Coordinates customer worker search, price estimates and booking actions.
class BookingController extends ChangeNotifier {
  BookingController({
    required ApiClient apiClient,
    required this.categoryId,
    required this.areaId,
  }) : _apiClient = apiClient;

  final ApiClient _apiClient;
  final String categoryId;
  final String areaId;

  BookingLoadState _state = BookingLoadState.idle;
  List<WorkerResult> _workers = [];
  PriceEstimate? _estimate;
  bool _estimateUnavailable = false;
  String? _errorMessage;
  CustomerBooking? _createdBooking;
  List<CustomerBooking> _bookings = [];

  BookingLoadState get state => _state;
  List<WorkerResult> get workers => List.unmodifiable(_workers);
  PriceEstimate? get estimate => _estimate;
  bool get estimateUnavailable => _estimateUnavailable;
  String? get errorMessage => _errorMessage;
  CustomerBooking? get createdBooking => _createdBooking;
  List<CustomerBooking> get bookings => List.unmodifiable(_bookings);

  Future<void> loadWorkers(String requestedCategoryId) async {
    _state = BookingLoadState.loading;
    _errorMessage = null;
    notifyListeners();
    try {
      final response = await _apiClient.searchWorkers(
        categoryId: requestedCategoryId,
        areaId: areaId,
        limit: 20,
      );
      final data = _asMap(response);
      final list = data['workers'];
      if (list is! List) {
        throw const FormatException('Invalid worker search response.');
      }
      _workers = list
          .whereType<Map>()
          .map((item) => WorkerResult.fromJson(_asMap(item)))
          .toList();
      _state = BookingLoadState.ready;
      notifyListeners();
    } on ApiException catch (error) {
      _setError(error.message);
    } catch (_) {
      _setError('Workers could not be loaded. Please try again.');
    }
  }

  Future<void> loadEstimate(String requestedCategoryId) async {
    _estimateUnavailable = false;
    _estimate = null;
    try {
      final response = await _apiClient.estimatePrice(
        categoryId: requestedCategoryId,
        areaId: areaId,
      );
      _estimate = PriceEstimate.fromJson(_asMap(response));
      notifyListeners();
    } on ApiException catch (error) {
      if (error.code == 'MODEL_NOT_AVAILABLE') {
        _estimateUnavailable = true;
        _errorMessage = null;
        notifyListeners();
      } else {
        _errorMessage = error.message;
        notifyListeners();
      }
    } catch (_) {
      _errorMessage = 'Price estimate load nahi ho saka.';
      notifyListeners();
    }
  }

  Future<CustomerBooking?> createBooking(
    WorkerResult worker,
    String jobDescription,
  ) async {
    final description = jobDescription.trim();
    if (description.length > 1000) {
      _errorMessage = 'Job description 1000 characters se zyada nahi ho sakti.';
      notifyListeners();
      return null;
    }
    try {
      final response = await _apiClient.createBooking({
        'worker_user_id': worker.workerUserId,
        'category_id': categoryId,
        'area_id': areaId,
        'job_description': description,
      });
      final booking = CustomerBooking.fromJson(_asMap(response));
      _createdBooking = booking;
      _errorMessage = null;
      notifyListeners();
      return booking;
    } on ApiException catch (error) {
      _errorMessage = error.message;
      notifyListeners();
      return null;
    } catch (_) {
      _errorMessage = 'Booking create nahi ho saki. Dobara koshish karein.';
      notifyListeners();
      return null;
    }
  }

  Future<void> refreshBookings() async {
    try {
      final response = await _apiClient.listCustomerBookings();
      final raw = response is Map ? response['bookings'] : response;
      if (raw is! List) throw const FormatException('Invalid bookings response.');
      _bookings = raw
          .whereType<Map>()
          .map((item) => CustomerBooking.fromJson(_asMap(item)))
          .toList();
      _errorMessage = null;
      notifyListeners();
    } on ApiException catch (error) {
      _errorMessage = error.message;
      notifyListeners();
    } catch (_) {
      _errorMessage = 'Bookings load nahi ho sakin.';
      notifyListeners();
    }
  }

  Future<CustomerBooking?> findBooking(int bookingId) async {
    try {
      final response = await _apiClient.getCustomerBooking(bookingId);
      return CustomerBooking.fromJson(_asMap(response));
    } on ApiException catch (error) {
      _errorMessage = error.message;
      notifyListeners();
      return _bookings.where((booking) => booking.bookingId == bookingId)
          .firstOrNull;
    } catch (_) {
      return _bookings.where((booking) => booking.bookingId == bookingId)
          .firstOrNull;
    }
  }

  Future<bool> cancelBooking(int bookingId) async {
    try {
      await _apiClient.cancelBooking(bookingId);
      await refreshBookings();
      return true;
    } on ApiException catch (error) {
      _errorMessage = error.message;
      notifyListeners();
      return false;
    } catch (_) {
      _errorMessage = 'Booking cancel nahi ho saki.';
      notifyListeners();
      return false;
    }
  }

  void clearError() {
    _errorMessage = null;
    notifyListeners();
  }

  void _setError(String message) {
    _state = BookingLoadState.error;
    _errorMessage = message;
    notifyListeners();
  }

  static Map<String, Object?> _asMap(Object? value) {
    if (value is! Map) return <String, Object?>{};
    return value.map<String, Object?>(
      (key, item) => MapEntry(key.toString(), item),
    );
  }
}

extension<T> on Iterable<T> {
  T? get firstOrNull {
    final iterator = this.iterator;
    return iterator.moveNext() ? iterator.current : null;
  }
}
