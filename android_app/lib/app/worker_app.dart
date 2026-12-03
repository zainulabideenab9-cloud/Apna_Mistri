import 'package:flutter/material.dart';

import '../core/config/app_config.dart';
import '../core/network/api_client.dart';
import '../core/network/tcp_client.dart';
import '../core/session/session_store.dart';
import '../features/worker/pending_verification_screen.dart';
import '../features/worker/worker_auth_controller.dart';
import '../features/worker/worker_home_screen.dart';
import '../features/worker/worker_register_screen.dart';
import '../features/worker/worker_sign_in_screen.dart';
import '../shared/theme/app_theme.dart';

/// Worker application shell wiring sign-in, registration and verification.
class WorkerApp extends StatefulWidget {
  const WorkerApp({
    this.apiClient,
    this.sessionStore,
    super.key,
  });

  final ApiClient? apiClient;
  final SessionStore? sessionStore;

  @override
  State<WorkerApp> createState() => _WorkerAppState();
}

class _WorkerAppState extends State<WorkerApp> {
  late final ApiClient _apiClient;
  late final SessionStore _sessionStore;
  late final WorkerAuthController _controller;
  bool _showRegistration = false;

  @override
  void initState() {
    super.initState();
    _apiClient = widget.apiClient ?? ApiClient(TcpClient(const AppConfig()));
    _sessionStore = widget.sessionStore ?? InMemorySessionStore();
    _controller = WorkerAuthController(
      apiClient: _apiClient,
      sessionStore: _sessionStore,
    );
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Apna Mistri Worker',
      debugShowCheckedModeBanner: false,
      theme: AppTheme.light,
      home: FutureBuilder<void>(
        future: _controller.initialized,
        builder: (context, snapshot) {
          if (snapshot.connectionState != ConnectionState.done) {
            return const Scaffold(
              body: Center(child: CircularProgressIndicator()),
            );
          }
          return AnimatedBuilder(
            animation: _controller,
            builder: (context, _) {
              switch (_controller.status) {
                case WorkerAuthStatus.approved:
                  return WorkerHomeScreen(
                    controller: _controller,
                    onSignOut: _controller.signOut,
                  );
                case WorkerAuthStatus.pending:
                case WorkerAuthStatus.rejected:
                  return PendingVerificationScreen(controller: _controller);
                case WorkerAuthStatus.signedOut:
                case WorkerAuthStatus.signingIn:
                case WorkerAuthStatus.error:
                  if (_showRegistration) {
                    return WorkerRegisterScreen(
                      controller: _controller,
                      onSignIn: () =>
                          setState(() => _showRegistration = false),
                    );
                  }
                  return WorkerSignInScreen(
                    controller: _controller,
                    onRegister: () =>
                        setState(() => _showRegistration = true),
                  );
              }
            },
          );
        },
      ),
    );
  }
}
