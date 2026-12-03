import 'package:flutter/material.dart';

import '../../shared/theme/app_theme.dart';
import '../../shared/widgets/app_scaffold.dart';
import 'booking_controller.dart';
import 'booking_models.dart';
import 'booking_confirm_screen.dart';

/// Selected worker details and job description entry.
class WorkerProfileScreen extends StatefulWidget {
  const WorkerProfileScreen({
    required this.controller,
    required this.worker,
    required this.categoryName,
    super.key,
  });

  final BookingController controller;
  final WorkerResult worker;
  final String categoryName;

  @override
  State<WorkerProfileScreen> createState() => _WorkerProfileScreenState();
}

class _WorkerProfileScreenState extends State<WorkerProfileScreen> {
  final _description = TextEditingController();

  @override
  void dispose() {
    _description.dispose();
    super.dispose();
  }

  Future<void> _continue() async {
    if (_description.text.trim().length > 1000) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Description 1000 characters se kam rakhein.')),
      );
      return;
    }
    await Navigator.of(context).push(
      MaterialPageRoute(
        builder: (_) => BookingConfirmScreen(
          controller: widget.controller,
          worker: widget.worker,
          categoryName: widget.categoryName,
          jobDescription: _description.text.trim(),
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final estimate = widget.controller.estimate;
    return AppScaffold(
      title: 'Worker Profile',
      body: ListView(
        children: [
          Card(
            child: Padding(
              padding: const EdgeInsets.all(22),
              child: Column(
                children: [
                  const CircleAvatar(
                    radius: 34,
                    backgroundColor: Color(0xFFE2F4ED),
                    child: Icon(Icons.person, color: AppTheme.teal, size: 36),
                  ),
                  const SizedBox(height: 12),
                  Text(
                    widget.worker.name,
                    style: const TextStyle(
                      color: AppTheme.navy,
                      fontSize: 22,
                      fontWeight: FontWeight.w800,
                    ),
                  ),
                  Text(widget.categoryName,
                      style: const TextStyle(color: AppTheme.muted)),
                  const SizedBox(height: 18),
                  _Detail(label: 'Area', value: widget.worker.areaName),
                  _Detail(
                    label: 'Distance',
                    value: '${widget.worker.distanceKm.toStringAsFixed(1)} km',
                  ),
                  _Detail(
                    label: 'Trust Score',
                    value: '${widget.worker.trustScore.toStringAsFixed(0)}/100',
                  ),
                  _Detail(
                    label: 'Rating',
                    value: widget.worker.averageRating == null
                        ? 'No ratings yet'
                        : '${widget.worker.averageRating!.toStringAsFixed(1)} / 5',
                  ),
                  _Detail(
                    label: 'Completed jobs',
                    value: '${widget.worker.completedJobs}',
                  ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 14),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(18),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text(
                    'PKR Fair-Price Range',
                    style: TextStyle(
                      color: AppTheme.navy,
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                  const SizedBox(height: 8),
                  Text(
                    estimate?.displayRange ??
                        'Price estimate abhi available nahi',
                    key: const Key('profile_price_estimate'),
                    style: const TextStyle(
                      color: AppTheme.teal,
                      fontWeight: FontWeight.w800,
                      fontSize: 18,
                    ),
                  ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 14),
          TextField(
            key: const Key('job_description_field'),
            controller: _description,
            maxLength: 1000,
            maxLines: 4,
            decoration: const InputDecoration(
              labelText: 'Kaam ki tafseel',
              hintText: 'Masla ya required kaam mukhtasar likhein',
              alignLabelWithHint: true,
            ),
          ),
          const SizedBox(height: 14),
          FilledButton(
            onPressed: _continue,
            child: const Text('Book Karen'),
          ),
        ],
      ),
    );
  }
}

class _Detail extends StatelessWidget {
  const _Detail({required this.label, required this.value});

  final String label;
  final String value;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 5),
      child: Row(
        children: [
          Expanded(
            child: Text(label, style: const TextStyle(color: AppTheme.muted)),
          ),
          Text(
            value,
            style: const TextStyle(
              color: AppTheme.navy,
              fontWeight: FontWeight.w700,
            ),
          ),
        ],
      ),
    );
  }
}
