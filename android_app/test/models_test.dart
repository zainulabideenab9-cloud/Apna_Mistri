import 'package:apna_mistri/features/customer/models.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  group('ServiceArea', () {
    test('parses area JSON returned by areas.list', () {
      final area = ServiceArea.fromJson({
        'area_id': 'gulberg',
        'area_name': 'Gulberg',
        'latitude': 31.5120,
        'longitude': 74.3430,
        'is_active': 1,
      });

      expect(area.areaId, 'gulberg');
      expect(area.areaName, 'Gulberg');
      expect(area.latitude, 31.5120);
      expect(area.longitude, 74.3430);
      expect(area.isActive, isTrue);
    });
  });

  group('ServiceCategory', () {
    test('parses category JSON returned by categories.list', () {
      final category = ServiceCategory.fromJson({
        'category_id': 'ac_technician',
        'category_name': 'AC Technician',
        'is_active': true,
      });

      expect(category.categoryId, 'ac_technician');
      expect(category.categoryName, 'AC Technician');
      expect(category.isActive, isTrue);
    });

    test('fallback contains the seven agreed category IDs', () {
      expect(
        fallbackCategories.map((category) => category.categoryId).toList(),
        [
          'electrician',
          'plumber',
          'ac_technician',
          'motor_mechanic',
          'carpenter',
          'painter',
          'general_technician',
        ],
      );
    });
  });
}
