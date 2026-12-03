import 'package:flutter/material.dart';

import '../../core/network/api_client.dart';
import '../../shared/theme/app_theme.dart';
import '../../shared/widgets/app_scaffold.dart';
import '../auth/auth_controller.dart';
import 'models.dart';

/// Searchable area picker backed by the `areas.list` endpoint.
class AreaSelectionScreen extends StatefulWidget {
  const AreaSelectionScreen({
    required this.apiClient,
    required this.controller,
    super.key,
  });

  final ApiClient apiClient;
  final AuthController controller;

  @override
  State<AreaSelectionScreen> createState() => _AreaSelectionScreenState();
}

class _AreaSelectionScreenState extends State<AreaSelectionScreen> {
  final _searchController = TextEditingController();
  List<ServiceArea> _areas = [];
  bool _loading = true;
  String? _error;

  @override
  void initState() {
    super.initState();
    _loadAreas();
  }

  @override
  void dispose() {
    _searchController.dispose();
    super.dispose();
  }

  Future<void> _loadAreas() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final result = await widget.apiClient.listAreas();
      if (result is! List) throw const FormatException('Invalid areas response.');
      final parsed = result
          .whereType<Map>()
          .map((item) => ServiceArea.fromJson(
                item.map<String, Object?>(
                  (key, value) => MapEntry(key.toString(), value),
                ),
              ))
          .where((area) => area.isActive)
          .toList();
      if (!mounted) return;
      setState(() {
        _areas = parsed;
        _loading = false;
      });
    } on ApiException catch (error) {
      if (!mounted) return;
      setState(() {
        _error = error.message;
        _loading = false;
      });
    } catch (_) {
      if (!mounted) return;
      setState(() {
        _error = 'Unable to load areas. Please try again.';
        _loading = false;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final query = _searchController.text.trim().toLowerCase();
    final visibleAreas = _areas
        .where((area) => area.areaName.toLowerCase().contains(query))
        .toList();

    return AppScaffold(
      title: 'Select Your Area',
      body: Column(
        children: [
          TextField(
            controller: _searchController,
            onChanged: (_) => setState(() {}),
            decoration: const InputDecoration(
              hintText: 'Search Lahore areas',
              prefixIcon: Icon(Icons.search),
            ),
          ),
          const SizedBox(height: 14),
          Expanded(
            child: _loading
                ? const Center(child: CircularProgressIndicator())
                : _error != null
                    ? Center(
                        child: Column(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            Text(_error!, textAlign: TextAlign.center),
                            const SizedBox(height: 12),
                            FilledButton(
                              onPressed: _loadAreas,
                              child: const Text('Retry'),
                            ),
                          ],
                        ),
                      )
                    : visibleAreas.isEmpty
                        ? const Center(child: Text('No matching areas found.'))
                        : ListView.separated(
                            itemCount: visibleAreas.length,
                            separatorBuilder: (_, __) =>
                                const SizedBox(height: 8),
                            itemBuilder: (context, index) {
                              final area = visibleAreas[index];
                              final selected =
                                  widget.controller.selectedAreaId == area.areaId;
                              return Card(
                                child: ListTile(
                                  key: Key('area_${area.areaId}'),
                                  leading: const Icon(
                                    Icons.location_on_outlined,
                                    color: AppTheme.teal,
                                  ),
                                  title: Text(
                                    area.areaName,
                                    style: const TextStyle(
                                      color: AppTheme.navy,
                                      fontWeight: FontWeight.w600,
                                    ),
                                  ),
                                  trailing: selected
                                      ? const Icon(Icons.check_circle,
                                          color: AppTheme.green)
                                      : const Icon(Icons.chevron_right),
                                  onTap: () {
                                    widget.controller.selectArea(
                                      areaId: area.areaId,
                                      areaName: area.areaName,
                                    );
                                    Navigator.of(context).pop(area);
                                  },
                                ),
                              );
                            },
                          ),
          ),
        ],
      ),
    );
  }
}
