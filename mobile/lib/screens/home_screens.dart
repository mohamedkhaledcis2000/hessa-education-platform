import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../l10n.dart';
import '../services/api.dart';
import '../state/app_state.dart';
import '../theme.dart';
import '../widgets/common.dart';
import 'attendance_screens.dart';
import 'notifications_screen.dart';
import 'tasks_screens.dart';

class _Header extends StatelessWidget {
  const _Header();

  @override
  Widget build(BuildContext context) {
    final user = context.watch<AppState>().user ?? {};
    return Padding(
      padding: const EdgeInsets.only(bottom: 8),
      child: Row(
        children: [
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const HessaLogo(size: 26),
                const SizedBox(height: 12),
                Text('${user['full_name'] ?? ''}', style: const TextStyle(fontSize: 24, fontWeight: FontWeight.w800)),
                Text(context.t('${user['role'] ?? ''}'), style: const TextStyle(color: Hessa.muted)),
              ],
            ),
          ),
          IconButton.filledTonal(
            icon: const Icon(Icons.notifications_none),
            onPressed: () => Navigator.of(context).push(MaterialPageRoute(builder: (_) => const NotificationsScreen())),
          ),
        ],
      ),
    );
  }
}

/// Child switcher for parents with more than one child.
class ChildPicker extends StatelessWidget {
  const ChildPicker({super.key, required this.selected, required this.onChanged});
  final int? selected;
  final ValueChanged<int> onChanged;

  @override
  Widget build(BuildContext context) {
    final kids = context.watch<AppState>().students;
    if (kids.length < 2) return const SizedBox.shrink();
    return Padding(
      padding: const EdgeInsets.only(top: 8),
      child: Wrap(
        spacing: 8,
        children: [
          for (final k in kids)
            ChoiceChip(
              label: Text('${k['name']}'),
              selected: selected == k['id'],
              selectedColor: Hessa.purple,
              labelStyle: TextStyle(color: selected == k['id'] ? Colors.white : Hessa.ink, fontWeight: FontWeight.w600),
              onSelected: (_) => onChanged(k['id'] as int),
            ),
        ],
      ),
    );
  }
}

/// Home for students and parents: tasks, attendance, fees and next sessions.
class FamilyHome extends StatefulWidget {
  const FamilyHome({super.key});

  @override
  State<FamilyHome> createState() => _FamilyHomeState();
}

class _FamilyHomeState extends State<FamilyHome> {
  int? _child;

  Future<Map<String, dynamic>> _load(Api api, int? child) async {
    final today = DateTime.now().toIso8601String().substring(0, 10);
    final results = await Future.wait([
      api.get('assignments'),
      api.get('sessions', query: {'date__gte': today, 'ordering': 'date'}),
      api.get('attendance', query: {'student': child}),
      api.get('invoices', query: {'student': child}),
    ]);
    return {
      'tasks': Api.rows(results[0]),
      'sessions': Api.rows(results[1]),
      'attendance': Api.rows(results[2]),
      'invoices': Api.rows(results[3]),
    };
  }

  @override
  Widget build(BuildContext context) {
    final app = context.watch<AppState>();
    final kids = app.students;
    final child = _child ?? (kids.isNotEmpty ? kids.first['id'] as int : null);
    final unit = context.t('egp');
    return Loader<Map<String, dynamic>>(
      key: ValueKey(child),
      load: () => _load(app.api, child),
      builder: (context, data, reload) {
        final tasks = (data['tasks'] as List<Map<String, dynamic>>)
            .map((a) => {...a, 'mine': (a['my_status'] as Map?)?['$child']})
            .toList();
        final todo = tasks.where((a) => (a['mine'] as Map?)?['status'] == 'not_started').length;
        final att = data['attendance'] as List<Map<String, dynamic>>;
        final present = att.where((a) => a['status'] == 'present' || a['status'] == 'late').length;
        final due = (data['invoices'] as List<Map<String, dynamic>>)
            .where((i) => i['status'] == 'unpaid' || i['status'] == 'partial')
            .fold<double>(0, (s, i) => s + (double.tryParse('${i['balance']}') ?? 0));
        return ListView(
          padding: const EdgeInsets.all(20),
          children: [
            const _Header(),
            ChildPicker(selected: child, onChanged: (id) => setState(() => _child = id)),
            const SizedBox(height: 12),
            GridView.count(
              crossAxisCount: 2,
              shrinkWrap: true,
              physics: const NeverScrollableScrollPhysics(),
              mainAxisSpacing: 12,
              crossAxisSpacing: 12,
              childAspectRatio: 1.25,
              children: [
                StatBox(label: context.t('pendingTasks'), value: '$todo', icon: Icons.assignment_outlined, color: Hessa.purple, background: Hessa.purpleSoft),
                StatBox(
                  label: context.t('attendanceRate'),
                  value: att.isEmpty ? '—' : '${(100 * present / att.length).round()}%',
                  icon: Icons.fact_check_outlined, color: Hessa.green, background: Hessa.greenSoft,
                ),
                StatBox(label: context.t('feesDue'), value: money(due, unit), icon: Icons.account_balance_wallet_outlined, color: Hessa.amber, background: Hessa.amberSoft),
                StatBox(
                  label: context.t('missed'),
                  value: '${tasks.where((a) => (a['mine'] as Map?)?['status'] == 'missed').length}',
                  icon: Icons.warning_amber_outlined, color: Hessa.red, background: Hessa.redSoft,
                ),
              ],
            ),
            SectionTitle(context.t('tasks')),
            if (tasks.isEmpty) const EmptyState(),
            for (final a in tasks.take(4)) TaskTile(task: a, studentId: child),
            SectionTitle(context.t('upcoming')),
            if ((data['sessions'] as List).isEmpty) const EmptyState(),
            for (final s in (data['sessions'] as List<Map<String, dynamic>>).take(5)) SessionTile(session: s),
          ],
        );
      },
    );
  }
}

class SessionTile extends StatelessWidget {
  const SessionTile({super.key, required this.session, this.onTap});
  final Map<String, dynamic> session;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    final s = session;
    return Padding(
      padding: const EdgeInsets.only(bottom: 10),
      child: HCard(
        onTap: onTap,
        child: Row(
          children: [
            Container(
              width: 56,
              padding: const EdgeInsets.symmetric(vertical: 8),
              decoration: BoxDecoration(color: Hessa.purpleSoft, borderRadius: BorderRadius.circular(12)),
              child: Column(children: [
                Text(fmtDate(s['date'] as String?), style: const TextStyle(fontSize: 12, color: Hessa.purple, fontWeight: FontWeight.w700)),
                Text(hhmm(s['start_time'] as String?), style: const TextStyle(fontWeight: FontWeight.w800)),
              ]),
            ),
            const SizedBox(width: 14),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text('${s['group_name']}', style: const TextStyle(fontWeight: FontWeight.w700)),
                  Text(
                    [s['teacher_name'], s['room_name']].where((v) => v != null && '$v'.isNotEmpty).join(' · '),
                    style: const TextStyle(color: Hessa.muted, fontSize: 13),
                  ),
                ],
              ),
            ),
            StatusChip(s['status'] as String?),
          ],
        ),
      ),
    );
  }
}

/// Teacher home: today's sessions, one tap to take attendance.
class TeacherHome extends StatelessWidget {
  const TeacherHome({super.key});

  @override
  Widget build(BuildContext context) {
    final api = context.read<AppState>().api;
    return Loader<List<Map<String, dynamic>>>(
      load: () async => Api.rows(await api.get('sessions/today')),
      builder: (context, sessions, reload) => ListView(
        padding: const EdgeInsets.all(20),
        children: [
          const _Header(),
          SectionTitle(context.t('today')),
          if (sessions.isEmpty) const EmptyState(),
          for (final s in sessions)
            SessionTile(
              session: s,
              onTap: s['status'] == 'cancelled'
                  ? null
                  : () => Navigator.of(context)
                      .push(MaterialPageRoute(builder: (_) => TakeAttendanceScreen(sessionId: s['id'] as int)))
                      .then((_) => reload()),
            ),
        ],
      ),
    );
  }
}

/// Owner / reception on mobile: the key numbers. The full tools are on the web dashboard.
class StaffHome extends StatelessWidget {
  const StaffHome({super.key});

  @override
  Widget build(BuildContext context) {
    final api = context.read<AppState>().api;
    final unit = context.t('egp');
    return Loader<List<dynamic>>(
      load: () => Future.wait([api.get('reports/dashboard'), api.get('sessions/today')]),
      builder: (context, data, reload) {
        final d = data[0] as Map<String, dynamic>;
        final sessions = Api.rows(data[1]);
        return ListView(
          padding: const EdgeInsets.all(20),
          children: [
            const _Header(),
            GridView.count(
              crossAxisCount: 2,
              shrinkWrap: true,
              physics: const NeverScrollableScrollPhysics(),
              mainAxisSpacing: 12,
              crossAxisSpacing: 12,
              childAspectRatio: 1.25,
              children: [
                StatBox(label: 'Students', value: '${d['students']}', icon: Icons.school_outlined, color: Hessa.purple, background: Hessa.purpleSoft),
                StatBox(label: 'Cash today', value: money(d['cash_today'], unit), icon: Icons.payments_outlined, color: Hessa.green, background: Hessa.greenSoft),
                StatBox(label: 'Overdue', value: money(d['overdue_amount'], unit), icon: Icons.warning_amber_outlined, color: Hessa.red, background: Hessa.redSoft),
                StatBox(
                  label: context.t('attendanceRate'),
                  value: d['attendance_rate_30d'] == null ? '—' : '${d['attendance_rate_30d']}%',
                  icon: Icons.fact_check_outlined, color: Hessa.amber, background: Hessa.amberSoft,
                ),
              ],
            ),
            SectionTitle(context.t('today')),
            if (sessions.isEmpty) const EmptyState(),
            for (final s in sessions)
              SessionTile(
                session: s,
                onTap: () => Navigator.of(context)
                    .push(MaterialPageRoute(builder: (_) => TakeAttendanceScreen(sessionId: s['id'] as int))),
              ),
          ],
        );
      },
    );
  }
}
