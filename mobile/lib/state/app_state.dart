import 'package:flutter/material.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../services/api.dart';

enum AuthStatus { loading, signedOut, signedIn }

class AppState extends ChangeNotifier {
  AppState(this.api) {
    api.onSessionExpired = () {
      if (status == AuthStatus.signedIn) signOut();
    };
  }

  final Api api;
  Locale locale = const Locale('ar');
  bool languageChosen = false;
  AuthStatus status = AuthStatus.loading;
  Map<String, dynamic>? user;

  String get role => user?['role'] as String? ?? '';
  bool get isRtl => locale.languageCode == 'ar';

  /// Children of a parent, or the student themself, as [{id, name}].
  List<Map<String, dynamic>> get students {
    if (role == 'parent') {
      return ((user?['children'] as List?) ?? []).cast<Map<String, dynamic>>();
    }
    if (role == 'student' && user?['student_id'] != null) {
      return [
        {'id': user!['student_id'], 'name': user!['full_name']}
      ];
    }
    return [];
  }

  Future<void> boot() async {
    final prefs = await SharedPreferences.getInstance();
    final saved = prefs.getString('lang');
    languageChosen = saved != null;
    locale = Locale(saved ?? 'ar');
    if (await api.loadSession()) {
      try {
        user = await api.get('auth/me') as Map<String, dynamic>;
        status = AuthStatus.signedIn;
      } catch (_) {
        await api.clear();
        status = AuthStatus.signedOut;
      }
    } else {
      status = AuthStatus.signedOut;
    }
    notifyListeners();
  }

  Future<void> setLanguage(String code) async {
    locale = Locale(code);
    languageChosen = true;
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString('lang', code);
    notifyListeners();
  }

  Future<void> completeSignIn(Map<String, dynamic> tokens) async {
    await api.saveTokens(tokens['access'] as String, tokens['refresh'] as String);
    user = (tokens['user'] as Map<String, dynamic>?) ?? await api.get('auth/me') as Map<String, dynamic>;
    status = AuthStatus.signedIn;
    notifyListeners();
  }

  Future<void> signOut() async {
    await api.clear();
    user = null;
    status = AuthStatus.signedOut;
    notifyListeners();
  }
}
