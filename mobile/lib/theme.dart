import 'package:flutter/material.dart';

/// HESSA brand colors, taken from the Figma screens.
class Hessa {
  static const purple = Color(0xFF805EC0);
  static const purpleDark = Color(0xFF6A49AD);
  static const purpleSoft = Color(0xFFEFE9FA);
  static const navy = Color(0xFF2B2141);
  static const ink = Color(0xFF1E1A2E);
  static const muted = Color(0xFF6E6A7C);
  static const line = Color(0xFFE6E2EF);
  static const canvas = Color(0xFFF7F6FB);
  static const green = Color(0xFF1E9E6A);
  static const greenSoft = Color(0xFFE6F5EE);
  static const red = Color(0xFFD64545);
  static const redSoft = Color(0xFFFCEBEB);
  static const amber = Color(0xFFE08A1E);
  static const amberSoft = Color(0xFFFFF2E2);
  static const pinkSoft = Color(0xFFFCEAF1);
}

ThemeData buildTheme(Locale locale) {
  final base = ThemeData(
    useMaterial3: true,
    colorScheme: ColorScheme.fromSeed(seedColor: Hessa.purple, primary: Hessa.purple, surface: Colors.white),
    scaffoldBackgroundColor: Hessa.canvas,
  );
  // The designs use Poppins (Latin) and Cairo (Arabic). To use them, add the
  // font files under assets/fonts and declare them in pubspec.yaml; until then
  // the platform font is used.
  final textTheme = base.textTheme;
  return base.copyWith(
    textTheme: textTheme.apply(bodyColor: Hessa.ink, displayColor: Hessa.ink),
    appBarTheme: const AppBarTheme(
      backgroundColor: Hessa.canvas,
      foregroundColor: Hessa.ink,
      elevation: 0,
      scrolledUnderElevation: 0,
      centerTitle: false,
    ),
    inputDecorationTheme: InputDecorationTheme(
      filled: true,
      fillColor: Colors.white,
      contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 16),
      border: OutlineInputBorder(borderRadius: BorderRadius.circular(12), borderSide: const BorderSide(color: Hessa.line)),
      enabledBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(12), borderSide: const BorderSide(color: Hessa.line)),
      focusedBorder: OutlineInputBorder(borderRadius: BorderRadius.circular(12), borderSide: const BorderSide(color: Hessa.purple, width: 2)),
    ),
    filledButtonTheme: FilledButtonThemeData(
      style: FilledButton.styleFrom(
        backgroundColor: Hessa.purple,
        foregroundColor: Colors.white,
        minimumSize: const Size.fromHeight(54),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
        textStyle: const TextStyle(fontWeight: FontWeight.w600, fontSize: 16),
      ),
    ),
    outlinedButtonTheme: OutlinedButtonThemeData(
      style: OutlinedButton.styleFrom(
        foregroundColor: Hessa.ink,
        minimumSize: const Size.fromHeight(54),
        side: const BorderSide(color: Hessa.line),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
        textStyle: const TextStyle(fontWeight: FontWeight.w600, fontSize: 16),
      ),
    ),
    navigationBarTheme: NavigationBarThemeData(
      backgroundColor: Colors.white,
      indicatorColor: Hessa.purpleSoft,
      labelTextStyle: WidgetStateProperty.all(const TextStyle(fontSize: 12, fontWeight: FontWeight.w600)),
    ),
  );
}
