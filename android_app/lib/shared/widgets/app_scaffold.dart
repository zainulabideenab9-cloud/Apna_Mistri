import 'package:flutter/material.dart';

import '../theme/app_theme.dart';

/// Common page shell with a consistent background and safe content spacing.
class AppScaffold extends StatelessWidget {
  const AppScaffold({
    required this.title,
    required this.body,
    this.actions,
    this.floatingActionButton,
    super.key,
  });

  final String title;
  final Widget body;
  final List<Widget>? actions;
  final Widget? floatingActionButton;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: Text(
          title,
          style: const TextStyle(fontWeight: FontWeight.w800),
        ),
        actions: actions,
      ),
      body: SafeArea(
        child: Padding(
          padding: const EdgeInsets.fromLTRB(20, 12, 20, 24),
          child: body,
        ),
      ),
      floatingActionButton: floatingActionButton,
      backgroundColor: AppTheme.warmOffWhite,
    );
  }
}
