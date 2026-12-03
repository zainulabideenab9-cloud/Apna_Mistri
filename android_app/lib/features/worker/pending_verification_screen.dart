import 'package:flutter/material.dart';

import '../../shared/theme/app_theme.dart';
import '../../shared/widgets/app_scaffold.dart';
import 'worker_auth_controller.dart';

/// Shared pending/rejected verification screen.
class PendingVerificationScreen extends StatelessWidget {
  const PendingVerificationScreen({
    required this.controller,
    super.key,
  });

  final WorkerAuthController controller;

  @override
  Widget build(BuildContext context) {
    final rejected = controller.status == WorkerAuthStatus.rejected;
    return AppScaffold(
      title: 'Apna Mistri Worker',
      body: SingleChildScrollView(
        padding: const EdgeInsets.symmetric(vertical: 16),
        child: Center(
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 460),
            child: Card(
              color: Colors.white.withValues(alpha: 0.92),
              elevation: 7,
              shadowColor: AppTheme.navy.withValues(alpha: 0.12),
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(22),
              ),
              child: Padding(
                padding: const EdgeInsets.all(26),
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    ClipRRect(
                      borderRadius: BorderRadius.circular(24),
                      child: AspectRatio(
                        aspectRatio: 2.15,
                        child: Image.asset(
                          'assets/images/worker-flow.png',
                          fit: BoxFit.cover,
                          errorBuilder: (context, error, stackTrace) => Container(
                            decoration: const BoxDecoration(
                              gradient: LinearGradient(
                                colors: [AppTheme.navy, AppTheme.teal],
                                begin: Alignment.topLeft,
                                end: Alignment.bottomRight,
                              ),
                            ),
                            alignment: Alignment.center,
                            child: const Text(
                              'Apna Mistri',
                              style: TextStyle(
                                color: Colors.white,
                                fontSize: 25,
                                fontWeight: FontWeight.w800,
                              ),
                            ),
                          ),
                        ),
                      ),
                    ),
                    const SizedBox(height: 22),
                    Icon(
                      rejected ? Icons.cancel_outlined : Icons.hourglass_top,
                      color: rejected ? Colors.redAccent : AppTheme.teal,
                      size: 58,
                    ),
                    const SizedBox(height: 18),
                    Text(
                      rejected ? 'Tasdeeq Rad Ho Gayi' : 'Tasdeeq Jaari Hai',
                      key: const Key('worker_verification_heading'),
                      textAlign: TextAlign.center,
                      style: const TextStyle(
                        color: AppTheme.navy,
                        fontSize: 24,
                        fontWeight: FontWeight.w800,
                      ),
                    ),
                    const SizedBox(height: 12),
                    Text(
                      rejected
                          ? 'Aapki registration tasdeeq ke baad approve nahi hui. Mazeed maloomat ke liye administration se rabta karein.'
                          : 'Aapki registration mil gayi hai. Admin team aapki maloomat check kar rahi hai. Approval ke baad aap worker home use kar sakenge.',
                      textAlign: TextAlign.center,
                      style: const TextStyle(
                        color: AppTheme.muted,
                        height: 1.5,
                      ),
                    ),
                    if (controller.name != null) ...[
                      const SizedBox(height: 12),
                      Text(
                        controller.name!,
                        style: const TextStyle(
                          color: AppTheme.navy,
                          fontWeight: FontWeight.w700,
                        ),
                      ),
                    ],
                    const SizedBox(height: 24),
                    SizedBox(
                      width: double.infinity,
                      child: FilledButton(
                        onPressed: controller.signOut,
                        child: const Text('Sign Out'),
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}
