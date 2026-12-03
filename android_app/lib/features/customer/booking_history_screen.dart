import 'package:flutter/material.dart';

import '../../core/network/api_client.dart';
import '../../shared/theme/app_theme.dart';
import '../../shared/widgets/app_scaffold.dart';
import 'booking_controller.dart';
import 'booking_models.dart';
import 'booking_status_screen.dart';

/// Newest-first customer booking history with status chips.
class BookingHistoryScreen extends StatefulWidget {
  const BookingHistoryScreen({
    required this.apiClient,
    super.key,
  });

  final ApiClient apiClient;

  @override
  State<BookingHistoryScreen> createState() => _BookingHistoryScreenState();
}

class _BookingHistoryScreenState extends State<BookingHistoryScreen> {
  late Future<List<CustomerBooking>> _bookings;

  @override
  void initState() {
    super.initState();
    _bookings = _loadBookings();
  }

  Future<List<CustomerBooking>> _loadBookings() async {
    final response = await widget.apiClient.listCustomerBookings();
    final raw = response is Map ? response['bookings'] : response;
    if (raw is! List) {
      throw const FormatException('Invalid customer bookings response.');
    }
    final bookings = raw
        .whereType<Map>()
        .map((item) => CustomerBooking.fromJson(
              item.map<String, Object?>(
                (key, value) => MapEntry(key.toString(), value),
              ),
            ))
        .toList();
    bookings.sort((a, b) => _dateValue(b.createdAt)
        .compareTo(_dateValue(a.createdAt)));
    return bookings;
  }

  DateTime _dateValue(String? value) =>
      DateTime.tryParse(value ?? '') ?? DateTime(1970);

  Future<void> _refresh() async {
    setState(() => _bookings = _loadBookings());
  }

  Future<void> _openBooking(CustomerBooking booking) async {
    final controller = BookingController(
      apiClient: widget.apiClient,
      categoryId: booking.categoryId,
      areaId: booking.areaId,
    );
    await Navigator.of(context).push(
      MaterialPageRoute(
        builder: (_) => BookingStatusScreen(
          controller: controller,
          booking: booking,
          apiClient: widget.apiClient,
        ),
      ),
    );
    controller.dispose();
    if (mounted) await _refresh();
  }

  @override
  Widget build(BuildContext context) {
    return AppScaffold(
      title: 'Meri Bookings',
      actions: [
        IconButton(
          tooltip: 'Refresh history',
          onPressed: _refresh,
          icon: const Icon(Icons.refresh),
        ),
      ],
      body: FutureBuilder<List<CustomerBooking>>(
        future: _bookings,
        builder: (context, snapshot) {
          if (snapshot.connectionState == ConnectionState.waiting) {
            return const Center(child: CircularProgressIndicator());
          }
          if (snapshot.hasError) {
            return Center(
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  Text(snapshot.error.toString(), textAlign: TextAlign.center),
                  const SizedBox(height: 12),
                  FilledButton(
                    onPressed: _refresh,
                    child: const Text('Dobara Koshish Karein'),
                  ),
                ],
              ),
            );
          }
          final bookings = snapshot.data ?? [];
          if (bookings.isEmpty) {
            return const Center(
              child: Text(
                'Abhi koi booking nahi hai.',
                style: TextStyle(color: AppTheme.muted),
              ),
            );
          }
          return ListView.separated(
            itemCount: bookings.length,
            separatorBuilder: (_, __) => const SizedBox(height: 9),
            itemBuilder: (context, index) {
              final booking = bookings[index];
              return Card(
                child: ListTile(
                  key: Key('history_booking_${booking.bookingId}'),
                  title: Text(
                    booking.workerName,
                    style: const TextStyle(
                      color: AppTheme.navy,
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                  subtitle: Text(
                    [
                      if (booking.categoryName.isNotEmpty)
                        booking.categoryName,
                      if (booking.areaName.isNotEmpty) booking.areaName,
                      'Booking #${booking.bookingId}',
                    ].join(' • '),
                  ),
                  trailing: Chip(
                    label: Text(booking.status),
                    backgroundColor: _statusColor(booking.status),
                  ),
                  onTap: () => _openBooking(booking),
                ),
              );
            },
          );
        },
      ),
    );
  }
}

Color _statusColor(String status) {
  switch (status) {
    case 'Completed':
      return AppTheme.green.withOpacity(0.14);
    case 'Cancelled':
    case 'Declined':
      return Colors.red.withOpacity(0.10);
    case 'InProgress':
      return Colors.orange.withOpacity(0.15);
    default:
      return AppTheme.teal.withOpacity(0.12);
  }
}
