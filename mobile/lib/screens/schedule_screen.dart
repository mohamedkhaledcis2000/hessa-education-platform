import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../l10n.dart';
import '../services/api.dart';
import '../state/app_state.dart';
import '../widgets/common.dart';
import 'home_screens.dart';

/// The next two weeks of sessions (student, teacher and staff).
class ScheduleScreen extends StatelessWidget {
  const ScheduleScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final api = context.read<AppState>().api;
    final today = DateTime.now();
    String iso(DateTime d) => d.toIso8601String().substring(0, 10);
    return Loader<List<Map<String, dynamic>>>(
      load: () async => Api.rows(await api.get('sessions', query: {
        'date__gte': iso(today),
        'date__lte': iso(today.add(const Duration(days: 14))),
        'page_size': 200,
      })),
      builder: (context, sessions, reload) => ListView(
        padding: const EdgeInsets.all(20),
        children: [
          Text(context.t('schedule'), style: const TextStyle(fontSize: 26, fontWeight: FontWeight.w800)),
          const SizedBox(height: 12),
          if (sessions.isEmpty) const EmptyState(),
          for (final s in sessions) SessionTile(session: s),
        ],
      ),
    );
  }
}
