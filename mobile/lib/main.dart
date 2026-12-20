import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:provider/provider.dart';

import 'screens/auth/language_screen.dart';
import 'screens/auth/phone_login_screen.dart';
import 'screens/home_shell.dart';
import 'services/api.dart';
import 'state/app_state.dart';
import 'theme.dart';

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  final state = AppState(Api())..boot();
  runApp(ChangeNotifierProvider.value(value: state, child: const HessaApp()));
}

class HessaApp extends StatelessWidget {
  const HessaApp({super.key});

  @override
  Widget build(BuildContext context) {
    final app = context.watch<AppState>();
    return MaterialApp(
      title: 'HESSA',
      debugShowCheckedModeBanner: false,
      theme: buildTheme(app.locale),
      locale: app.locale,
      supportedLocales: const [Locale('ar'), Locale('en')],
      localizationsDelegates: const [
        GlobalMaterialLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
      ],
      home: switch (app.status) {
        AuthStatus.loading => const Scaffold(body: Center(child: CircularProgressIndicator())),
        AuthStatus.signedIn => const HomeShell(),
        AuthStatus.signedOut => app.languageChosen ? const PhoneLoginScreen() : const LanguageScreen(),
      },
    );
  }
}
