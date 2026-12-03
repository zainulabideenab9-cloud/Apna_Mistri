import 'package:flutter/material.dart';

import '../../shared/theme/app_theme.dart';
import '../../shared/widgets/app_scaffold.dart';
import 'worker_auth_controller.dart';

/// Worker sign-in form. All visible guidance is in Roman Urdu.
class WorkerSignInScreen extends StatefulWidget {
  const WorkerSignInScreen({
    required this.controller,
    required this.onRegister,
    super.key,
  });

  final WorkerAuthController controller;
  final VoidCallback onRegister;

  @override
  State<WorkerSignInScreen> createState() => _WorkerSignInScreenState();
}

class _WorkerSignInScreenState extends State<WorkerSignInScreen> {
  final _formKey = GlobalKey<FormState>();
  final _phone = TextEditingController();
  final _password = TextEditingController();

  @override
  void dispose() {
    _phone.dispose();
    _password.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    if (!_formKey.currentState!.validate()) return;
    await widget.controller.signIn(_phone.text, _password.text);
  }

  @override
  Widget build(BuildContext context) {
    return AnimatedBuilder(
      animation: widget.controller,
      builder: (context, _) {
        final busy = widget.controller.status == WorkerAuthStatus.signingIn;
        return AppScaffold(
          title: 'Apna Mistri Worker',
          body: Center(
            child: SingleChildScrollView(
              child: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 440),
                child: Card(
                  child: Padding(
                    padding: const EdgeInsets.all(24),
                    child: Form(
                      key: _formKey,
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.stretch,
                        children: [
                          const Icon(Icons.handyman,
                              color: AppTheme.teal, size: 44),
                          const SizedBox(height: 12),
                          const Text(
                            'Worker Sign In',
                            textAlign: TextAlign.center,
                            style: TextStyle(
                              color: AppTheme.navy,
                              fontSize: 24,
                              fontWeight: FontWeight.w800,
                            ),
                          ),
                          const SizedBox(height: 8),
                          const Text(
                            'Apne worker account mein dakhil hon.',
                            textAlign: TextAlign.center,
                            style: TextStyle(color: AppTheme.muted),
                          ),
                          const SizedBox(height: 24),
                          TextFormField(
                            key: const Key('worker_phone'),
                            controller: _phone,
                            keyboardType: TextInputType.phone,
                            decoration: const InputDecoration(
                              labelText: 'Phone number',
                              hintText: '03XXXXXXXXX',
                              prefixIcon: Icon(Icons.phone_outlined),
                            ),
                            validator: _phoneValidator,
                          ),
                          const SizedBox(height: 14),
                          TextFormField(
                            key: const Key('worker_password'),
                            controller: _password,
                            obscureText: true,
                            decoration: const InputDecoration(
                              labelText: 'Password',
                              prefixIcon: Icon(Icons.lock_outline),
                            ),
                            validator: (value) => (value ?? '').length < 8
                                ? 'Password kam az kam 8 characters ka ho.'
                                : null,
                          ),
                          if (widget.controller.errorMessage != null) ...[
                            const SizedBox(height: 14),
                            Text(
                              widget.controller.errorMessage!,
                              key: const Key('worker_auth_error'),
                              style: const TextStyle(color: Colors.red),
                            ),
                          ],
                          const SizedBox(height: 22),
                          FilledButton(
                            onPressed: busy ? null : _submit,
                            child: busy
                                ? const SizedBox(
                                    width: 20,
                                    height: 20,
                                    child: CircularProgressIndicator(
                                      strokeWidth: 2,
                                    ),
                                  )
                                : const Text('Sign In Karen'),
                          ),
                          TextButton(
                            onPressed: widget.onRegister,
                            child: const Text('Naya account banayen'),
                          ),
                        ],
                      ),
                    ),
                  ),
                ),
              ),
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
