import 'package:flutter/material.dart';

import '../../core/network/api_client.dart';
import '../../shared/theme/app_theme.dart';
import '../../shared/widgets/app_scaffold.dart';
import 'booking_controller.dart';
import 'booking_models.dart';
import 'complaint_screen.dart';
import 'rating_screen.dart';

/// Booking timeline with pending cancellation and completed-booking actions.
class BookingStatusScreen extends StatefulWidget {
  const BookingStatusScreen({
    required this.controller,
    required this.booking,
    this.apiClient,
    super.key,
  });

  final BookingController controller;
  final CustomerBooking booking;
  final ApiClient? apiClient;

  @override
  State<BookingStatusScreen> createState() => _BookingStatusScreenState();
}

class _BookingStatusScreenState extends State<BookingStatusScreen> {
  late CustomerBooking _booking;
  bool _working = false;

  @override
  void initState() {
    super.initState();
    _booking = widget.booking;
  }

  Future<void> _refresh() async {
    setState(() => _working = true);
    await widget.controller.refreshBookings();
    final refreshed = await widget.controller.findBooking(_booking.bookingId);
    if (mounted) {
      setState(() {
        if (refreshed != null) _booking = refreshed;
        _working = false;
      });
    }
  }

  Future<void> _cancel() async {
    setState(() => _working = true);
    final success = await widget.controller.cancelBooking(_booking.bookingId);
    if (!mounted) return;
    setState(() {
      _working = false;
      if (success) {
        _booking = CustomerBooking(
          bookingId: _booking.bookingId,
          status: 'Cancelled',
          workerUserId: _booking.workerUserId,
          workerName: _booking.workerName,
          categoryName: _booking.categoryName,
          areaName: _booking.areaName,
          categoryId: _booking.categoryId,
          areaId: _booking.areaId,
          jobDescription: _booking.jobDescription,
          estimatedMinPkr: _booking.estimatedMinPkr,
          estimatedMaxPkr: _booking.estimatedMaxPkr,
          createdAt: _booking.createdAt,
          updatedAt: _booking.updatedAt,
        );
      }
    });
  }

  Future<void> _openRating() async {
    final api = widget.apiClient;
    if (api == null) {
      _showApiContextMessage();
      return;
    }
    await Navigator.of(context).push(
      MaterialPageRoute(
        builder: (_) => RatingScreen(
          apiClient: api,
          bookingId: _booking.bookingId,
        ),
      ),
    );
  }

  Future<void> _openComplaint() async {
    final api = widget.apiClient;
    if (api == null) {
      _showApiContextMessage();
      return;
    }
    await Navigator.of(context).push(
      MaterialPageRoute(
        builder: (_) => ComplaintScreen(
          apiClient: api,
          bookingId: _booking.bookingId,
        ),
      ),
    );
  }

  void _showApiContextMessage() {
    ScaffoldMessenger.of(context).showSnackBar(
      const SnackBar(
        content: Text(
          'Rating aur complaint ke liye booking history se booking kholein.',
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final steps = _statusSteps(_booking.status);
    return AppScaffold(
      title: 'Booking Status',
      actions: [
        IconButton(
          tooltip: 'Refresh booking',
          onPressed: _working ? null : _refresh,
          icon: const Icon(Icons.refresh),
        ),
      ],
      body: ListView(
        children: [
          Card(
            child: Padding(
              padding: const EdgeInsets.all(20),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    'Booking #${_booking.bookingId}',
                    style: const TextStyle(
                      color: AppTheme.navy,
                      fontSize: 20,
                      fontWeight: FontWeight.w800,
                    ),
                  ),
                  const SizedBox(height: 6),
                  Text(
                    _booking.status,
                    key: const Key('booking_current_status'),
                    style: const TextStyle(
                      color: AppTheme.teal,
                      fontSize: 18,
                      fontWeight: FontWeight.w800,
                    ),
                  ),
                  const SizedBox(height: 18),
                  for (final step in steps)
                    _TimelineStep(
                      label: step.label,
                      detail: step.detail,
                      active: step.active,
                    ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 14),
          if (_booking.status == 'Pending')
            FilledButton(
              onPressed: _working ? null : _cancel,
              child: _working
                  ? const CircularProgressIndicator()
                  : const Text('Booking Cancel Karein'),
            ),
          if (_booking.status == 'Completed') ...[
            FilledButton.icon(
              key: const Key('rate_booking_button'),
              onPressed: _openRating,
              icon: const Icon(Icons.star),
              label: const Text('Rate Karen'),
            ),
            const SizedBox(height: 8),
            OutlinedButton.icon(
              key: const Key('complaint_booking_button'),
              onPressed: _openComplaint,
              icon: const Icon(Icons.report_problem_outlined),
              label: const Text('Complaint Karen'),
            ),
          ],
          if (widget.controller.errorMessage != null) ...[
            const SizedBox(height: 10),
            Text(
              widget.controller.errorMessage!,
              style: const TextStyle(color: Colors.red),
            ),
          ],
        ],
      ),
    );
  }
}

class _StepData {
  const _StepData(this.label, this.detail, this.active);

  final String label;
  final String detail;
  final bool active;
}

List<_StepData> _statusSteps(String status) {
  const normal = ['Pending', 'Accepted', 'InProgress', 'Completed'];
  if (status == 'Cancelled' || status == 'Declined') {
    return [
      _StepData('Pending', 'Booking receive ho gayi.', true),
      _StepData(
        status,
        status == 'Cancelled'
            ? 'Customer ne booking cancel kar di.'
            : 'Worker ne booking accept nahi ki.',
        true,
      ),
    ];
  }
  final activeIndex = normal.indexOf(status);
  return [
    _StepData('Pending', 'Booking worker ko bhej di gayi.', activeIndex >= 0),
    _StepData('Accepted', 'Worker ne booking accept kar li.', activeIndex >= 1),
    _StepData('InProgress', 'Kaam par amal jaari hai.', activeIndex >= 2),
    _StepData('Completed', 'Kaam mukammal ho gaya.', activeIndex >= 3),
  ];
}

class _TimelineStep extends StatelessWidget {
  const _TimelineStep({
    required this.label,
    required this.detail,
    required this.active,
  });

  final String label;
  final String detail;
  final bool active;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 17),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(
            active ? Icons.check_circle : Icons.radio_button_unchecked,
            color: active ? AppTheme.green : AppTheme.muted,
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  label,
                  style: TextStyle(
                    color: active ? AppTheme.navy : AppTheme.muted,
                    fontWeight: FontWeight.w800,
                  ),
                ),
                const SizedBox(height: 3),
                Text(detail, style: const TextStyle(color: AppTheme.muted)),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
