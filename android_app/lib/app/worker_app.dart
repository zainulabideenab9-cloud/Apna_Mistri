import 'package:flutter/material.dart';

import '../shared/theme/app_theme.dart';
import '../shared/widgets/app_scaffold.dart';

/// Worker-facing Material application shell.
class WorkerApp extends StatelessWidget {
  const WorkerApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Apna Mistri Worker',
      debugShowCheckedModeBanner: false,
      theme: AppTheme.light,
      home: const _WorkerHomeScreen(),
    );
  }
}

class _WorkerHomeScreen extends StatefulWidget {
  const _WorkerHomeScreen();

  @override
  State<_WorkerHomeScreen> createState() => _WorkerHomeScreenState();
}

class _WorkerHomeScreenState extends State<_WorkerHomeScreen> {
  bool _available = true;

  @override
  Widget build(BuildContext context) {
    return AppScaffold(
      title: 'Apna Mistri',
      body: ListView(
        children: [
          const SizedBox(height: 8),
          const Text(
            'Khush Amdeed!',
            style: TextStyle(
              color: AppTheme.navy,
              fontSize: 28,
              fontWeight: FontWeight.w800,
            ),
          ),
          const SizedBox(height: 8),
          const Text(
            'Apne kaam aur availability ko yahan manage karein.',
            style: TextStyle(color: AppTheme.muted, height: 1.5),
          ),
          const SizedBox(height: 24),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(20),
              child: Row(
                children: [
                  const CircleAvatar(
                    backgroundColor: Color(0xFFE2F4ED),
                    child: Icon(Icons.handyman, color: AppTheme.teal),
                  ),
                  const SizedBox(width: 14),
                  const Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          'Kaam ke liye dastiyab',
                          style: TextStyle(
                            color: AppTheme.navy,
                            fontWeight: FontWeight.w700,
                          ),
                        ),
                        SizedBox(height: 4),
                        Text(
                          'Availability control placeholder',
                          style: TextStyle(color: AppTheme.muted, fontSize: 12),
                        ),
                      ],
                    ),
                  ),
                  Switch(
                    value: _available,
                    activeColor: AppTheme.green,
                    onChanged: (value) => setState(() => _available = value),
                  ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 16),
          Card(
            child: Padding(
              padding: const EdgeInsets.all(20),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: const [
                  Text(
                    'Aapka trust score',
                    style: TextStyle(color: AppTheme.muted),
                  ),
                  SizedBox(height: 8),
                  Text(
                    '— / 100',
                    style: TextStyle(
                      color: AppTheme.navy,
                      fontSize: 26,
                      fontWeight: FontWeight.w800,
                    ),
                  ),
                  SizedBox(height: 6),
                  Text(
                    'Bookings complete karne aur achi service se score update hoga.',
                    style: TextStyle(color: AppTheme.muted, height: 1.4),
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
