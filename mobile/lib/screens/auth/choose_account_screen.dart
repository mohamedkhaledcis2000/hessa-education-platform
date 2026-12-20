import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../l10n.dart';
import '../../state/app_state.dart';
import '../../theme.dart';
import '../../widgets/common.dart';

/// "How would you like to continue?" – one mobile number can be a parent,
/// a student and a teacher at the same time.
class ChooseAccountScreen extends StatefulWidget {
  const ChooseAccountScreen({super.key, required this.ticket, required this.accounts});
  final String ticket;
  final List<Map<String, dynamic>> accounts;

  @override
  State<ChooseAccountScreen> createState() => _ChooseAccountScreenState();
}

class _ChooseAccountScreenState extends State<ChooseAccountScreen> {
  int? _busyId;
  String? _error;

  static const _look = {
    'student': (Icons.person_outline, Color(0xFFD9467A), Hessa.pinkSoft),
    'parent': (Icons.group_outlined, Hessa.amber, Hessa.amberSoft),
    'teacher': (Icons.desktop_windows_outlined, Hessa.green, Hessa.greenSoft),
  };

  Future<void> _pick(Map<String, dynamic> account) async {
    setState(() {
      _busyId = account['id'] as int;
      _error = null;
    });
    final app = context.read<AppState>();
    final lang = app.locale.languageCode;
    final navigator = Navigator.of(context);
    try {
      final tokens = await app.api.post('auth/otp/select', {'ticket': widget.ticket, 'account': account['id']});
      await app.completeSignIn(tokens as Map<String, dynamic>);
      navigator.popUntil((r) => r.isFirst);
    } catch (_) {
      if (mounted) setState(() => _error = tr(lang, 'error'));
    } finally {
      if (mounted) setState(() => _busyId = null);
    }
  }

  @override
  Widget build(BuildContext context) {
    final name = widget.accounts.first['name'] as String? ?? '';
    final initials = name.split(' ').where((p) => p.isNotEmpty).take(2).map((p) => p[0]).join().toUpperCase();
    return Scaffold(
      body: SafeArea(
        child: ListView(
          padding: const EdgeInsets.all(24),
          children: [
            HCard(
              child: Row(
                children: [
                  CircleAvatar(
                    radius: 28,
                    backgroundColor: Hessa.purpleSoft,
                    child: Text(initials, style: const TextStyle(color: Hessa.purple, fontWeight: FontWeight.w700, fontSize: 18)),
                  ),
                  const SizedBox(width: 14),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(name, style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w700)),
                        const Row(children: [
                          Icon(Icons.check_circle_outline, color: Hessa.green, size: 18),
                          SizedBox(width: 4),
                          Text('WhatsApp ✓', style: TextStyle(color: Hessa.muted)),
                        ]),
                      ],
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 28),
            Text(context.t('howContinue'), style: const TextStyle(fontSize: 30, fontWeight: FontWeight.w800, height: 1.2)),
            const SizedBox(height: 12),
            Text(context.t('linkedTo').replaceAll('{n}', '${widget.accounts.length}'), style: const TextStyle(color: Hessa.muted)),
            const SizedBox(height: 24),
            for (final a in widget.accounts) ...[
              _AccountCard(
                account: a,
                look: _look[a['role']] ?? (Icons.badge_outlined, Hessa.purple, Hessa.purpleSoft),
                busy: _busyId == a['id'],
                onTap: _busyId == null ? () => _pick(a) : null,
              ),
              const SizedBox(height: 14),
            ],
            ErrorBanner(_error),
          ],
        ),
      ),
    );
  }
}

class _AccountCard extends StatelessWidget {
  const _AccountCard({required this.account, required this.look, required this.busy, this.onTap});
  final Map<String, dynamic> account;
  final (IconData, Color, Color) look;
  final bool busy;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    final role = account['role'] as String;
    final detail = (account['detail'] as String?) ?? '';
    final subtitle = role == 'student'
        ? context.t('studentDesc')
        : role == 'teacher'
            ? '$detail · ${context.t('teacherDesc')}'
            : detail;
    return HCard(
      selected: busy,
      onTap: onTap,
      padding: const EdgeInsets.all(18),
      child: Row(
        children: [
          IconTile(icon: look.$1, color: look.$2, background: look.$3, size: 64),
          const SizedBox(width: 16),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(context.t(role), style: const TextStyle(fontSize: 20, fontWeight: FontWeight.w700)),
                if (subtitle.isNotEmpty) Text(subtitle, style: const TextStyle(color: Hessa.muted)),
              ],
            ),
          ),
          if (busy) const SizedBox(width: 22, height: 22, child: CircularProgressIndicator(strokeWidth: 2)),
        ],
      ),
    );
  }
}
