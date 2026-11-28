import 'package:flutter/material.dart';

/// NagarSeva palette (same as the web portal): warm, "human-made" colours.
class NS {
  static const forest = Color(0xFF1F3D36);
  static const terra = Color(0xFFC2603E);
  static const mustard = Color(0xFFD9A23A);
  static const sage = Color(0xFF5E8C6A);
  static const blue = Color(0xFF3E6E8E);
  static const clay = Color(0xFFF1E4D8);
  static const paper = Color(0xFFFAF7F2);
  static const ink = Color(0xFF2A2A2A);
  static const muted = Color(0xFF6B655E);
  static const line = Color(0xFFE2DBD0);
  static const red = Color(0xFFB2472A);

  static Color severity(String s) => switch (s) {
        'LOW' => blue,
        'MEDIUM' => const Color(0xFFC98A1B),
        'HIGH' => terra,
        'CRITICAL' => red,
        _ => muted,
      };

  static Color status(String s) => switch (s) {
        'RESOLVED' || 'CLOSED' => sage,
        'REJECTED' => red,
        'REOPENED' => mustard,
        'IN_PROGRESS' || 'ASSIGNED' => blue,
        _ => terra,
      };
}

ThemeData buildTheme() {
  final base = ThemeData(
    useMaterial3: true,
    colorScheme: ColorScheme.fromSeed(
      seedColor: NS.forest,
      primary: NS.forest,
      secondary: NS.terra,
      surface: Colors.white,
      error: NS.red,
    ),
    scaffoldBackgroundColor: NS.paper,
  );
  return base.copyWith(
    appBarTheme: const AppBarTheme(
      backgroundColor: NS.forest,
      foregroundColor: Colors.white,
      centerTitle: false,
    ),
    textTheme: base.textTheme.copyWith(
      headlineSmall: const TextStyle(fontFamily: 'serif', fontWeight: FontWeight.w700, color: NS.forest),
      titleLarge: const TextStyle(fontFamily: 'serif', fontWeight: FontWeight.w700, color: NS.forest),
    ),
    filledButtonTheme: FilledButtonThemeData(
      style: FilledButton.styleFrom(
        backgroundColor: NS.terra,
        foregroundColor: Colors.white,
        minimumSize: const Size.fromHeight(50),
        textStyle: const TextStyle(fontSize: 16, fontWeight: FontWeight.w700),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
      ),
    ),
    outlinedButtonTheme: OutlinedButtonThemeData(
      style: OutlinedButton.styleFrom(
        foregroundColor: NS.forest,
        minimumSize: const Size(0, 46),
        side: const BorderSide(color: NS.line),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(10)),
      ),
    ),
    inputDecorationTheme: InputDecorationTheme(
      filled: true,
      fillColor: NS.paper,
      border: OutlineInputBorder(borderRadius: BorderRadius.circular(10), borderSide: const BorderSide(color: NS.line)),
      enabledBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(10), borderSide: const BorderSide(color: NS.line)),
      focusedBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(10), borderSide: const BorderSide(color: NS.sage, width: 2)),
    ),
    cardTheme: CardThemeData(
      color: Colors.white,
      elevation: 1.5,
      margin: const EdgeInsets.only(bottom: 14),
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
    ),
  );
}
