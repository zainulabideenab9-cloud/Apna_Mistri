import 'package:flutter/foundation.dart';

import '../../core/network/api_client.dart';
import '../../core/session/session_store.dart';

/// Worker authentication and verification states.
enum WorkerAuthStatus {
  signedOut,
  signingIn,
  pending,
  rejected,
  approved,
  error,
}

/// Owns worker login, registration, verification state and availability.
class WorkerAuthController extends ChangeNotifier {
  WorkerAuthController({
    required ApiClient apiClient,
    required SessionStore sessionStore,
  })  : _apiClient = apiClient,
        _sessionStore = sessionStore {
    initialized = refreshStatus();
  }

  final ApiClient _apiClient;
  final SessionStore _sessionStore;

  late final Future<void> initialized;

  WorkerAuthStatus _status = WorkerAuthStatus.signedOut;
  String? _name;
  String? _phone;
  int? _userId;
  String? _verificationStatus;
  String? _errorMessage;
  int _trustScore = 50;
  String _availability = 'Available';

  WorkerAuthStatus get status => _status;
  String? get name => _name;
  String? get phone => _phone;
  int? get userId => _userId;
  String? get verificationStatus => _verificationStatus;
  String? get errorMessage => _errorMessage;
  int get trustScore => _trustScore;
  String get availability => _availability;
  bool get isAvailable => _availability == 'Available';
  ApiClient get apiClient => _apiClient;

  /// Restores a known worker state when the current controller already has
  /// session fields, or clears an unusable token-only session.
  ///
  /// The foundation SessionStore persists only the token. It does not expose
  /// a profile/session-record API, so a cold start cannot safely infer the
  /// worker's verification state from the token alone.
  Future<void> refreshStatus() async {
    final token = await _sessionStore.readToken();
    if (token == null || token.isEmpty) {
      _setStatus(WorkerAuthStatus.signedOut);
      return;
    }
    _apiClient.sessionToken = token;

    final verification = _verificationStatus;
    if (verification == 'Approved') {
      _setStatus(WorkerAuthStatus.approved);
      await _refreshAvailability();
    } else if (verification == 'Pending') {
      _setStatus(WorkerAuthStatus.pending);
    } else if (verification == 'Rejected') {
      _setStatus(WorkerAuthStatus.rejected);
    } else {
      // No worker profile fields are persisted by the foundation store.
      _apiClient.sessionToken = null;
      await _sessionStore.clear();
      _setStatus(WorkerAuthStatus.signedOut);
    }
  }

  Future<bool> signIn(String phone, String password) async {
    final normalizedPhone = _normalizePhone(phone);
    final validationError = _validateCredentials(normalizedPhone, password);
    if (validationError != null) return _fail(validationError);

    _setStatus(WorkerAuthStatus.signingIn);
    try {
      final result = await _apiClient.login({
        'phone': normalizedPhone,
        'password': password,
      });
      final data = _asMap(result);
      if (data['role'] != 'worker') {
        _apiClient.sessionToken = null;
        await _sessionStore.clear();
        return _fail('Yeh account worker ka nahi hai.');
      }

      final token = data['token'];
      if (token is! String || token.isEmpty) {
        _apiClient.sessionToken = null;
        await _sessionStore.clear();
        return _fail('Server se valid session token nahi mila.');
      }

      _userId = _asInt(data['user_id']);
      _name = data['name'] is String ? data['name'] as String : 'Worker';
      _phone = data['phone'] is String ? data['phone'] as String : normalizedPhone;
      _verificationStatus = data['verification_status']?.toString();
      _trustScore = _clampTrustScore(data['trust_score']);
      _availability = data['availability'] == 'Busy' ? 'Busy' : 'Available';
      await _sessionStore.writeToken(token);
      _setStatus(_statusForVerification(_verificationStatus));
      if (_status == WorkerAuthStatus.approved) {
        await _refreshAvailability();
      }
      return true;
    } on ApiException catch (error) {
      return _fail(error.message);
    } catch (_) {
      return _fail('Sign in nahi ho saka. Dobara koshish karein.');
    }
  }

  Future<bool> register({
    required String name,
    required String phone,
    required String password,
    required String cnic,
    required String serviceCategoryId,
    required String areaId,
    required int experience,
  }) async {
    final cleanName = name.trim();
    final normalizedPhone = _normalizePhone(phone);
    final validationError = _validateCredentials(normalizedPhone, password);
    if (cleanName.isEmpty) return _fail('Naam zaroori hai.');
    if (validationError != null) return _fail(validationError);
    if (!RegExp(r'^[0-9]{13}$').hasMatch(cnic)) {
      return _fail('CNIC 13 digits ka hona chahiye.');
    }
    if (serviceCategoryId.trim().isEmpty) {
      return _fail('Apni service category select karein.');
    }
    if (areaId.trim().isEmpty) return _fail('Apna area select karein.');
    if (experience < 0 || experience > 60) {
      return _fail('Experience 0 se 60 saal ke darmiyan hona chahiye.');
    }

    _setStatus(WorkerAuthStatus.signingIn);
    try {
      final result = await _apiClient.register({
        'name': cleanName,
        'phone': normalizedPhone,
        'password': password,
        'role': 'worker',
        'cnic': cnic,
        'service_category_id': serviceCategoryId,
        'area_id': areaId,
        'experience': '$experience years',
      });
      final data = _asMap(result);
      _name = data['name'] is String ? data['name'] as String : cleanName;
      _phone = normalizedPhone;
      _userId = _asInt(data['user_id']);
      _verificationStatus =
          data['verification_status']?.toString() ?? 'Pending';
      _trustScore = _clampTrustScore(data['trust_score']);
      _availability = 'Available';
      // Registration does not imply an authenticated session. Sign in after
      // approval when protected worker actions are required.
      _apiClient.sessionToken = null;
      await _sessionStore.clear();
      _setStatus(_statusForVerification(_verificationStatus));
      return true;
    } on ApiException catch (error) {
      return _fail(error.message);
    } catch (_) {
      return _fail('Registration nahi ho saki. Dobara koshish karein.');
    }
  }

  Future<void> signOut() async {
    try {
      if (_apiClient.sessionToken != null) {
        await _apiClient.logout();
      }
    } catch (_) {
      // Always clear local credentials even if the backend is unreachable.
    } finally {
      _apiClient.sessionToken = null;
      await _sessionStore.clear();
      _name = null;
      _phone = null;
      _userId = null;
      _verificationStatus = null;
      _trustScore = 50;
      _availability = 'Available';
      _errorMessage = null;
      _setStatus(WorkerAuthStatus.signedOut);
    }
  }

  Future<bool> setAvailability(bool available) async {
    if (_status != WorkerAuthStatus.approved) {
      return _fail('Availability sirf approved worker tabdeel kar sakta hai.');
    }
    final value = available ? 'Available' : 'Busy';
    try {
      await _apiClient.setAvailability(value);
      _availability = value;
      _errorMessage = null;
      notifyListeners();
      return true;
    } on ApiException catch (error) {
      return _fail(error.message);
    } catch (_) {
      return _fail('Availability update nahi ho saki.');
    }
  }

  Future<String> getAvailability() async {
    await _refreshAvailability();
    return _availability;
  }

  Future<void> _refreshAvailability() async {
    if (_apiClient.sessionToken == null) return;
    try {
      final result = _asMap(await _apiClient.getAvailability());
      if (result['availability'] == 'Available' ||
          result['availability'] == 'Busy') {
        _availability = result['availability'] as String;
        notifyListeners();
      }
    } on ApiException catch (error) {
      _errorMessage = error.message;
      notifyListeners();
    } catch (_) {
      // Keep the last known availability if a refresh cannot complete.
    }
  }

  WorkerAuthStatus _statusForVerification(String? verification) {
    switch (verification) {
      case 'Approved':
        return WorkerAuthStatus.approved;
      case 'Rejected':
        return WorkerAuthStatus.rejected;
      case 'Pending':
      default:
        return WorkerAuthStatus.pending;
    }
  }

  bool _fail(String message) {
    _errorMessage = message;
    _status = WorkerAuthStatus.error;
    notifyListeners();
    return false;
  }

  void _setStatus(WorkerAuthStatus value) {
    _status = value;
    _errorMessage = null;
    notifyListeners();
  }

  static String _normalizePhone(String phone) {
    final compact = phone.replaceAll(RegExp(r'\s+'), '');
    if (compact.startsWith('+92')) return '0${compact.substring(3)}';
    return compact;
  }

  static String? _validateCredentials(String phone, String password) {
    if (!RegExp(r'^\+?[0-9]{10,13}$').hasMatch(phone)) {
      return 'Durust phone number darj karein (10 se 13 digits).';
    }
    if (password.length < 8) return 'Password kam az kam 8 characters ka ho.';
    return null;
  }

  static Map<String, Object?> _asMap(Object? value) {
    if (value is! Map) return <String, Object?>{};
    return value.map<String, Object?>(
      (key, item) => MapEntry(key.toString(), item),
    );
  }

  static int? _asInt(Object? value) {
    if (value is int) return value;
    if (value is num) return value.toInt();
    return int.tryParse(value?.toString() ?? '');
  }

  static int _clampTrustScore(Object? value) {
    final score = _asInt(value) ?? 50;
    return score.clamp(0, 100).toInt();
  }
}
