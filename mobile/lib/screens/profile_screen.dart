import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../l10n.dart';
import '../state/app_state.dart';
import '../theme.dart';
import '../widgets/common.dart';

class ProfileScreen extends StatelessWidget {
  const ProfileScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final app = context.watch<AppState>();
    final user = app.user ?? {};
    final name = '${user['full_name'] ?? ''}';
    final initials = name.split(' ').where((p) => p.isNotEmpty).take(2).map((p) => p[0]).join().toUpperCase();
    return ListView(
      padding: const EdgeInsets.all(20),
      children: [
        Text(context.t('profile'), style: const TextStyle(fontSize: 26, fontWeight: FontWeight.w800)),
        const SizedBox(height: 16),
        HCard(
          child: Row(children: [
            CircleAvatar(
              radius: 30,
              backgroundColor: Hessa.purpleSoft,
              child: Text(initials, style: const TextStyle(color: Hessa.purple, fontWeight: FontWeight.w800, fontSize: 20)),
            ),
            const SizedBox(width: 14),
            Expanded(
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Text(name, style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w700)),
                Text('${context.t(app.role)} · ${user['phone'] ?? ''}', style: const TextStyle(color: Hessa.muted)),
              ]),
            ),
          ]),
        ),
        const SizedBox(height: 16),
        HCard(
          padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 4),
          child: Column(children: [
            ListTile(
              contentPadding: EdgeInsets.zero,
              leading: const Icon(Icons.language),
              title: Text(context.t('language')),
              trailing: SegmentedButton<String>(
                segments: const [ButtonSegment(value: 'ar', label: Text('ع')), ButtonSegment(value: 'en', label: Text('En'))],
                selected: {app.locale.languageCode},
                onSelectionChanged: (s) => context.read<AppState>().setLanguage(s.first),
              ),
            ),
            const Divider(color: Hessa.line),
            ListTile(
              contentPadding: EdgeInsets.zero,
              leading: const Icon(Icons.swap_horiz),
              title: Text(context.t('switchAccount')),
              // Signing in again with the same number shows every linked account.
              onTap: () => context.read<AppState>().signOut(),
            ),
            const Divider(color: Hessa.line),
            ListTile(
              contentPadding: EdgeInsets.zero,
              leading: const Icon(Icons.logout, color: Hessa.red),
              title: Text(context.t('logout'), style: const TextStyle(color: Hessa.red)),
              onTap: () => context.read<AppState>().signOut(),
            ),
          ]),
        ),
      ],
    );
  }
}
