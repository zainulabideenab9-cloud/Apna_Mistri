import 'package:flutter/material.dart';

import '../shared/theme/app_theme.dart';
import '../shared/widgets/app_scaffold.dart';

/// Customer-facing Material application shell.
class CustomerApp extends StatelessWidget {
  const CustomerApp({super.key});

  static const List<String> categories = [
    'Electrician',
    'Plumber',
    'AC Technician',
    'Motor Mechanic',
    'Carpenter',
    'Painter',
    'General Technician',
  ];

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Apna Mistri',
      debugShowCheckedModeBanner: false,
      theme: AppTheme.light,
      home: const _CustomerHomeScreen(),
    );
  }
}

class _CustomerHomeScreen extends StatelessWidget {
  const _CustomerHomeScreen();

  @override
  Widget build(BuildContext context) {
    return AppScaffold(
      title: 'Apna Mistri',
      body: ListView(
        children: [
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
            child: const Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  'Ghar ke kaam, ab asaan.',
                  style: TextStyle(
                    color: Colors.white,
                    fontSize: 23,
                    fontWeight: FontWeight.w800,
                  ),
                ),
                SizedBox(height: 8),
                Text(
                  'Apni zaroorat ka trusted service professional dhoondein.',
                  style: TextStyle(color: Colors.white70, height: 1.4),
                ),
              ],
            ),
          ),
          const SizedBox(height: 26),
          const Text(
            'Services',
            style: TextStyle(
              color: AppTheme.navy,
              fontSize: 20,
              fontWeight: FontWeight.w800,
            ),
          ),
          const SizedBox(height: 14),
          Wrap(
            spacing: 9,
            runSpacing: 10,
            children: CustomerApp.categories
                .map((category) => Chip(label: Text(category)))
                .toList(),
          ),
          const SizedBox(height: 22),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(18),
              child: Row(
                children: [
                  const Icon(Icons.verified_user, color: AppTheme.teal, size: 30),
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
    );
  }
}
