import 'package:flutter/foundation.dart';

import '../../core/network/api_client.dart';
import '../../core/session/session_store.dart';

/// Authentication state for the customer application.
enum AuthStatus { signedOut, signingIn, signedIn, error }

/// Coordinates customer authentication and the lightweight local session.
class AuthController extends ChangeNotifier {
  AuthController({
    required ApiClient apiClient,
    required SessionStore sessionStore,
  })  : _apiClient = apiClient,
        _sessionStore = sessionStore {
    initialized = _restoreSession();
  }

  final ApiClient _apiClient;
  final SessionStore _sessionStore;

  late final Future<void> initialized;

  AuthStatus _status = AuthStatus.signedOut;
  String? _customerName;
  String? _errorMessage;
  String? _selectedAreaId;
  String? _selectedAreaName;

  AuthStatus get status => _status;
  String? get customerName => _customerName;
  String? get errorMessage => _errorMessage;
  String? get selectedAreaId => _selectedAreaId;
  String? get selectedAreaName => _selectedAreaName;
  ApiClient get apiClient => _apiClient;

  Future<void> _restoreSession() async {
    final token = await _sessionStore.readToken();
    if (token == null || token.isEmpty) return;
    _apiClient.sessionToken = token;
    _status = AuthStatus.signedIn;
    _customerName ??= 'Customer';
    notifyListeners();
  }

  /// Signs in a customer and rejects valid accounts belonging to other roles.
  Future<bool> signIn(String phone, String password) async {
    final normalizedPhone = _normalizePhone(phone);
    final validationError = _validateCredentials(normalizedPhone, password);
    if (validationError != null) return _fail(validationError);

    _setStatus(AuthStatus.signingIn);
    try {
      final result = await _apiClient.login({
        'phone': normalizedPhone,
        'password': password,
      });
      final data = _asMap(result);
      if (data['role'] != 'customer') {
        _apiClient.sessionToken = null;
        await _sessionStore.clear();
        return _fail('This account is not a customer account.');
      }

      final token = data['token'];
      if (token is! String || token.isEmpty) {
        _apiClient.sessionToken = null;
        await _sessionStore.clear();
        return _fail('The server did not return a valid session token.');
      }
      await _sessionStore.writeToken(token);
      _customerName = data['name'] is String ? data['name'] as String : 'Customer';
      _errorMessage = null;
      _status = AuthStatus.signedIn;
      notifyListeners();
      return true;
    } on ApiException catch (error) {
      return _fail(error.message);
    } catch (_) {
      return _fail('Unable to sign in. Please try again.');
    }
  }

  /// Registers a customer account, then signs the customer in.
  Future<bool> signUp(String name, String phone, String password) async {
    final cleanName = name.trim();
    final normalizedPhone = _normalizePhone(phone);
    if (cleanName.isEmpty) return _fail('Name is required.');
    final validationError = _validateCredentials(normalizedPhone, password);
    if (validationError != null) return _fail(validationError);

    _setStatus(AuthStatus.signingIn);
    try {
      await _apiClient.register({
        'name': cleanName,
        'phone': normalizedPhone,
        'password': password,
        'role': 'customer',
      });
      return signIn(normalizedPhone, password);
    } on ApiException catch (error) {
      return _fail(error.message);
    } catch (_) {
      return _fail('Unable to create your account. Please try again.');
    }
  }

  /// Signs out locally even if the remote logout request cannot be completed.
  Future<void> signOut() async {
    try {
      if (_apiClient.sessionToken != null) {
        await _apiClient.logout();
      }
    } catch (_) {
      // Local credentials must still be cleared if the server is unavailable.
    } finally {
      _apiClient.sessionToken = null;
      await _sessionStore.clear();
      _customerName = null;
      _selectedAreaId = null;
      _selectedAreaName = null;
      _errorMessage = null;
      _status = AuthStatus.signedOut;
      notifyListeners();
    }
  }

  void selectArea({required String areaId, required String areaName}) {
    _selectedAreaId = areaId;
    _selectedAreaName = areaName;
    notifyListeners();
  }

  void clearError() {
    if (_errorMessage == null) return;
    _errorMessage = null;
    if (_status == AuthStatus.error) _status = AuthStatus.signedOut;
    notifyListeners();
  }

  bool _fail(String message) {
    _errorMessage = message;
    _status = AuthStatus.error;
    notifyListeners();
    return false;
  }

  void _setStatus(AuthStatus status) {
    _status = status;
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
      return 'Enter a valid phone number with 10 to 13 digits.';
    }
    if (password.length < 8) {
      return 'Password must be at least 8 characters.';
    }
    return null;
  }

  static Map<String, Object?> _asMap(Object? value) {
    if (value is! Map) return <String, Object?>{};
    return value.map<String, Object?>(
      (key, item) => MapEntry(key.toString(), item),
    );
  }
}
