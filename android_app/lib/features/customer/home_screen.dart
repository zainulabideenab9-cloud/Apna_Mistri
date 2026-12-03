import 'package:flutter/material.dart';

import '../../core/network/api_client.dart';
import '../../shared/theme/app_theme.dart';
import '../../shared/widgets/app_scaffold.dart';
import '../auth/auth_controller.dart';
import 'area_selection_screen.dart';
import 'booking_controller.dart';
import 'models.dart';
import 'worker_results_screen.dart';

/// Customer home. A category opens worker search after area selection.
class HomeScreen extends StatefulWidget {
  const HomeScreen({
    required this.controller,
    required this.apiClient,
    this.onSignOut,
    super.key,
  });

  final AuthController controller;
  final ApiClient apiClient;
  final VoidCallback? onSignOut;

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  List<ServiceCategory> _categories = fallbackCategories;
  bool _loading = true;
  String? _categoryError;

  @override
  void initState() {
    super.initState();
    _loadCategories();
  }

  Future<void> _loadCategories() async {
    setState(() {
      _loading = true;
      _categoryError = null;
    });
    try {
      final result = await widget.apiClient.listCategories();
      if (result is! List) {
        throw const FormatException('Invalid categories response.');
      }
      final categories = result
          .whereType<Map>()
          .map((item) => ServiceCategory.fromJson(
                item.map<String, Object?>(
                  (key, value) => MapEntry(key.toString(), value),
                ),
              ))
          .where((category) => category.isActive)
          .toList();
      if (!mounted) return;
      setState(() {
        _categories = categories.isEmpty ? fallbackCategories : categories;
        _loading = false;
      });
    } on ApiException catch (error) {
      if (!mounted) return;
      setState(() {
        _categories = fallbackCategories;
        _categoryError = error.message;
        _loading = false;
      });
    } catch (_) {
      if (!mounted) return;
      setState(() {
        _categories = fallbackCategories;
        _categoryError = 'Categories could not be loaded. Showing available services.';
        _loading = false;
      });
    }
  }

  Future<void> _openAreaPicker() async {
    await Navigator.of(context).push<ServiceArea>(
      MaterialPageRoute(
        builder: (_) => AreaSelectionScreen(
          apiClient: widget.apiClient,
          controller: widget.controller,
        ),
      ),
    );
  }

  Future<void> _openCategory(ServiceCategory category) async {
    if (widget.controller.selectedAreaId == null) {
      await _openAreaPicker();
    }
    if (!mounted) return;
    final areaId = widget.controller.selectedAreaId;
    if (areaId == null || areaId.isEmpty) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Pehle apna area select karein.')),
      );
      return;
    }

    final bookingController = BookingController(
      apiClient: widget.apiClient,
      categoryId: category.categoryId,
      areaId: areaId,
    );
    await Navigator.of(context).push(
      MaterialPageRoute(
        builder: (_) => WorkerResultsScreen(
          controller: bookingController,
          categoryId: category.categoryId,
          categoryName: category.categoryName,
        ),
      ),
    );
    bookingController.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return AnimatedBuilder(
      animation: widget.controller,
      builder: (context, _) {
        final name = widget.controller.customerName ?? 'Customer';
        final areaName = widget.controller.selectedAreaName;
        return AppScaffold(
          title: 'Apna Mistri',
          actions: [
            if (widget.onSignOut != null)
              IconButton(
                tooltip: 'Sign out',
                onPressed: widget.onSignOut,
                icon: const Icon(Icons.logout),
              ),
          ],
          body: SingleChildScrollView(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
              ClipRRect(
                borderRadius: BorderRadius.circular(24),
                child: SizedBox(
                  height: 172,
                  width: double.infinity,
                  child: Image.asset(
                    'assets/images/customer-flow.png',
                    fit: BoxFit.cover,
                    errorBuilder: (context, error, stackTrace) => Container(
                      decoration: const BoxDecoration(
                        gradient: LinearGradient(
                          colors: [AppTheme.navy, AppTheme.teal],
                          begin: Alignment.topLeft,
                          end: Alignment.bottomRight,
                        ),
                      ),
                      alignment: Alignment.center,
                      child: const Text(
                        'Apna Mistri',
                        style: TextStyle(
                          color: Colors.white,
                          fontSize: 25,
                          fontWeight: FontWeight.w800,
                        ),
                      ),
                    ),
                  ),
                ),
              ),
              const SizedBox(height: 16),
              Container(
                padding: const EdgeInsets.all(22),
                decoration: BoxDecoration(
                  gradient: const LinearGradient(
                    colors: [AppTheme.navy, AppTheme.teal],
                    begin: Alignment.topLeft,
                    end: Alignment.bottomRight,
                  ),
                  borderRadius: BorderRadius.circular(26),
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      'Assalam-o-Alaikum, $name',
                      key: const Key('customer_greeting'),
                      style: const TextStyle(
                        color: Colors.white,
                        fontSize: 22,
                        fontWeight: FontWeight.w800,
                      ),
                    ),
                    const SizedBox(height: 8),
                    const Text(
                      'Ghar ke kaam, ab asaan.',
                      style: TextStyle(color: Colors.white70, height: 1.4),
                    ),
                  ],
                ),
              ),
              const SizedBox(height: 18),
              Align(
                alignment: Alignment.centerLeft,
                child: ActionChip(
                  key: const Key('selected_area_chip'),
                  avatar: const Icon(Icons.location_on, color: AppTheme.teal),
                  label: Text(areaName ?? 'Select your area'),
                  onPressed: _openAreaPicker,
                ),
              ),
              if (areaName == null) ...[
                const SizedBox(height: 4),
                const Text(
                  'Service workers dekhne se pehle apna area select karein.',
                  key: Key('area_prompt'),
                  style: TextStyle(color: AppTheme.muted),
                ),
              ],
              const SizedBox(height: 18),
              const TextField(
                enabled: false,
                decoration: InputDecoration(
                  hintText: 'Search for a service (coming soon)',
                  prefixIcon: Icon(Icons.search),
                ),
              ),
              const SizedBox(height: 24),
              Row(
                children: [
                  const Expanded(
                    child: Text(
                      'Services',
                      style: TextStyle(
                        color: AppTheme.navy,
                        fontSize: 20,
                        fontWeight: FontWeight.w800,
                      ),
                    ),
                  ),
                  if (!_loading)
                    IconButton(
                      tooltip: 'Retry categories',
                      onPressed: _loadCategories,
                      icon: const Icon(Icons.refresh),
                    ),
                ],
              ),
              const SizedBox(height: 12),
              ClipRRect(
                borderRadius: BorderRadius.circular(24),
                child: SizedBox(
                  width: double.infinity,
                  height: 156,
                  child: Image.asset(
                    'assets/images/3d-asset-sheet.png',
                    fit: BoxFit.cover,
                    errorBuilder: (context, error, stackTrace) => Container(
                      decoration: const BoxDecoration(
                        gradient: LinearGradient(
                          colors: [AppTheme.navy, AppTheme.teal],
                          begin: Alignment.topLeft,
                          end: Alignment.bottomRight,
                        ),
                      ),
                      alignment: Alignment.center,
                      child: const Text(
                        'Apna Mistri',
                        style: TextStyle(
                          color: Colors.white,
                          fontSize: 24,
                          fontWeight: FontWeight.w800,
                        ),
                      ),
                    ),
                  ),
                ),
              ),
              const SizedBox(height: 14),
              if (_loading)
                const Padding(
                  padding: EdgeInsets.all(22),
                  child: Center(child: CircularProgressIndicator()),
                )
              else ...[
                if (_categoryError != null)
                  Padding(
                    padding: const EdgeInsets.only(bottom: 10),
                    child: Text(
                      '$_categoryError  Retry to refresh.',
                      style: const TextStyle(color: AppTheme.muted),
                    ),
                  ),
                GridView.builder(
                  key: const Key('category_grid'),
                  shrinkWrap: true,
                  physics: const NeverScrollableScrollPhysics(),
                  itemCount: _categories.length,
                  gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
                    crossAxisCount: 2,
                    crossAxisSpacing: 12,
                    mainAxisSpacing: 12,
                    childAspectRatio: 1.45,
                  ),
                  itemBuilder: (context, index) {
                    final category = _categories[index];
                    return Card(
                      color: Colors.white.withValues(alpha: 0.88),
                      elevation: 5,
                      shadowColor: AppTheme.navy.withValues(alpha: 0.10),
                      shape: RoundedRectangleBorder(
                        borderRadius: BorderRadius.circular(22),
                        side: BorderSide(
                          color: AppTheme.teal.withValues(alpha: 0.12),
                        ),
                      ),
                      clipBehavior: Clip.antiAlias,
                      child: InkWell(
                        key: Key('category_${category.categoryId}'),
                        borderRadius: BorderRadius.circular(22),
                        onTap: () => _openCategory(category),
                        child: Padding(
                          padding: const EdgeInsets.all(14),
                          child: Column(
                            mainAxisAlignment: MainAxisAlignment.center,
                            children: [
                              Container(
                                width: 58,
                                height: 58,
                                decoration: BoxDecoration(
                                  gradient: LinearGradient(
                                    colors: [
                                      AppTheme.teal.withValues(alpha: 0.16),
                                      AppTheme.green.withValues(alpha: 0.10),
                                    ],
                                    begin: Alignment.topLeft,
                                    end: Alignment.bottomRight,
                                  ),
                                  borderRadius: BorderRadius.circular(19),
                                ),
                                child: Icon(
                                  _categoryIcon(category.categoryId),
                                  color: AppTheme.teal,
                                  size: 31,
                                ),
                              ),
                              const SizedBox(height: 9),
                              Text(
                                category.categoryName,
                                textAlign: TextAlign.center,
                                style: const TextStyle(
                                  color: AppTheme.navy,
                                  fontWeight: FontWeight.w700,
                                ),
                              ),
                            ],
                          ),
                        ),
                      ),
                    );
                  },
                ),
              ],
              const SizedBox(height: 22),
              Card(
                child: Padding(
                  padding: const EdgeInsets.all(18),
                  child: Row(
                    children: [
                      const Icon(Icons.verified_user,
                          color: AppTheme.teal, size: 30),
                      const SizedBox(width: 12),
                      Expanded(
                        child: Text(
                          'Trust score aur fair-price range ke saath behtar faisla karein.',
                          style: TextStyle(
                            color: AppTheme.navy.withOpacity(0.85),
                            height: 1.4,
                          ),
                        ),
                      ),
                    ],
                  ),
                ),
              ),
              ],
            ),
          ),
        );
      },
    );
  }
}

IconData _categoryIcon(String categoryId) {
  switch (categoryId) {
    case 'electrician':
      return Icons.electrical_services;
    case 'plumber':
      return Icons.plumbing;
    case 'ac_technician':
      return Icons.ac_unit;
    case 'motor_mechanic':
      return Icons.car_repair;
    case 'carpenter':
      return Icons.handyman;
    case 'painter':
      return Icons.format_paint;
    default:
      return Icons.home_repair_service;
  }
}
