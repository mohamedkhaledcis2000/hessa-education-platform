import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../l10n.dart';
import '../../services/api.dart';
import '../../state/app_state.dart';
import '../../widgets/common.dart';

class EmailLoginScreen extends StatefulWidget {
  const EmailLoginScreen({super.key});

  @override
  State<EmailLoginScreen> createState() => _EmailLoginScreenState();
}

class _EmailLoginScreenState extends State<EmailLoginScreen> {
  final _user = TextEditingController();
  final _pass = TextEditingController();
  bool _busy = false;
  bool _hide = true;
  String? _error;

  @override
  void dispose() {
    _user.dispose();
    _pass.dispose();
    super.dispose();
  }

  Future<void> _login() async {
    setState(() {
      _busy = true;
      _error = null;
    });
    final app = context.read<AppState>();
    final lang = app.locale.languageCode;
    final navigator = Navigator.of(context);
    try {
      final tokens = await app.api.post('auth/login', {'username': _user.text.trim(), 'password': _pass.text});
      await app.completeSignIn(tokens as Map<String, dynamic>);
      navigator.popUntil((r) => r.isFirst);
    } on ApiException catch (e) {
      if (mounted) setState(() => _error = tr(lang, e.status == 429 ? 'tooMany' : 'invalidLogin'));
    } catch (_) {
      if (mounted) setState(() => _error = tr(lang, 'error'));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(),
      body: SafeArea(
        child: ListView(
          padding: const EdgeInsets.all(24),
          children: [
            const HessaLogo(),
            const SizedBox(height: 28),
            Text(context.t('signInEmail'), style: const TextStyle(fontSize: 28, fontWeight: FontWeight.w800)),
            const SizedBox(height: 24),
            TextField(
              controller: _user,
              keyboardType: TextInputType.emailAddress,
              autofillHints: const [AutofillHints.email, AutofillHints.username],
              decoration: InputDecoration(labelText: context.t('emailOrUsername'), prefixIcon: const Icon(Icons.mail_outline)),
            ),
            const SizedBox(height: 16),
            TextField(
              controller: _pass,
              obscureText: _hide,
              autofillHints: const [AutofillHints.password],
              decoration: InputDecoration(
                labelText: context.t('password'),
                prefixIcon: const Icon(Icons.lock_outline),
                suffixIcon: IconButton(
                  icon: Icon(_hide ? Icons.visibility_outlined : Icons.visibility_off_outlined),
                  onPressed: () => setState(() => _hide = !_hide),
                ),
              ),
              onSubmitted: (_) => _login(),
            ),
            ErrorBanner(_error),
            const SizedBox(height: 24),
            FilledButton(
              onPressed: _busy ? null : _login,
              child: _busy
                  ? const SizedBox(width: 22, height: 22, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                  : Text(context.t('signIn')),
            ),
          ],
        ),
      ),
    );
  }
}
