import 'package:flutter/material.dart';

import '../../shared/theme/app_theme.dart';
import '../../shared/widgets/app_scaffold.dart';
import 'booking_controller.dart';
import 'booking_models.dart';
import 'worker_profile_screen.dart';

/// Displays nearby approved/available workers and the area's price estimate.
class WorkerResultsScreen extends StatefulWidget {
  const WorkerResultsScreen({
    required this.controller,
    required this.categoryId,
    required this.categoryName,
    super.key,
  });

  final BookingController controller;
  final String categoryId;
  final String categoryName;

  @override
  State<WorkerResultsScreen> createState() => _WorkerResultsScreenState();
}

class _WorkerResultsScreenState extends State<WorkerResultsScreen> {
  @override
  void initState() {
    super.initState();
    widget.controller.loadWorkers(widget.categoryId);
    widget.controller.loadEstimate(widget.categoryId);
  }

  Future<void> _openWorker(WorkerResult worker) async {
    await Navigator.of(context).push(
      MaterialPageRoute(
        builder: (_) => WorkerProfileScreen(
          controller: widget.controller,
          worker: worker,
          categoryName: widget.categoryName,
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return AnimatedBuilder(
      animation: widget.controller,
      builder: (context, _) {
        final estimate = widget.controller.estimate;
        return AppScaffold(
          title: widget.categoryName,
          body: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Card(
                child: Padding(
                  padding: const EdgeInsets.all(16),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Text(
                        'Fair price estimate',
                        style: TextStyle(
                          color: AppTheme.navy,
                          fontWeight: FontWeight.w700,
                        ),
                      ),
                      const SizedBox(height: 6),
                      Text(
                        estimate?.displayRange ??
                            (widget.controller.estimateUnavailable
                                ? 'Price estimate abhi available nahi'
                                : 'Price estimate load ho raha hai...'),
                        key: const Key('price_estimate_header'),
                        style: const TextStyle(
                          color: AppTheme.teal,
                          fontSize: 18,
                          fontWeight: FontWeight.w800,
                        ),
                      ),
                      const SizedBox(height: 4),
                      const Text(
                        'Yeh sirf andaza hai; final qeemat kaam dekh kar tay hogi.',
                        style: TextStyle(color: AppTheme.muted, fontSize: 12),
                      ),
                    ],
                  ),
                ),
              ),
              const SizedBox(height: 16),
              if (widget.controller.state == BookingLoadState.loading)
                const Expanded(
                  child: Center(child: CircularProgressIndicator()),
                )
              else if (widget.controller.state == BookingLoadState.error)
                Expanded(
                  child: Center(
                    child: Column(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        Text(
                          widget.controller.errorMessage ?? 'Error',
                          textAlign: TextAlign.center,
                        ),
                        const SizedBox(height: 12),
                        FilledButton(
                          onPressed: () =>
                              widget.controller.loadWorkers(widget.categoryId),
                          child: const Text('Dobara Koshish Karein'),
                        ),
                      ],
                    ),
                  ),
                )
              else if (widget.controller.workers.isEmpty)
                const Expanded(
                  child: Center(
                    child: Text(
                      'Is area mein abhi koi verified worker available nahi',
                      key: Key('no_workers_message'),
                      textAlign: TextAlign.center,
                      style: TextStyle(
                        color: AppTheme.muted,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                  ),
                )
              else
                Expanded(
                  child: ListView.separated(
                    itemCount: widget.controller.workers.length,
                    separatorBuilder: (_, __) => const SizedBox(height: 10),
                    itemBuilder: (context, index) {
                      final worker = widget.controller.workers[index];
                      return _WorkerCard(
                        worker: worker,
                        onTap: () => _openWorker(worker),
                      );
                    },
                  ),
                ),
            ],
          ),
        );
      },
    );
  }
}

class _WorkerCard extends StatelessWidget {
  const _WorkerCard({required this.worker, required this.onTap});

  final WorkerResult worker;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final rating = worker.averageRating == null
        ? 'No ratings yet'
        : '★ ${worker.averageRating!.toStringAsFixed(1)} / 5';
    return Card(
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(22),
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  const CircleAvatar(
                    backgroundColor: Color(0xFFE2F4ED),
                    child: Icon(Icons.person, color: AppTheme.teal),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Text(
                      worker.name,
                      key: Key('worker_name_${worker.workerUserId}'),
                      style: const TextStyle(
                        color: AppTheme.navy,
                        fontWeight: FontWeight.w800,
                        fontSize: 17,
                      ),
                    ),
                  ),
                  const Icon(Icons.verified, color: AppTheme.green),
                ],
              ),
              const SizedBox(height: 12),
              Wrap(
                spacing: 14,
                runSpacing: 8,
                children: [
                  _Info(icon: Icons.location_on, text: worker.areaName),
                  _Info(
                    icon: Icons.near_me,
                    text: '${worker.distanceKm.toStringAsFixed(1)} km',
                  ),
                  _Info(
                    icon: Icons.star,
                    text: '${worker.trustScore.toStringAsFixed(0)}/100 trust',
                  ),
                  _Info(icon: Icons.reviews, text: rating),
                  _Info(
                    icon: Icons.check_circle_outline,
                    text: '${worker.completedJobs} jobs',
                  ),
                ],
              ),
              const SizedBox(height: 10),
              const Align(
                alignment: Alignment.centerRight,
                child: Text(
                  'Profile dekhein  ›',
                  style: TextStyle(
                    color: AppTheme.teal,
                    fontWeight: FontWeight.w700,
                  ),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _Info extends StatelessWidget {
  const _Info({required this.icon, required this.text});

  final IconData icon;
  final String text;

  @override
  Widget build(BuildContext context) {
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Icon(icon, size: 15, color: AppTheme.teal),
        const SizedBox(width: 4),
        Text(text, style: const TextStyle(color: AppTheme.muted, fontSize: 12)),
      ],
    );
  }
}
