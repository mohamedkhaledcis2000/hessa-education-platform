import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:provider/provider.dart';

import '../../l10n.dart';
import '../../services/api.dart';
import '../../state/app_state.dart';
import '../../theme.dart';
import '../../widgets/common.dart';
import 'choose_account_screen.dart';

class OtpScreen extends StatefulWidget {
  const OtpScreen({super.key, required this.phone, required this.sentTo, required this.resendIn});
  final String phone;
  final String sentTo;
  final int resendIn;

  @override
  State<OtpScreen> createState() => _OtpScreenState();
}

class _OtpScreenState extends State<OtpScreen> {
  final _code = TextEditingController();
  final _focus = FocusNode();
  Timer? _timer;
  late int _seconds;
  bool _busy = false;
  String? _error;

  @override
  void initState() {
    super.initState();
    _startTimer(widget.resendIn);
    _code.addListener(() {
      setState(() {});
      if (_code.text.length == 6) _verify();
    });
  }

  void _startTimer(int seconds) {
    _timer?.cancel();
    _seconds = seconds;
    _timer = Timer.periodic(const Duration(seconds: 1), (t) {
      if (!mounted) return;
      setState(() => _seconds = _seconds > 0 ? _seconds - 1 : 0);
      if (_seconds == 0) t.cancel();
    });
  }

  @override
  void dispose() {
    _timer?.cancel();
    _code.dispose();
    _focus.dispose();
    super.dispose();
  }

  Future<void> _resend() async {
    final app = context.read<AppState>();
    final lang = app.locale.languageCode;
    try {
      final res = await app.api.post('auth/otp/request', {'phone': widget.phone}) as Map<String, dynamic>;
      if (mounted) _startTimer(res['resend_in'] as int);
    } catch (_) {
      if (mounted) setState(() => _error = tr(lang, 'error'));
    }
  }

  Future<void> _verify() async {
    if (_busy || _code.text.length != 6) return;
    setState(() {
      _busy = true;
      _error = null;
    });
    final app = context.read<AppState>();
    final lang = app.locale.languageCode;
    final navigator = Navigator.of(context);
    try {
      final res = await app.api.post('auth/otp/verify', {'phone': widget.phone, 'code': _code.text}) as Map<String, dynamic>;
      final accounts = (res['accounts'] as List).cast<Map<String, dynamic>>();
      final ticket = res['ticket'] as String;
      if (accounts.length == 1) {
        final tokens = await app.api.post('auth/otp/select', {'ticket': ticket, 'account': accounts.first['id']});
        await app.completeSignIn(tokens as Map<String, dynamic>);
        navigator.popUntil((r) => r.isFirst);
      } else {
        navigator.push(MaterialPageRoute(builder: (_) => ChooseAccountScreen(ticket: ticket, accounts: accounts)));
      }
    } on ApiException catch (e) {
      if (!mounted) return;
      _code.clear();
      setState(() => _error = e.status == 429 ? tr(lang, 'tooMany') : tr(lang, 'invalidCode'));
    } catch (_) {
      if (mounted) setState(() => _error = tr(lang, 'error'));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final digits = _code.text;
    return Scaffold(
      appBar: AppBar(
        leading: Padding(
          padding: const EdgeInsets.all(8),
          child: IconButton.outlined(
            style: IconButton.styleFrom(side: const BorderSide(color: Hessa.line), backgroundColor: Colors.white),
            icon: const BackButtonIcon(),
            onPressed: () => Navigator.of(context).pop(),
          ),
        ),
      ),
      body: SafeArea(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const IconTile(icon: Icons.chat_bubble_outline, color: Hessa.green, background: Hessa.greenSoft, size: 72),
              const SizedBox(height: 24),
              Text(context.t('enterCode'), style: const TextStyle(fontSize: 30, fontWeight: FontWeight.w800, height: 1.2)),
              const SizedBox(height: 16),
              Text('${context.t('codeSent')} ${widget.sentTo}', style: const TextStyle(color: Hessa.muted, fontSize: 15)),
              TextButton(
                style: TextButton.styleFrom(padding: EdgeInsets.zero, foregroundColor: Hessa.purple),
                onPressed: () => Navigator.of(context).pop(),
                child: Text(context.t('changeNumber'), style: const TextStyle(fontWeight: FontWeight.w700)),
              ),
              const SizedBox(height: 16),
              // Six boxes drawn over one hidden field, so paste and SMS autofill work.
              GestureDetector(
                onTap: () => _focus.requestFocus(),
                child: Stack(
                  children: [
                    Opacity(
                      opacity: 0,
                      child: TextField(
                        key: const Key('otp'),
                        controller: _code,
                        focusNode: _focus,
                        autofocus: true,
                        keyboardType: TextInputType.number,
                        autofillHints: const [AutofillHints.oneTimeCode],
                        inputFormatters: [FilteringTextInputFormatter.digitsOnly, LengthLimitingTextInputFormatter(6)],
                      ),
                    ),
                    Directionality(
                      textDirection: TextDirection.ltr,
                      child: Row(
                        mainAxisAlignment: MainAxisAlignment.spaceBetween,
                        children: List.generate(6, (i) {
                          final active = i == digits.length;
                          return Container(
                            width: 48,
                            height: 60,
                            alignment: Alignment.center,
                            decoration: BoxDecoration(
                              color: Colors.white,
                              borderRadius: BorderRadius.circular(12),
                              border: Border.all(color: active ? Hessa.purple : Hessa.line, width: active ? 2 : 1),
                            ),
                            child: Text(i < digits.length ? digits[i] : '',
                                style: const TextStyle(fontSize: 26, fontWeight: FontWeight.w700)),
                          );
                        }),
                      ),
                    ),
                  ],
                ),
              ),
              const SizedBox(height: 20),
              Row(
                children: [
                  const Icon(Icons.schedule, size: 20, color: Hessa.muted),
                  const SizedBox(width: 8),
                  if (_seconds > 0)
                    Text('${context.t('resendIn')} 00:${_seconds.toString().padLeft(2, '0')}', style: const TextStyle(color: Hessa.muted))
                  else
                    TextButton(onPressed: _resend, child: Text(context.t('resend'))),
                ],
              ),
              ErrorBanner(_error),
              const Spacer(),
              FilledButton(
                onPressed: digits.length == 6 && !_busy ? _verify : null,
                child: _busy
                    ? const SizedBox(width: 22, height: 22, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                    : Text(context.t('verify')),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
