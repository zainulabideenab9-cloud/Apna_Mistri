import 'package:flutter/material.dart';

import 'app/customer_app.dart';
import 'app/worker_app.dart';
import 'core/network/api_client.dart';
import 'core/session/session_store.dart';
import 'shared/theme/app_theme.dart';

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  runApp(const ApnaMistriApp());
}

enum AppRole { customer, worker }

class ApnaMistriApp extends StatefulWidget {
  const ApnaMistriApp({
    super.key,
    this.customerApiClient,
    this.workerApiClient,
    this.customerSessionStore,
    this.workerSessionStore,
  });

  final ApiClient? customerApiClient;
  final ApiClient? workerApiClient;
  final SessionStore? customerSessionStore;
  final SessionStore? workerSessionStore;

  @override
  State<ApnaMistriApp> createState() => _ApnaMistriAppState();
}

class _ApnaMistriAppState extends State<ApnaMistriApp> {
  AppRole? _role;

  @override
  Widget build(BuildContext context) {
    return switch (_role) {
      AppRole.customer => CustomerApp(
          apiClient: widget.customerApiClient,
          sessionStore: widget.customerSessionStore,
        ),
      AppRole.worker => WorkerApp(
          apiClient: widget.workerApiClient,
          sessionStore: widget.workerSessionStore,
        ),
      null => MaterialApp(
          title: 'Apna Mistri',
          debugShowCheckedModeBanner: false,
          theme: AppTheme.light(),
          darkTheme: AppTheme.dark(),
          home: RoleSelectionScreen(
            onCustomerSelected: () => setState(() => _role = AppRole.customer),
            onWorkerSelected: () => setState(() => _role = AppRole.worker),
          ),
        ),
    };
  }
}

class RoleSelectionScreen extends StatelessWidget {
  const RoleSelectionScreen({
    super.key,
    required this.onCustomerSelected,
    required this.onWorkerSelected,
  });

  final VoidCallback onCustomerSelected;
  final VoidCallback onWorkerSelected;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Scaffold(
      body: SafeArea(
        child: Center(
          child: SingleChildScrollView(
            padding: const EdgeInsets.all(24),
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 420),
              child: Column(
                mainAxisSize: MainAxisSize.min,
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Icon(
                    Icons.handyman_outlined,
                    size: 64,
                    color: theme.colorScheme.primary,
                  ),
                  const SizedBox(height: 24),
                  Text(
                    'Apna Mistri',
                    textAlign: TextAlign.center,
                    style: theme.textTheme.headlineMedium?.copyWith(
                      fontWeight: FontWeight.w800,
                    ),
                  ),
                  const SizedBox(height: 8),
                  Text(
                    'Trusted home services',
                    textAlign: TextAlign.center,
                    style: theme.textTheme.bodyLarge?.copyWith(
                      color: AppTheme.muted,
                    ),
                  ),
                  const SizedBox(height: 32),
                  Text(
                    'Continue as',
                    textAlign: TextAlign.center,
                    style: theme.textTheme.titleMedium?.copyWith(
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                  const SizedBox(height: 16),
                  FilledButton.icon(
                    onPressed: onCustomerSelected,
                    icon: const Icon(Icons.person_outline),
                    label: const Text('Customer'),
                  ),
                  const SizedBox(height: 12),
                  OutlinedButton.icon(
                    onPressed: onWorkerSelected,
                    icon: const Icon(Icons.engineering_outlined),
                    label: const Text('Worker'),
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}
