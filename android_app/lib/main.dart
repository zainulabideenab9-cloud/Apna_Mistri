import 'package:apna_mistri/app/customer_app.dart';
import 'package:apna_mistri/app/worker_app.dart';
import 'package:apna_mistri/core/network/api_client.dart';
import 'package:apna_mistri/core/session/session_store.dart';
import 'package:apna_mistri/shared/theme/app_theme.dart';
import 'package:flutter/material.dart';

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  runApp(const ApnaMistriApp());
}

/// Chooses a role, then hands off to the existing role-specific app shell.
/// CustomerApp and WorkerApp own their MaterialApps, so they are never nested.
class ApnaMistriApp extends StatefulWidget {
  const ApnaMistriApp({
    this.customerApiClient,
    this.customerSessionStore,
    this.workerApiClient,
    this.workerSessionStore,
    super.key,
  });

  final ApiClient? customerApiClient;
  final SessionStore? customerSessionStore;
  final ApiClient? workerApiClient;
  final SessionStore? workerSessionStore;

  @override
  State<ApnaMistriApp> createState() => _ApnaMistriAppState();
}

enum _Role { customer, worker }

class _ApnaMistriAppState extends State<ApnaMistriApp> {
  _Role? role;

  @override
  Widget build(BuildContext context) {
    if (role == _Role.customer) {
      return CustomerApp(
        apiClient: widget.customerApiClient,
        sessionStore: widget.customerSessionStore,
      );
    }
    if (role == _Role.worker) {
      return WorkerApp(
        apiClient: widget.workerApiClient,
        sessionStore: widget.workerSessionStore,
      );
    }
    return MaterialApp(
      debugShowCheckedModeBanner: false,
      theme: AppTheme.light,
      home: RoleSelectionScreen(
        onCustomer: () => setState(() => role = _Role.customer),
        onWorker: () => setState(() => role = _Role.worker),
      ),
    );
  }
}

class RoleSelectionScreen extends StatelessWidget {
  const RoleSelectionScreen({
    required this.onCustomer,
    required this.onWorker,
    super.key,
  });

  final VoidCallback onCustomer;
  final VoidCallback onWorker;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFFF7F5EF),
      body: SafeArea(
        child: Center(
          child: SingleChildScrollView(
            padding: const EdgeInsets.all(24),
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 440),
              child: Column(
                mainAxisSize: MainAxisSize.min,
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Container(
                    height: 104,
                    width: 104,
                    alignment: Alignment.center,
                    decoration: BoxDecoration(
                      gradient: const LinearGradient(
                        colors: [Color(0xFF0F8B83), Color(0xFF35A879)],
                      ),
                      borderRadius: BorderRadius.circular(30),
                    ),
                    child: const Icon(
                      Icons.home_repair_service_rounded,
                      color: Colors.white,
                      size: 52,
                    ),
                  ),
                  const SizedBox(height: 24),
                  Text(
                    'Apna Mistri',
                    textAlign: TextAlign.center,
                    style: Theme.of(context).textTheme.headlineMedium?.copyWith(
                          color: const Color(0xFF142B45),
                          fontWeight: FontWeight.w800,
                        ),
                  ),
                  const SizedBox(height: 8),
                  Text(
                    'Trusted home services, all in one place.',
                    textAlign: TextAlign.center,
                    style: Theme.of(context).textTheme.bodyLarge,
                  ),
                  const SizedBox(height: 36),
                  Text(
                    'Continue as',
                    textAlign: TextAlign.center,
                    style: Theme.of(context).textTheme.titleMedium,
                  ),
                  const SizedBox(height: 16),
                  _RoleButton(
                    title: 'Customer',
                    subtitle: 'Find trusted workers for your home',
                    icon: Icons.person_rounded,
                    onTap: onCustomer,
                  ),
                  const SizedBox(height: 14),
                  _RoleButton(
                    title: 'Worker',
                    subtitle: 'Manage your services and bookings',
                    icon: Icons.handyman_rounded,
                    onTap: onWorker,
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

class _RoleButton extends StatelessWidget {
  const _RoleButton({
    required this.title,
    required this.subtitle,
    required this.icon,
    required this.onTap,
  });

  final String title;
  final String subtitle;
  final IconData icon;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return Material(
      color: Colors.white,
      elevation: 2,
      borderRadius: BorderRadius.circular(22),
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(22),
        child: Padding(
          padding: const EdgeInsets.all(20),
          child: Row(
            children: [
              Icon(icon, size: 34, color: const Color(0xFF0F8B83)),
              const SizedBox(width: 16),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(title, style: Theme.of(context).textTheme.titleLarge),
                    const SizedBox(height: 4),
                    Text(subtitle),
                  ],
                ),
              ),
              const Icon(Icons.arrow_forward_ios_rounded, size: 18),
            ],
          ),
        ),
      ),
    );
  }
}
