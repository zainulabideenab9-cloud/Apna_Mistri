import 'package:flutter/material.dart';

import '../../shared/theme/app_theme.dart';
import '../../shared/widgets/app_scaffold.dart';
import 'auth_controller.dart';

/// Customer sign-in form.
class SignInScreen extends StatefulWidget {
  const SignInScreen({
    required this.controller,
    required this.onCreateAccount,
    super.key,
  });

  final AuthController controller;
  final VoidCallback onCreateAccount;

  @override
  State<SignInScreen> createState() => _SignInScreenState();
}

class _SignInScreenState extends State<SignInScreen> {
  final _formKey = GlobalKey<FormState>();
  final _phoneController = TextEditingController();
  final _passwordController = TextEditingController();

  @override
  void dispose() {
    _phoneController.dispose();
    _passwordController.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    if (!_formKey.currentState!.validate()) return;
    await widget.controller.signIn(
      _phoneController.text,
      _passwordController.text,
    );
  }

  @override
  Widget build(BuildContext context) {
    return AnimatedBuilder(
      animation: widget.controller,
      builder: (context, _) {
        final busy = widget.controller.status == AuthStatus.signingIn;
        return AppScaffold(
          title: 'Apna Mistri',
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
                          const Icon(Icons.home_repair_service,
                              color: AppTheme.teal, size: 42),
                          const SizedBox(height: 14),
                          const Text(
                            'Welcome back',
                            textAlign: TextAlign.center,
                            style: TextStyle(
                              color: AppTheme.navy,
                              fontSize: 25,
                              fontWeight: FontWeight.w800,
                            ),
                          ),
                          const SizedBox(height: 8),
                          const Text(
                            'Sign in to find trusted home services.',
                            textAlign: TextAlign.center,
                            style: TextStyle(color: AppTheme.muted),
                          ),
                          const SizedBox(height: 24),
                          TextFormField(
                            key: const Key('signin_phone'),
                            controller: _phoneController,
                            keyboardType: TextInputType.phone,
                            decoration: const InputDecoration(
                              labelText: 'Phone number',
                              hintText: '03XXXXXXXXX',
                              prefixIcon: Icon(Icons.phone_outlined),
                            ),
                            validator: (value) => _validPhone(value),
                          ),
                          const SizedBox(height: 14),
                          TextFormField(
                            key: const Key('signin_password'),
                            controller: _passwordController,
                            obscureText: true,
                            decoration: const InputDecoration(
                              labelText: 'Password',
                              prefixIcon: Icon(Icons.lock_outline),
                            ),
                            validator: (value) => _validPassword(value),
                          ),
                          if (widget.controller.errorMessage != null) ...[
                            const SizedBox(height: 14),
                            Text(
                              widget.controller.errorMessage!,
                              key: const Key('auth_error'),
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
                                : const Text('Sign In'),
                          ),
                          TextButton(
                            onPressed: widget.onCreateAccount,
                            child: const Text("Don't have an account? Sign Up"),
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

String? _validPhone(String? value) {
  final compact = (value ?? '').replaceAll(RegExp(r'\s+'), '');
  if (!RegExp(r'^\+?[0-9]{10,13}$').hasMatch(compact)) {
    return 'Enter a valid phone number.';
  }
  return null;
}

String? _validPassword(String? value) {
  if ((value ?? '').length < 8) return 'Password must be at least 8 characters.';
  return null;
}
