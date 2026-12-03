import 'package:flutter/material.dart';

/// Shared visual language for Apna Mistri customer and worker experiences.
class AppTheme {
  AppTheme._();

  static const Color teal = Color(0xFF0F8B83);
  static const Color green = Color(0xFF35A879);
  static const Color navy = Color(0xFF142B45);
  static const Color warmOffWhite = Color(0xFFF7F5EF);
  static const Color muted = Color(0xFF6F7D89);

  static ThemeData get light {
    final colorScheme = ColorScheme.fromSeed(
      seedColor: teal,
      brightness: Brightness.light,
      primary: teal,
      secondary: green,
      surface: Colors.white,
    );
    return ThemeData(
      useMaterial3: true,
      colorScheme: colorScheme,
      scaffoldBackgroundColor: warmOffWhite,
      appBarTheme: const AppBarTheme(
        backgroundColor: warmOffWhite,
        foregroundColor: navy,
        elevation: 0,
        centerTitle: false,
      ),
      cardTheme: CardThemeData(
        color: Colors.white.withValues(alpha: 0.92),
        elevation: 1,
        shadowColor: navy.withValues(alpha: 0.08),
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(22),
        ),
        margin: EdgeInsets.zero,
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: Colors.white,
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(16),
          borderSide: BorderSide.none,
        ),
      ),
      chipTheme: ChipThemeData(
        backgroundColor: teal.withValues(alpha: 0.08),
        selectedColor: teal.withValues(alpha: 0.16),
        labelStyle: const TextStyle(color: navy, fontWeight: FontWeight.w600),
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(24),
        ),
      ),
    );
  }
}
