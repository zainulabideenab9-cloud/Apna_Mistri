import 'dart:async';

import 'package:flutter/material.dart';

import '../../core/network/api_client.dart';
import '../../shared/theme/app_theme.dart';
import '../../shared/widgets/app_scaffold.dart';
import 'worker_booking_controller.dart';

/// Roman Urdu booking inbox for approved workers.
class WorkerBookingsScreen extends StatefulWidget {
  const WorkerBookingsScreen({
    required this.controller,
    required this.apiClient,
    super.key,
  });

  final WorkerBookingController controller;
  final ApiClient apiClient;

  @override
  State<WorkerBookingsScreen> createState() => _WorkerBookingsScreenState();
}

class _WorkerBookingsScreenState extends State<WorkerBookingsScreen> {
  StreamSubscription<Map<String, Object?>>? _eventSubscription;

  @override
  void initState() {
    super.initState();
    unawaited(widget.controller.load());
    _eventSubscription = widget.apiClient.events.listen((event) {
      if (event['type'] == 'event' &&
          event['event'] == 'availability.changed') {
        unawaited(widget.controller.load());
      }
    });
  }

  @override
  void dispose() {
    _eventSubscription?.cancel();
    super.dispose();
  }

  int _bookingId(Map<String, Object?> booking) {
    final value = booking['booking_id'];
    if (value is int) return value;
    if (value is num) return value.toInt();
    return int.tryParse(value?.toString() ?? '') ?? 0;
  }

  String _title(Map<String, Object?> booking) {
    final customer = booking['customer_name']?.toString();
    final category = booking['category_name']?.toString();
    final description = booking['job_description']?.toString();
    final parts = [
      if (customer != null && customer.isNotEmpty) customer,
      if (category != null && category.isNotEmpty) category,
    ];
    return parts.isEmpty ? (description ?? 'Booking') : parts.join(' • ');
  }

  Future<void> _run(Future<bool> Function(int) action,
      Map<String, Object?> booking) async {
    await action(_bookingId(booking));
  }

  @override
  Widget build(BuildContext context) {
    return AnimatedBuilder(
      animation: widget.controller,
      builder: (context, _) {
        final controller = widget.controller;
        return AppScaffold(
          title: 'Meri Bookings',
          actions: [
            IconButton(
              tooltip: 'Refresh bookings',
              onPressed: controller.load,
              icon: const Icon(Icons.refresh),
            ),
          ],
          body: controller.state == WorkerBookingState.loading &&
                  controller.bookings.isEmpty
              ? const Center(child: CircularProgressIndicator())
              : controller.state == WorkerBookingState.error &&
                      controller.bookings.isEmpty
                  ? Center(
                      child: Column(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          Text(controller.errorMessage ?? 'Error'),
                          const SizedBox(height: 12),
                          FilledButton(
                            onPressed: controller.load,
                            child: const Text('Dobara Koshish Karein'),
                          ),
                        ],
                      ),
                    )
                  : ListView(
                      children: [
                        if (controller.errorMessage != null)
                          Padding(
                            padding: const EdgeInsets.only(bottom: 12),
                            child: Text(
                              controller.errorMessage!,
                              style: const TextStyle(color: Colors.red),
                            ),
                          ),
                        _section(
                          'Nayi Bookings',
                          controller.pendingBookings,
                          emptyText: 'Koi nayi booking nahi.',
                          actions: (booking) => [
                            _actionButton(
                              'Qubool Karen',
                              () => _run(controller.accept, booking),
                            ),
                            _actionButton(
                              'Mana Karen',
                              () => _run(controller.decline, booking),
                              outlined: true,
                            ),
                          ],
                        ),
                        _section(
                          'Jari Kaam',
                          [
                            ...controller.acceptedBookings,
                            ...controller.inProgressBookings,
                          ],
                          emptyText: 'Filhal koi jari kaam nahi.',
                          actions: (booking) => booking['status'] == 'Accepted'
                              ? [
                                  _actionButton(
                                    'Kaam Shuru Karen',
                                    () => _run(controller.start, booking),
                                  ),
                                ]
                              : [
                                  _actionButton(
                                    'Kaam Mukammal Karen',
                                    () => _run(controller.complete, booking),
                                  ),
                                ],
                        ),
                        _section(
                          'Pichla Record',
                          controller.historyBookings,
                          emptyText: 'Abhi koi purani booking nahi.',
                          actions: (_) => const [],
                        ),
                      ],
                    ),
        );
      },
    );
  }

  Widget _section(
    String title,
    List<Map<String, Object?>> bookings, {
    required String emptyText,
    required List<Widget> Function(Map<String, Object?>) actions,
  }) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 20),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            title,
            style: const TextStyle(
              color: AppTheme.navy,
              fontSize: 19,
              fontWeight: FontWeight.w800,
            ),
          ),
          const SizedBox(height: 10),
          if (bookings.isEmpty)
            Padding(
              padding: const EdgeInsets.symmetric(vertical: 8),
              child: Text(emptyText,
                  style: const TextStyle(color: AppTheme.muted)),
            )
          else
            for (final booking in bookings)
              Card(
                child: Padding(
                  padding: const EdgeInsets.all(14),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        _title(booking),
                        style: const TextStyle(
                          color: AppTheme.navy,
                          fontWeight: FontWeight.w700,
                        ),
                      ),
                      const SizedBox(height: 5),
                      Text(
                        'Booking #${_bookingId(booking)}  •  ${booking['status'] ?? ''}',
                        style: const TextStyle(
                            color: AppTheme.muted, fontSize: 12),
                      ),
                      if ((booking['area_name']?.toString() ?? '').isNotEmpty)
                        Text(
                          booking['area_name'].toString(),
                          style: const TextStyle(color: AppTheme.muted),
                        ),
                      if ((booking['job_description']?.toString() ?? '')
                          .isNotEmpty)
                        Padding(
                          padding: const EdgeInsets.only(top: 7),
                          child: Text(booking['job_description'].toString()),
                        ),
                      if (actions(booking).isNotEmpty) ...[
                        const SizedBox(height: 12),
                        Wrap(
                          spacing: 8,
                          runSpacing: 8,
                          children: actions(booking),
                        ),
                      ],
                    ],
                  ),
                ),
              ),
        ],
      ),
    );
  }

  Widget _actionButton(
    String label,
    VoidCallback onPressed, {
    bool outlined = false,
  }) {
    if (outlined) {
      return OutlinedButton(onPressed: onPressed, child: Text(label));
    }
    return FilledButton(onPressed: onPressed, child: Text(label));
  }
}
