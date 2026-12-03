/// A service area returned by the backend's `areas.list` action.
class ServiceArea {
  const ServiceArea({
    required this.areaId,
    required this.areaName,
    required this.latitude,
    required this.longitude,
    required this.isActive,
  });

  final String areaId;
  final String areaName;
  final double latitude;
  final double longitude;
  final bool isActive;

  factory ServiceArea.fromJson(Map<String, Object?> json) {
    return ServiceArea(
      areaId: _requiredString(json, 'area_id'),
      areaName: _requiredString(json, 'area_name'),
      latitude: _number(json['latitude']),
      longitude: _number(json['longitude']),
      isActive: _bool(json['is_active']),
    );
  }
}

/// A job category returned by the backend's `categories.list` action.
class ServiceCategory {
  const ServiceCategory({
    required this.categoryId,
    required this.categoryName,
    required this.isActive,
  });

  final String categoryId;
  final String categoryName;
  final bool isActive;

  factory ServiceCategory.fromJson(Map<String, Object?> json) {
    return ServiceCategory(
      categoryId: _requiredString(json, 'category_id'),
      categoryName: _requiredString(json, 'category_name'),
      isActive: _bool(json['is_active']),
    );
  }
}

String _requiredString(Map<String, Object?> json, String key) {
  final value = json[key];
  if (value is! String || value.trim().isEmpty) {
    throw FormatException('Missing or invalid $key.');
  }
  return value;
}

double _number(Object? value) {
  if (value is num) return value.toDouble();
  if (value is String) return double.tryParse(value) ?? 0;
  return 0;
}

bool _bool(Object? value) {
  return value == true || value == 1 || value == '1';
}

/// Fallback labels used only when the category endpoint cannot be loaded.
const List<ServiceCategory> fallbackCategories = [
  ServiceCategory(categoryId: 'electrician', categoryName: 'Electrician', isActive: true),
  ServiceCategory(categoryId: 'plumber', categoryName: 'Plumber', isActive: true),
  ServiceCategory(categoryId: 'ac_technician', categoryName: 'AC Technician', isActive: true),
  ServiceCategory(categoryId: 'motor_mechanic', categoryName: 'Motor Mechanic', isActive: true),
  ServiceCategory(categoryId: 'carpenter', categoryName: 'Carpenter', isActive: true),
  ServiceCategory(categoryId: 'painter', categoryName: 'Painter', isActive: true),
  ServiceCategory(categoryId: 'general_technician', categoryName: 'General Technician', isActive: true),
];
