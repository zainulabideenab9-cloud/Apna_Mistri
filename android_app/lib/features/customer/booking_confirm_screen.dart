import 'package:flutter/material.dart';

import '../../shared/theme/app_theme.dart';
import '../../shared/widgets/app_scaffold.dart';
import 'booking_controller.dart';
import 'booking_models.dart';
import 'booking_status_screen.dart';

/// Final review step before sending customer.bookings.create.
class BookingConfirmScreen extends StatefulWidget {
  const BookingConfirmScreen({
    required this.controller,
    required this.worker,
    required this.categoryName,
    required this.jobDescription,
    super.key,
  });

  final BookingController controller;
  final WorkerResult worker;
  final String categoryName;
  final String jobDescription;

  @override
  State<BookingConfirmScreen> createState() => _BookingConfirmScreenState();
}

class _BookingConfirmScreenState extends State<BookingConfirmScreen> {
  bool _submitting = false;

  Future<void> _confirm() async {
    setState(() => _submitting = true);
    final booking = await widget.controller.createBooking(
      widget.worker,
      widget.jobDescription,
    );
    if (!mounted) return;
    setState(() => _submitting = false);
    if (booking == null) return;
    await Navigator.of(context).pushReplacement(
      MaterialPageRoute(
        builder: (_) => BookingStatusScreen(
          controller: widget.controller,
          booking: booking,
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final estimate = widget.controller.estimate?.displayRange ??
        'Price estimate abhi available nahi';
    return AppScaffold(
      title: 'Booking Confirm Karein',
      body: ListView(
        children: [
          Card(
            child: Padding(
              padding: const EdgeInsets.all(20),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text(
                    'Booking Summary',
                    style: TextStyle(
                      color: AppTheme.navy,
                      fontSize: 20,
                      fontWeight: FontWeight.w800,
                    ),
                  ),
                  const SizedBox(height: 16),
                  _SummaryLine(label: 'Worker', value: widget.worker.name),
                  _SummaryLine(label: 'Category', value: widget.categoryName),
                  _SummaryLine(label: 'Area', value: widget.worker.areaName),
                  _SummaryLine(label: 'Estimate', value: estimate),
                  const SizedBox(height: 14),
                  const Text(
                    'Kaam ki tafseel',
                    style: TextStyle(
                      color: AppTheme.muted,
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                  const SizedBox(height: 5),
                  Text(
                    widget.jobDescription.isEmpty
                        ? 'Koi extra tafseel nahi di gayi.'
                        : widget.jobDescription,
                    style: const TextStyle(color: AppTheme.navy),
                  ),
                ],
              ),
            ),
          ),
          if (widget.controller.errorMessage != null) ...[
            const SizedBox(height: 12),
            Text(
              widget.controller.errorMessage!,
              style: const TextStyle(color: Colors.red),
            ),
          ],
          const SizedBox(height: 18),
          FilledButton(
            key: const Key('confirm_booking_button'),
            onPressed: _submitting ? null : _confirm,
            child: _submitting
                ? const SizedBox(
                    height: 20,
                    width: 20,
                    child: CircularProgressIndicator(strokeWidth: 2),
                  )
                : const Text('Confirm Booking'),
          ),
        ],
      ),
    );
  }
}

class _SummaryLine extends StatelessWidget {
  const _SummaryLine({required this.label, required this.value});

  final String label;
  final String value;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 5),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          SizedBox(
            width: 90,
            child: Text(label, style: const TextStyle(color: AppTheme.muted)),
          ),
          Expanded(
            child: Text(
              value,
              style: const TextStyle(
                color: AppTheme.navy,
                fontWeight: FontWeight.w700,
              ),
            ),
          ),
        ],
      ),
    );
  }
}
