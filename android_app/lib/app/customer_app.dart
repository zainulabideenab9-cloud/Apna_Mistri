import 'package:flutter/material.dart';

import '../core/config/app_config.dart';
import '../core/network/api_client.dart';
import '../core/network/tcp_client.dart';
import '../core/session/session_store.dart';
import '../features/auth/auth_controller.dart';
import '../features/auth/sign_in_screen.dart';
import '../features/auth/sign_up_screen.dart';
import '../features/customer/home_screen.dart';
import '../shared/theme/app_theme.dart';

/// Customer application shell that owns the authentication flow.
class CustomerApp extends StatefulWidget {
  const CustomerApp({
    this.apiClient,
    this.sessionStore,
    super.key,
  });

  final ApiClient? apiClient;
  final SessionStore? sessionStore;

  static const List<String> categories = [
    'Electrician',
    'Plumber',
    'AC Technician',
    'Motor Mechanic',
    'Carpenter',
    'Painter',
    'General Technician',
  ];

  @override
  State<CustomerApp> createState() => _CustomerAppState();
}

class _CustomerAppState extends State<CustomerApp> {
  late final ApiClient _apiClient;
  late final SessionStore _sessionStore;
  late final AuthController _authController;
  bool _showSignUp = false;

  @override
  void initState() {
    super.initState();
    _apiClient = widget.apiClient ?? ApiClient(TcpClient(const AppConfig()));
    _sessionStore = widget.sessionStore ?? InMemorySessionStore();
    _authController = AuthController(
      apiClient: _apiClient,
      sessionStore: _sessionStore,
    );
  }

  @override
  void dispose() {
    _authController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Apna Mistri',
      debugShowCheckedModeBanner: false,
      theme: AppTheme.light,
      home: FutureBuilder<void>(
        future: _authController.initialized,
        builder: (context, snapshot) {
          if (snapshot.connectionState != ConnectionState.done) {
            return const Scaffold(
              body: Center(child: CircularProgressIndicator()),
            );
          }
          return AnimatedBuilder(
            animation: _authController,
            builder: (context, _) {
              if (_authController.status == AuthStatus.signedIn) {
                return HomeScreen(
                  controller: _authController,
                  apiClient: _apiClient,
                  onSignOut: _authController.signOut,
                );
              }
              if (_showSignUp) {
                return SignUpScreen(
                  controller: _authController,
                  onSignIn: () => setState(() => _showSignUp = false),
                );
              }
              return SignInScreen(
                controller: _authController,
                onCreateAccount: () => setState(() => _showSignUp = true),
              );
            },
          );
        },
      ),
    );
  }
}
