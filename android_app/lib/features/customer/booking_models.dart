/// Customer-safe worker search result.
class WorkerResult {
  const WorkerResult({
    required this.workerUserId,
    required this.name,
    required this.categoryId,
    required this.categoryName,
    required this.areaId,
    required this.areaName,
    required this.distanceKm,
    required this.matchTier,
    required this.trustScore,
    required this.availability,
    this.averageRating,
    required this.completedJobs,
  });

  final int workerUserId;
  final String name;
  final String categoryId;
  final String categoryName;
  final String areaId;
  final String areaName;
  final double distanceKm;
  final int matchTier;
  final double trustScore;
  final String availability;
  final double? averageRating;
  final int completedJobs;

  factory WorkerResult.fromJson(Map<String, Object?> json) {
    return WorkerResult(
      workerUserId: _intValue(json['worker_user_id']),
      name: _stringValue(json['name'], fallback: 'Worker'),
      categoryId: _stringValue(json['category_id']),
      categoryName: _stringValue(json['category_name']),
      areaId: _stringValue(json['area_id']),
      areaName: _stringValue(json['area_name']),
      distanceKm: _doubleValue(json['distance_km']),
      matchTier: _intValue(json['match_tier']),
      trustScore: _doubleValue(json['trust_score']),
      availability: _stringValue(json['availability'], fallback: 'Available'),
      averageRating: json['average_rating'] == null
          ? null
          : _doubleValue(json['average_rating']),
      completedJobs: _intValue(json['completed_jobs']),
    );
  }
}

/// PKR fair-price estimate. This is an estimate, not a fixed quotation.
class PriceEstimate {
  const PriceEstimate({
    required this.categoryId,
    required this.categoryName,
    required this.areaId,
    required this.areaName,
    required this.minimumPkr,
    required this.maximumPkr,
    this.currency = 'PKR',
    this.isEstimate = true,
  });

  final String categoryId;
  final String categoryName;
  final String areaId;
  final String areaName;
  final int minimumPkr;
  final int maximumPkr;
  final String currency;
  final bool isEstimate;

  factory PriceEstimate.fromJson(Map<String, Object?> json) {
    return PriceEstimate(
      categoryId: _stringValue(json['category_id']),
      categoryName: _stringValue(json['category_name']),
      areaId: _stringValue(json['area_id']),
      areaName: _stringValue(json['area_name']),
      minimumPkr: _intValue(json['estimated_min_pkr']),
      maximumPkr: _intValue(json['estimated_max_pkr']),
      currency: _stringValue(json['currency'], fallback: 'PKR'),
      isEstimate: json['is_estimate'] != false,
    );
  }

  String get displayRange => '$currency ${_format(minimumPkr)} - ${_format(maximumPkr)}';
}

/// Booking response model. Unknown or absent optional response fields are safe.
class CustomerBooking {
  const CustomerBooking({
    required this.bookingId,
    required this.status,
    this.workerUserId,
    this.workerName = 'Worker',
    this.categoryName = '',
    this.areaName = '',
    this.categoryId = '',
    this.areaId = '',
    this.jobDescription = '',
    this.estimatedMinPkr,
    this.estimatedMaxPkr,
    this.createdAt,
    this.updatedAt,
  });

  final int bookingId;
  final String status;
  final int? workerUserId;
  final String workerName;
  final String categoryName;
  final String areaName;
  final String categoryId;
  final String areaId;
  final String jobDescription;
  final int? estimatedMinPkr;
  final int? estimatedMaxPkr;
  final String? createdAt;
  final String? updatedAt;

  factory CustomerBooking.fromJson(Map<String, Object?> json) {
    return CustomerBooking(
      bookingId: _intValue(json['booking_id']),
      status: _stringValue(json['status'], fallback: 'Pending'),
      workerUserId: json['worker_user_id'] == null
          ? null
          : _intValue(json['worker_user_id']),
      workerName: _stringValue(json['worker_name'], fallback: 'Worker'),
      categoryName: _stringValue(json['category_name']),
      areaName: _stringValue(json['area_name']),
      categoryId: _stringValue(json['category_id']),
      areaId: _stringValue(json['area_id']),
      jobDescription: _stringValue(json['job_description']),
      estimatedMinPkr: json['estimated_min_pkr'] == null
          ? null
          : _intValue(json['estimated_min_pkr']),
      estimatedMaxPkr: json['estimated_max_pkr'] == null
          ? null
          : _intValue(json['estimated_max_pkr']),
      createdAt: json['created_at']?.toString(),
      updatedAt: json['updated_at']?.toString(),
    );
  }

  String get estimateRange {
    if (estimatedMinPkr == null || estimatedMaxPkr == null) {
      return 'Price estimate abhi available nahi';
    }
    return 'PKR ${_format(estimatedMinPkr!)} - ${_format(estimatedMaxPkr!)}';
  }
}

String _stringValue(Object? value, {String fallback = ''}) {
  return value is String ? value : fallback;
}

int _intValue(Object? value) {
  if (value is int) return value;
  if (value is num) return value.toInt();
  return int.tryParse(value?.toString() ?? '') ?? 0;
}

double _doubleValue(Object? value) {
  if (value is num) return value.toDouble();
  return double.tryParse(value?.toString() ?? '') ?? 0;
}

String _format(int value) {
  final digits = value.toString();
  final output = StringBuffer();
  for (var i = 0; i < digits.length; i++) {
    output.write(digits[i]);
    final remaining = digits.length - i - 1;
    if (remaining > 0 && remaining % 3 == 0) output.write(',');
  }
  return output.toString();
}
