import 'dart:async';

import 'package:flutter/material.dart';

import '../../shared/theme/app_theme.dart';
import '../../shared/widgets/app_scaffold.dart';
import 'worker_auth_controller.dart';
import 'worker_booking_controller.dart';
import 'worker_bookings_screen.dart';

/// Approved worker dashboard with availability, trust score and booking inbox.
class WorkerHomeScreen extends StatefulWidget {
  const WorkerHomeScreen({
    required this.controller,
    this.onSignOut,
    super.key,
  });

  final WorkerAuthController controller;
  final VoidCallback? onSignOut;

  @override
  State<WorkerHomeScreen> createState() => _WorkerHomeScreenState();
}

class _WorkerHomeScreenState extends State<WorkerHomeScreen> {
  bool _updatingAvailability = false;

  @override
  void initState() {
    super.initState();
    unawaited(widget.controller.getAvailability());
  }

  Future<void> _changeAvailability(bool value) async {
    setState(() => _updatingAvailability = true);
    await widget.controller.setAvailability(value);
    if (mounted) setState(() => _updatingAvailability = false);
  }

  Future<void> _openBookings() async {
    final controller = WorkerBookingController(
      apiClient: widget.controller.apiClient,
    );
    await Navigator.of(context).push(
      MaterialPageRoute(
        builder: (_) => WorkerBookingsScreen(
          controller: controller,
          apiClient: widget.controller.apiClient,
        ),
      ),
    );
    controller.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return AnimatedBuilder(
      animation: widget.controller,
      builder: (context, _) {
        if (widget.controller.status != WorkerAuthStatus.approved) {
          return AppScaffold(
            title: 'Apna Mistri Worker',
            body: const Center(
              child: Text('Aapka account abhi approved nahi hai.'),
            ),
          );
        }

        final available = widget.controller.isAvailable;
        return AppScaffold(
          title: 'Apna Mistri Worker',
          actions: [
            IconButton(
              tooltip: 'Sign Out',
              onPressed: widget.onSignOut ?? widget.controller.signOut,
              icon: const Icon(Icons.logout),
            ),
          ],
          body: ListView(
            children: [
              const SizedBox(height: 8),
              ClipRRect(
                borderRadius: BorderRadius.circular(24),
                child: SizedBox(
                  height: 172,
                  width: double.infinity,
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
              const SizedBox(height: 18),
              Text(
                'Assalam-o-Alaikum${widget.controller.name == null ? '' : ', ${widget.controller.name}'}',
                key: const Key('worker_greeting'),
                style: const TextStyle(
                  color: AppTheme.navy,
                  fontSize: 25,
                  fontWeight: FontWeight.w800,
                ),
              ),
              const SizedBox(height: 8),
              const Text(
                'Apne kaam aur availability ko yahan manage karein.',
                style: TextStyle(color: AppTheme.muted, height: 1.5),
              ),
              const SizedBox(height: 20),
              Card(
                color: Colors.white.withValues(alpha: 0.88),
                elevation: 5,
                shadowColor: AppTheme.navy.withValues(alpha: 0.10),
                shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(22),
                ),
                child: ListTile(
                  key: const Key('worker_bookings_entry'),
                  leading: const CircleAvatar(
                    backgroundColor: Color(0xFFE2F4ED),
                    child: Icon(Icons.assignment, color: AppTheme.teal),
                  ),
                  title: const Text(
                    'Meri Bookings',
                    style: TextStyle(
                      color: AppTheme.navy,
                      fontWeight: FontWeight.w800,
                    ),
                  ),
                  subtitle: const Text('Nayi requests aur jari kaam dekhein'),
                  trailing: const Icon(Icons.chevron_right),
                  onTap: _openBookings,
                ),
              ),
              const SizedBox(height: 14),
              Card(
                color: Colors.white.withValues(alpha: 0.84),
                elevation: 5,
                shadowColor: AppTheme.navy.withValues(alpha: 0.10),
                shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(22),
                ),
                child: Padding(
                  padding: const EdgeInsets.all(20),
                  child: Row(
                    children: [
                      CircleAvatar(
                        backgroundColor: const Color(0xFFE2F4ED),
                        child: Icon(
                          available ? Icons.wifi : Icons.pause_circle_outline,
                          color: AppTheme.teal,
                        ),
                      ),
                      const SizedBox(width: 14),
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            const Text(
                              'Online Hain',
                              style: TextStyle(
                                color: AppTheme.navy,
                                fontWeight: FontWeight.w700,
                              ),
                            ),
                            const SizedBox(height: 4),
                            Text(
                              available
                                  ? 'Aap naye kaam ke liye dastiyab hain.'
                                  : 'Aap filhal naye kaam ke liye dastiyab nahi.',
                              key: const Key('availability_status_text'),
                              style: const TextStyle(
                                color: AppTheme.muted,
                                fontSize: 12,
                              ),
                            ),
                          ],
                        ),
                      ),
                      if (_updatingAvailability)
                        const SizedBox(
                          width: 22,
                          height: 22,
                          child: CircularProgressIndicator(strokeWidth: 2),
                        )
                      else
                        Switch(
                          key: const Key('worker_availability_switch'),
                          value: available,
                          activeColor: AppTheme.green,
                          onChanged: _changeAvailability,
                        ),
                    ],
                  ),
                ),
              ),
              if (widget.controller.errorMessage != null) ...[
                const SizedBox(height: 10),
                Text(
                  widget.controller.errorMessage!,
                  style: const TextStyle(color: Colors.red),
                ),
              ],
              const SizedBox(height: 16),
              Card(
                color: Colors.white.withValues(alpha: 0.90),
                elevation: 6,
                shadowColor: AppTheme.navy.withValues(alpha: 0.12),
                shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(22),
                ),
                child: Padding(
                  padding: const EdgeInsets.all(22),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Text(
                        'Aapka Trust Score',
                        style: TextStyle(
                          color: AppTheme.muted,
                          fontWeight: FontWeight.w600,
                        ),
                      ),
                      const SizedBox(height: 8),
                      Row(
                        crossAxisAlignment: CrossAxisAlignment.end,
                        children: [
                          Text(
                            '${widget.controller.trustScore}',
                            key: const Key('worker_trust_score'),
                            style: const TextStyle(
                              color: AppTheme.navy,
                              fontSize: 34,
                              fontWeight: FontWeight.w900,
                            ),
                          ),
                          const Padding(
                            padding: EdgeInsets.only(bottom: 5, left: 5),
                            child: Text(
                              '/ 100',
                              style: TextStyle(
                                color: AppTheme.muted,
                                fontSize: 17,
                                fontWeight: FontWeight.w600,
                              ),
                            ),
                          ),
                        ],
                      ),
                      const SizedBox(height: 12),
                      ClipRRect(
                        borderRadius: BorderRadius.circular(20),
                        child: LinearProgressIndicator(
                          value: widget.controller.trustScore / 100,
                          minHeight: 9,
                          backgroundColor: AppTheme.teal.withOpacity(0.12),
                          color: AppTheme.green,
                        ),
                      ),
                      const SizedBox(height: 10),
                      const Text(
                        'Achi service aur waqt par kaam mukammal karne se aapka score behtar hota hai.',
                        style: TextStyle(
                          color: AppTheme.muted,
                          height: 1.4,
                        ),
                      ),
                    ],
                  ),
                ),
              ),
            ],
          ),
        );
      },
    );
  }
}
