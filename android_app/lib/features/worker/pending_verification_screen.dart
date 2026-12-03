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
      body: Center(
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 460),
          child: Card(
            child: Padding(
              padding: const EdgeInsets.all(26),
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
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
    );
  }
}
