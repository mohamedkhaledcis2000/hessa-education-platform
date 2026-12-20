import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../l10n.dart';
import '../services/api.dart';
import '../state/app_state.dart';
import '../theme.dart';
import '../widgets/common.dart';
import 'home_screens.dart';

/// Parent: check-in history for each child.
class ChildAttendanceScreen extends StatefulWidget {
  const ChildAttendanceScreen({super.key});

  @override
  State<ChildAttendanceScreen> createState() => _ChildAttendanceScreenState();
}

class _ChildAttendanceScreenState extends State<ChildAttendanceScreen> {
  int? _child;

  @override
  Widget build(BuildContext context) {
    final app = context.watch<AppState>();
    final kids = app.students;
    final child = _child ?? (kids.isNotEmpty ? kids.first['id'] as int : null);
    return Loader<List<Map<String, dynamic>>>(
      key: ValueKey(child),
      load: () async => Api.rows(await app.api.get('attendance', query: {'student': child, 'page_size': 100})),
      builder: (context, rows, reload) => ListView(
        padding: const EdgeInsets.all(20),
        children: [
          Text(context.t('attendance'), style: const TextStyle(fontSize: 26, fontWeight: FontWeight.w800)),
          ChildPicker(selected: child, onChanged: (id) => setState(() => _child = id)),
          const SizedBox(height: 12),
          if (rows.isEmpty) const EmptyState(),
          for (final a in rows)
            Padding(
              padding: const EdgeInsets.only(bottom: 10),
              child: HCard(
                child: Row(children: [
                  Expanded(
                    child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                      Text('${a['group_name']}', style: const TextStyle(fontWeight: FontWeight.w700)),
                      Text(
                        '${fmtDate(a['date'] as String?)}'
                        '${a['check_in_time'] != null ? ' · ${fmtDateTime(a['check_in_time'] as String?).split(' ').last}' : ''}',
                        style: const TextStyle(color: Hessa.muted, fontSize: 13),
                      ),
                    ]),
                  ),
                  StatusChip(a['status'] as String?),
                ]),
              ),
            ),
        ],
      ),
    );
  }
}

/// Teacher: one tap per student, then save. Parents of absent students are alerted.
class TakeAttendanceScreen extends StatefulWidget {
  const TakeAttendanceScreen({super.key, required this.sessionId});
  final int sessionId;

  @override
  State<TakeAttendanceScreen> createState() => _TakeAttendanceScreenState();
}

class _TakeAttendanceScreenState extends State<TakeAttendanceScreen> {
  final Map<int, String> _edits = {};
  bool _busy = false;
  String? _message;
  int _version = 0;

  static const _statuses = ['present', 'late', 'absent', 'excused'];
  static const _colors = {'present': Hessa.green, 'late': Hessa.amber, 'absent': Hessa.red, 'excused': Hessa.muted};

  Future<void> _save(Api api, Map<int, String?> marks, String lang) async {
    setState(() {
      _busy = true;
      _message = null;
    });
    try {
      final records = [
        for (final e in marks.entries)
          if (e.value != null) {'student': e.key, 'status': e.value}
      ];
      await api.post('sessions/${widget.sessionId}/attendance', {'records': records});
      if (!mounted) return;
      setState(() {
        _edits.clear();
        _version++;
        _message = tr(lang, 'saved');
      });
    } catch (e) {
      if (mounted) setState(() => _message = e is ApiException ? e.toString() : tr(lang, 'error'));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final app = context.watch<AppState>();
    return Scaffold(
      appBar: AppBar(title: Text(context.t('takeAttendance'))),
      body: Loader<Map<String, dynamic>>(
        key: ValueKey(_version),
        load: () async => await app.api.get('sessions/${widget.sessionId}/attendance') as Map<String, dynamic>,
        builder: (context, data, reload) {
          final session = data['session'] as Map<String, dynamic>;
          final roster = (data['roster'] as List).cast<Map<String, dynamic>>();
          final marks = <int, String?>{
            for (final r in roster) r['student'] as int: _edits[r['student']] ?? r['status'] as String?,
          };
          return ListView(
            padding: const EdgeInsets.all(20),
            children: [
              Text('${session['group_name']}', style: const TextStyle(fontSize: 22, fontWeight: FontWeight.w800)),
              Text('${session['date']} · ${hhmm(session['start_time'] as String?)} · ${session['room_name'] ?? ''}',
                  style: const TextStyle(color: Hessa.muted)),
              const SizedBox(height: 12),
              OutlinedButton.icon(
                onPressed: () => setState(() {
                  for (final r in roster) {
                    _edits[r['student'] as int] = 'present';
                  }
                }),
                icon: const Icon(Icons.done_all),
                label: Text(context.t('allPresent')),
              ),
              const SizedBox(height: 12),
              if (roster.isEmpty) const EmptyState(),
              for (final r in roster)
                Padding(
                  padding: const EdgeInsets.only(bottom: 10),
                  child: HCard(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text('${r['student_name']}', style: const TextStyle(fontWeight: FontWeight.w700)),
                        const SizedBox(height: 8),
                        Wrap(
                          spacing: 6,
                          runSpacing: 6,
                          children: [
                            for (final s in _statuses)
                              ChoiceChip(
                                label: Text(context.t(s)),
                                selected: marks[r['student']] == s,
                                selectedColor: _colors[s],
                                showCheckmark: false,
                                labelStyle: TextStyle(
                                  color: marks[r['student']] == s ? Colors.white : Hessa.ink,
                                  fontWeight: FontWeight.w600,
                                ),
                                onSelected: (_) => setState(() {
                                  _message = null;
                                  _edits[r['student'] as int] = s;
                                }),
                              ),
                          ],
                        ),
                      ],
                    ),
                  ),
                ),
              if (_message != null)
                Padding(
                  padding: const EdgeInsets.only(top: 8),
                  child: Text(_message!, style: const TextStyle(color: Hessa.green, fontWeight: FontWeight.w700)),
                ),
              const SizedBox(height: 12),
              FilledButton(
                onPressed: _busy ? null : () => _save(app.api, marks, app.locale.languageCode),
                child: Text(context.t('save')),
              ),
            ],
          );
        },
      ),
    );
  }
}
