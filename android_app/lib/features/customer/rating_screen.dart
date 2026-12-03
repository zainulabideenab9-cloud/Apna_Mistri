import 'package:flutter/material.dart';

import '../../core/network/api_client.dart';
import '../../shared/theme/app_theme.dart';
import '../../shared/widgets/app_scaffold.dart';

/// Small testable form controller for one customer rating.
class RatingFormController {
  RatingFormController({
    required ApiClient apiClient,
    required this.bookingId,
  }) : _apiClient = apiClient;

  final ApiClient _apiClient;
  final int bookingId;
  int rating = 0;
  String review = '';
  bool submitting = false;
  String? errorMessage;

  bool get isValid => rating >= 1 && rating <= 5;

  Future<bool> submit() async {
    if (!isValid) {
      errorMessage = 'Rating ke liye 1 se 5 stars select karein.';
      return false;
    }
    submitting = true;
    errorMessage = null;
    try {
      await _apiClient.createRating({
        'booking_id': bookingId,
        'rating': rating,
        if (review.trim().isNotEmpty) 'review': review.trim(),
      });
      return true;
    } on ApiException catch (error) {
      errorMessage = error.message;
      return false;
    } catch (_) {
      errorMessage = 'Rating submit nahi ho saki.';
      return false;
    } finally {
      submitting = false;
    }
  }
}

/// Five-star rating form shown after a booking is completed.
class RatingScreen extends StatefulWidget {
  const RatingScreen({
    required this.apiClient,
    required this.bookingId,
    super.key,
  });

  final ApiClient apiClient;
  final int bookingId;

  @override
  State<RatingScreen> createState() => _RatingScreenState();
}

class _RatingScreenState extends State<RatingScreen> {
  late final RatingFormController _form;
  final _reviewController = TextEditingController();

  @override
  void initState() {
    super.initState();
    _form = RatingFormController(
      apiClient: widget.apiClient,
      bookingId: widget.bookingId,
    );
  }

  @override
  void dispose() {
    _reviewController.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    _form.review = _reviewController.text;
    final success = await _form.submit();
    if (!mounted) return;
    setState(() {});
    if (success) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Shukriya! Aapki rating submit ho gayi.')),
      );
      Navigator.of(context).pop(true);
    }
  }

  @override
  Widget build(BuildContext context) {
    return AppScaffold(
      title: 'Rate Karen',
      body: ListView(
        children: [
          const SizedBox(height: 20),
          const Text(
            'Aapka tajurba kaisa raha?',
            textAlign: TextAlign.center,
            style: TextStyle(
              color: AppTheme.navy,
              fontSize: 21,
              fontWeight: FontWeight.w800,
            ),
          ),
          const SizedBox(height: 20),
          Row(
            mainAxisAlignment: MainAxisAlignment.center,
            children: List.generate(
              5,
              (index) => IconButton(
                key: Key('rating_star_${index + 1}'),
                tooltip: '${index + 1} stars',
                onPressed: () => setState(() => _form.rating = index + 1),
                iconSize: 40,
                color: index < _form.rating ? Colors.amber : AppTheme.muted,
                icon: Icon(
                  index < _form.rating ? Icons.star : Icons.star_border,
                ),
              ),
            ),
          ),
          Text(
            _form.rating == 0 ? 'Stars select karein' : '${_form.rating} / 5',
            textAlign: TextAlign.center,
            style: const TextStyle(color: AppTheme.muted),
          ),
          const SizedBox(height: 20),
          TextField(
            controller: _reviewController,
            maxLength: 1000,
            maxLines: 4,
            decoration: const InputDecoration(
              labelText: 'Review (optional)',
              hintText: 'Apna feedback likhein',
            ),
          ),
          if (_form.errorMessage != null)
            Padding(
              padding: const EdgeInsets.only(bottom: 12),
              child: Text(
                _form.errorMessage!,
                style: const TextStyle(color: Colors.red),
              ),
            ),
          FilledButton(
            key: const Key('submit_rating_button'),
            onPressed: _form.submitting ? null : _submit,
            child: const Text('Rating Submit Karen'),
          ),
        ],
      ),
    );
  }
}
