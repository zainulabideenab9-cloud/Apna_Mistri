import 'package:flutter/material.dart';

import '../../core/config/app_config.dart';
import '../../core/network/api_client.dart';
import '../../core/network/tcp_client.dart';
import '../customer/models.dart';
import '../../shared/theme/app_theme.dart';
import '../../shared/widgets/app_scaffold.dart';
import 'worker_auth_controller.dart';

/// Worker registration form with backend-driven service and area choices.
class WorkerRegisterScreen extends StatefulWidget {
  const WorkerRegisterScreen({
    required this.controller,
    required this.onSignIn,
    super.key,
  });

  final WorkerAuthController controller;
  final VoidCallback onSignIn;

  @override
  State<WorkerRegisterScreen> createState() => _WorkerRegisterScreenState();
}

class _WorkerRegisterScreenState extends State<WorkerRegisterScreen> {
  final _formKey = GlobalKey<FormState>();
  final _name = TextEditingController();
  final _phone = TextEditingController();
  final _password = TextEditingController();
  final _cnic = TextEditingController();
  final _experience = TextEditingController(text: '0');

  List<ServiceCategory> _categories = [];
  List<ServiceArea> _areas = [];
  String? _categoryId;
  String? _areaId;
  bool _loadingOptions = true;
  String? _optionsError;

  @override
  void initState() {
    super.initState();
    _loadOptions();
  }

  @override
  void dispose() {
    _name.dispose();
    _phone.dispose();
    _password.dispose();
    _cnic.dispose();
    _experience.dispose();
    super.dispose();
  }

  Future<void> _loadOptions() async {
    setState(() {
      _loadingOptions = true;
      _optionsError = null;
    });
    try {
      final areasResult = await _loadWithFreshClient(
        (client) => client.listAreas(),
      );
      final categoriesResult = await _loadWithFreshClient(
        (client) => client.listCategories(),
      );
      final categories = _parseList<ServiceCategory>(
        categoriesResult,
        ServiceCategory.fromJson,
      ).where((item) => item.isActive).toList();
      final areas = _parseList<ServiceArea>(
        areasResult,
        ServiceArea.fromJson,
      ).where((item) => item.isActive).toList();
      if (!mounted) return;
      setState(() {
        _categories = categories;
        _areas = areas;
        _categoryId = categories.isNotEmpty ? categories.first.categoryId : null;
        _areaId = areas.isNotEmpty ? areas.first.areaId : null;
        _loadingOptions = false;
      });
    } on ApiException catch (error) {
      if (!mounted) return;
      setState(() {
        _optionsError = error.message;
        _loadingOptions = false;
      });
    } catch (error) {
      if (!mounted) return;
      setState(() {
        _optionsError =
            'Category aur area load nahi ho sake. (${error.runtimeType})';
        _loadingOptions = false;
      });
    }
  }

  Future<Object?> _loadWithFreshClient(
    Future<Object?> Function(ApiClient client) load,
  ) async {
    final client = ApiClient(TcpClient(const AppConfig()));
    try {
      return await load(client);
    } finally {
      await client.close();
    }
  }

  Future<void> _submit() async {
    if (!_formKey.currentState!.validate()) return;
    final experience = int.tryParse(_experience.text.trim());
    if (experience == null || experience < 0 || experience > 60) {
      return;
    }
    final categoryId = _categoryId;
    final areaId = _areaId;
    if (categoryId == null || areaId == null) return;

    await widget.controller.register(
      name: _name.text,
      phone: _phone.text,
      password: _password.text,
      cnic: _cnic.text.trim(),
      serviceCategoryId: categoryId,
      areaId: areaId,
      experience: experience,
    );
  }

  @override
  Widget build(BuildContext context) {
    return AnimatedBuilder(
      animation: widget.controller,
      builder: (context, _) {
        final busy = widget.controller.status == WorkerAuthStatus.signingIn;
        return AppScaffold(
          title: 'Worker Registration',
          body: _loadingOptions
              ? const Center(child: CircularProgressIndicator())
              : _optionsError != null
                  ? Center(
                      child: Column(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          Text(_optionsError!, textAlign: TextAlign.center),
                          const SizedBox(height: 12),
                          FilledButton(
                            onPressed: _loadOptions,
                            child: const Text('Dobara Koshish Karein'),
                          ),
                        ],
                      ),
                    )
                  : Form(
                      key: _formKey,
                      child: ListView(
                        children: [
                          Card(
                            child: Padding(
                              padding: const EdgeInsets.all(18),
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                  const Text(
                                    'Apni maloomat darj karein',
                                    style: TextStyle(
                                      color: AppTheme.navy,
                                      fontSize: 21,
                                      fontWeight: FontWeight.w800,
                                    ),
                                  ),
                                  const SizedBox(height: 16),
                                  TextFormField(
                                    key: const Key('worker_register_name'),
                                    controller: _name,
                                    textCapitalization:
                                        TextCapitalization.words,
                                    decoration: const InputDecoration(
                                      labelText: 'Poora naam',
                                    ),
                                    validator: (value) =>
                                        (value ?? '').trim().isEmpty
                                            ? 'Naam zaroori hai.'
                                            : null,
                                  ),
                                  const SizedBox(height: 12),
                                  TextFormField(
                                    key: const Key('worker_register_phone'),
                                    controller: _phone,
                                    keyboardType: TextInputType.phone,
                                    decoration: const InputDecoration(
                                      labelText: 'Phone number',
                                    ),
                                    validator: _phoneValidator,
                                  ),
                                  const SizedBox(height: 12),
                                  TextFormField(
                                    key: const Key('worker_register_password'),
                                    controller: _password,
                                    obscureText: true,
                                    decoration: const InputDecoration(
                                      labelText: 'Password',
                                    ),
                                    validator: (value) =>
                                        (value ?? '').length < 8
                                            ? 'Password kam az kam 8 characters ka ho.'
                                            : null,
                                  ),
                                  const SizedBox(height: 12),
                                  TextFormField(
                                    key: const Key('worker_register_cnic'),
                                    controller: _cnic,
                                    keyboardType: TextInputType.number,
                                    maxLength: 13,
                                    decoration: const InputDecoration(
                                      labelText: 'CNIC (13 digits)',
                                      helperText:
                                          'CNIC sirf tasdeeq ke liye hai',
                                    ),
                                    validator: (value) =>
                                        RegExp(r'^[0-9]{13}$')
                                                .hasMatch((value ?? '').trim())
                                            ? null
                                            : 'CNIC 13 digits ka hona chahiye.',
                                  ),
                                  const SizedBox(height: 12),
                                  DropdownButtonFormField<String>(
                                    key: const Key('worker_category_dropdown'),
                                    value: _categoryId,
                                    decoration: const InputDecoration(
                                      labelText: 'Service category',
                                    ),
                                    items: _categories
                                        .map((item) => DropdownMenuItem(
                                              value: item.categoryId,
                                              child: Text(item.categoryName),
                                            ))
                                        .toList(),
                                    onChanged: (value) =>
                                        setState(() => _categoryId = value),
                                    validator: (value) => value == null
                                        ? 'Category select karein.'
                                        : null,
                                  ),
                                  const SizedBox(height: 12),
                                  DropdownButtonFormField<String>(
                                    key: const Key('worker_area_dropdown'),
                                    value: _areaId,
                                    decoration: const InputDecoration(
                                      labelText: 'Aapka area',
                                    ),
                                    items: _areas
                                        .map((item) => DropdownMenuItem(
                                              value: item.areaId,
                                              child: Text(item.areaName),
                                            ))
                                        .toList(),
                                    onChanged: (value) =>
                                        setState(() => _areaId = value),
                                    validator: (value) => value == null
                                        ? 'Area select karein.'
                                        : null,
                                  ),
                                  const SizedBox(height: 12),
                                  TextFormField(
                                    key: const Key('worker_experience'),
                                    controller: _experience,
                                    keyboardType: TextInputType.number,
                                    decoration: const InputDecoration(
                                      labelText: 'Experience (saal)',
                                    ),
                                    validator: (value) {
                                      final years =
                                          int.tryParse((value ?? '').trim());
                                      if (years == null ||
                                          years < 0 ||
                                          years > 60) {
                                        return 'Experience 0 se 60 saal tak ho sakta hai.';
                                      }
                                      return null;
                                    },
                                  ),
                                  if (widget.controller.errorMessage != null) ...[
                                    const SizedBox(height: 12),
                                    Text(
                                      widget.controller.errorMessage!,
                                      key: const Key('worker_register_error'),
                                      style:
                                          const TextStyle(color: Colors.red),
                                    ),
                                  ],
                                  const SizedBox(height: 18),
                                  SizedBox(
                                    width: double.infinity,
                                    child: FilledButton(
                                      onPressed: busy ? null : _submit,
                                      child: busy
                                          ? const CircularProgressIndicator()
                                          : const Text('Registration Karen'),
                                    ),
                                  ),
                                  TextButton(
                                    onPressed: widget.onSignIn,
                                    child: const Text(
                                      'Pehle se account hai? Sign In',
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

String? _phoneValidator(String? value) {
  final compact = (value ?? '').replaceAll(RegExp(r'\s+'), '');
  if (!RegExp(r'^\+?[0-9]{10,13}$').hasMatch(compact)) {
    return 'Durust phone number darj karein.';
  }
  return null;
}

List<T> _parseList<T>(
  Object? value,
  T Function(Map<String, Object?>) parser,
) {
  if (value is! List) throw const FormatException('Invalid list response.');
  return value.whereType<Map>().map((item) {
    return parser(item.map<String, Object?>(
      (key, value) => MapEntry(key.toString(), value),
    ));
  }).toList();
}
