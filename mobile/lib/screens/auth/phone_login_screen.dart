import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:provider/provider.dart';

import '../../l10n.dart';
import '../../services/api.dart';
import '../../state/app_state.dart';
import '../../theme.dart';
import '../../widgets/common.dart';
import 'email_login_screen.dart';
import 'otp_screen.dart';

class PhoneLoginScreen extends StatefulWidget {
  const PhoneLoginScreen({super.key});

  @override
  State<PhoneLoginScreen> createState() => _PhoneLoginScreenState();
}

class _PhoneLoginScreenState extends State<PhoneLoginScreen> {
  final _phone = TextEditingController();
  bool _busy = false;
  String? _error;

  @override
  void dispose() {
    _phone.dispose();
    super.dispose();
  }

  Future<void> _send() async {
    final phone = _phone.text.trim();
    if (phone.length < 8) return;
    setState(() {
      _busy = true;
      _error = null;
    });
    final app = context.read<AppState>();
    final lang = app.locale.languageCode;
    try {
      final res = await app.api.post('auth/otp/request', {'phone': phone}) as Map<String, dynamic>;
      if (!mounted) return;
      Navigator.of(context).push(MaterialPageRoute(
        builder: (_) => OtpScreen(phone: phone, sentTo: res['sent_to'] as String, resendIn: res['resend_in'] as int),
      ));
    } on ApiException catch (e) {
      if (mounted) setState(() => _error = e.status == 429 ? tr(lang, 'tooMany') : e.toString());
    } catch (_) {
      if (mounted) setState(() => _error = tr(lang, 'error'));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Hessa.purple,
      body: SafeArea(
        bottom: false,
        child: Column(
          children: [
            Stack(
              children: [
                // The dark navy shape from the design.
                PositionedDirectional(
                  end: -20,
                  top: -40,
                  child: Container(
                    width: 120,
                    height: 220,
                    decoration: const BoxDecoration(
                      color: Hessa.navy,
                      borderRadius: BorderRadius.vertical(bottom: Radius.circular(60)),
                    ),
                  ),
                ),
                Padding(
                  padding: const EdgeInsets.fromLTRB(24, 24, 24, 32),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const HessaLogo(color: Colors.white),
                      const SizedBox(height: 24),
                      Text(context.t('welcome'),
                          style: const TextStyle(color: Colors.white, fontSize: 34, fontWeight: FontWeight.w800, height: 1.15)),
                      const SizedBox(height: 16),
                      Text(context.t('welcomeSub'), style: const TextStyle(color: Colors.white, fontSize: 16)),
                    ],
                  ),
                ),
              ],
            ),
            Expanded(
              child: Container(
                width: double.infinity,
                decoration: const BoxDecoration(
                  color: Colors.white,
                  borderRadius: BorderRadius.vertical(top: Radius.circular(32)),
                ),
                child: SingleChildScrollView(
                  padding: const EdgeInsets.all(24),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      Text(context.t('signIn'), style: const TextStyle(fontSize: 26, fontWeight: FontWeight.w800)),
                      const SizedBox(height: 20),
                      Text(context.t('mobileNumber'), style: const TextStyle(fontWeight: FontWeight.w600)),
                      const SizedBox(height: 8),
                      TextField(
                        key: const Key('phone'),
                        controller: _phone,
                        keyboardType: TextInputType.phone,
                        textDirection: TextDirection.ltr,
                        autofillHints: const [AutofillHints.telephoneNumber],
                        inputFormatters: [FilteringTextInputFormatter.allow(RegExp(r'[0-9+ ]')), LengthLimitingTextInputFormatter(18)],
                        decoration: const InputDecoration(prefixIcon: Icon(Icons.phone_outlined), hintText: '0100 123 4567'),
                        onSubmitted: (_) => _send(),
                      ),
                      const SizedBox(height: 6),
                      Text(context.t('whatsappHint'), style: const TextStyle(color: Hessa.muted, fontSize: 12)),
                      ErrorBanner(_error),
                      const SizedBox(height: 24),
                      FilledButton(
                        onPressed: _busy ? null : _send,
                        child: _busy
                            ? const SizedBox(width: 22, height: 22, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                            : Text(context.t('sendCode')),
                      ),
                      const SizedBox(height: 20),
                      Row(children: [
                        const Expanded(child: Divider(color: Hessa.line)),
                        Padding(padding: const EdgeInsets.symmetric(horizontal: 12), child: Text(context.t('or'), style: const TextStyle(color: Hessa.muted))),
                        const Expanded(child: Divider(color: Hessa.line)),
                      ]),
                      const SizedBox(height: 20),
                      OutlinedButton(
                        onPressed: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const EmailLoginScreen())),
                        child: Text(context.t('signInEmail')),
                      ),
                    ],
                  ),
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
