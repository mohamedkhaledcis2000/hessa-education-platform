import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:hessa/l10n.dart';
import 'package:hessa/main.dart';
import 'package:hessa/services/api.dart';
import 'package:hessa/state/app_state.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';

class _SignedOutState extends AppState {
  _SignedOutState() : super(Api());

  @override
  Future<void> boot() async {
    status = AuthStatus.signedOut;
    notifyListeners();
  }
}

Widget _app(AppState state) => ChangeNotifierProvider.value(value: state, child: const HessaApp());

void main() {
  setUp(() => SharedPreferences.setMockInitialValues({}));

  test('translations fall back to English, then to the key', () {
    expect(tr('ar', 'signIn'), 'تسجيل الدخول');
    expect(tr('en', 'signIn'), 'Sign in');
    expect(tr('ar', 'no-such-key'), 'no-such-key');
  });

  test('Api.rows reads paginated and plain lists', () {
    expect(Api.rows({'results': [{'id': 1}]}).first['id'], 1);
    expect(Api.rows([{'id': 2}]).first['id'], 2);
    expect(Api.rows(null), isEmpty);
  });

  testWidgets('first launch asks for the language, then shows phone sign-in', (tester) async {
    final state = _SignedOutState();
    await state.boot();
    await tester.pumpWidget(_app(state));
    await tester.pumpAndSettle();

    expect(find.text('اختر لغتك'), findsOneWidget);
    // Arabic is right-to-left.
    expect(Directionality.of(tester.element(find.text('اختر لغتك'))), TextDirection.rtl);

    await tester.tap(find.byKey(const Key('lang-en')));
    await tester.pump();
    await tester.tap(find.byKey(const Key('continue')));
    await tester.pumpAndSettle();

    expect(state.locale.languageCode, 'en');
    expect(find.text('Send code'), findsOneWidget);
    expect(find.byKey(const Key('phone')), findsOneWidget);
    expect(Directionality.of(tester.element(find.text('Send code'))), TextDirection.ltr);
  });
}
