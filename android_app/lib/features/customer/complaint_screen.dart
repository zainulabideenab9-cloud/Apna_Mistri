import 'package:flutter/material.dart';

import '../../core/network/api_client.dart';
import '../../shared/theme/app_theme.dart';
import '../../shared/widgets/app_scaffold.dart';

/// Testable complaint form and list controller for the signed-in customer.
class ComplaintFormController {
  ComplaintFormController({
    required ApiClient apiClient,
    required this.bookingId,
  }) : _apiClient = apiClient;

  final ApiClient _apiClient;
  final int bookingId;
  String description = '';
  String? errorMessage;
  bool submitting = false;

  bool get isValid => description.trim().isNotEmpty;

  Future<bool> submit() async {
    if (!isValid) {
      errorMessage = 'Complaint ki tafseel likhna zaroori hai.';
      return false;
    }
    submitting = true;
    errorMessage = null;
    try {
      await _apiClient.createComplaint({
        'booking_id': bookingId,
        'description': description.trim(),
      });
      return true;
    } on ApiException catch (error) {
      errorMessage = error.message;
      return false;
    } catch (_) {
      errorMessage = 'Complaint submit nahi ho saki.';
      return false;
    } finally {
      submitting = false;
    }
  }

  Future<List<Map<String, Object?>>> loadMyComplaints() async {
    try {
      final response = await _apiClient.listCustomerComplaints();
      final raw = response is Map ? response['complaints'] : response;
      if (raw is! List) return [];
      return raw.whereType<Map>().map(_asMap).toList();
    } catch (_) {
      return [];
    }
  }

  static Map<String, Object?> _asMap(Map item) => item.map<String, Object?>(
        (key, value) => MapEntry(key.toString(), value),
      );
}

/// Complaint entry and the customer's own complaint status list.
class ComplaintScreen extends StatefulWidget {
  const ComplaintScreen({
    required this.apiClient,
    required this.bookingId,
    super.key,
  });

  final ApiClient apiClient;
  final int bookingId;

  @override
  State<ComplaintScreen> createState() => _ComplaintScreenState();
}

class _ComplaintScreenState extends State<ComplaintScreen> {
  late final ComplaintFormController _form;
  final _descriptionController = TextEditingController();
  late Future<List<Map<String, Object?>>> _complaints;

  @override
  void initState() {
    super.initState();
    _form = ComplaintFormController(
      apiClient: widget.apiClient,
      bookingId: widget.bookingId,
    );
    _complaints = _form.loadMyComplaints();
  }

  @override
  void dispose() {
    _descriptionController.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    _form.description = _descriptionController.text;
    final success = await _form.submit();
    if (!mounted) return;
    setState(() {
      if (success) {
        _descriptionController.clear();
        _form.description = '';
        _complaints = _form.loadMyComplaints();
      }
    });
    if (success) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Aapki complaint submit ho gayi.')),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    return AppScaffold(
      title: 'Complaint Karen',
      body: ListView(
        children: [
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text(
                    'Maslay ki tafseel',
                    style: TextStyle(
                      color: AppTheme.navy,
                      fontWeight: FontWeight.w800,
                    ),
                  ),
                  const SizedBox(height: 10),
                  TextField(
                    key: const Key('complaint_description_field'),
                    controller: _descriptionController,
                    maxLength: 2000,
                    maxLines: 5,
                    onChanged: (value) => _form.description = value,
                    decoration: const InputDecoration(
                      hintText: 'Apni complaint ki tafseel likhein',
                      alignLabelWithHint: true,
                    ),
                  ),
                  if (_form.errorMessage != null)
                    Padding(
                      padding: const EdgeInsets.only(bottom: 10),
                      child: Text(
                        _form.errorMessage!,
                        style: const TextStyle(color: Colors.red),
                      ),
                    ),
                  FilledButton(
                    key: const Key('submit_complaint_button'),
                    onPressed: _form.submitting ? null : _submit,
                    child: const Text('Complaint Submit Karen'),
                  ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 20),
          const Text(
            'Meri Complaints',
            style: TextStyle(
              color: AppTheme.navy,
              fontSize: 19,
              fontWeight: FontWeight.w800,
            ),
          ),
          const SizedBox(height: 10),
          FutureBuilder<List<Map<String, Object?>>>(
            future: _complaints,
            builder: (context, snapshot) {
              if (snapshot.connectionState == ConnectionState.waiting) {
                return const Center(child: CircularProgressIndicator());
              }
              final complaints = snapshot.data ?? [];
              if (complaints.isEmpty) {
                return const Text(
                  'Abhi koi complaint record nahi hai.',
                  style: TextStyle(color: AppTheme.muted),
                );
              }
              return Column(
                children: [
                  for (final complaint in complaints)
                    Card(
                      child: ListTile(
                        title: Text(
                          'Complaint #${complaint['complaint_id'] ?? ''}',
                        ),
                        subtitle: Text(
                          complaint['description']?.toString() ?? '',
                          maxLines: 2,
                          overflow: TextOverflow.ellipsis,
                        ),
                        trailing: Chip(
                          label: Text(
                            complaint['status']?.toString() ?? 'Open',
                          ),
                        ),
                      ),
                    ),
                ],
              );
            },
          ),
        ],
      ),
    );
  }
}
