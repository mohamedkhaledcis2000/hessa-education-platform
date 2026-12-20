import 'dart:io';

import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';
import 'package:provider/provider.dart';

import '../l10n.dart';
import '../services/api.dart';
import '../state/app_state.dart';
import '../theme.dart';
import '../widgets/common.dart';
import 'home_screens.dart';

/// Tasks list. Students and parents see their own status per task;
/// teachers see their groups' tasks and can add new ones.
class TasksScreen extends StatefulWidget {
  const TasksScreen({super.key});

  @override
  State<TasksScreen> createState() => _TasksScreenState();
}

class _TasksScreenState extends State<TasksScreen> {
  String _filter = 'all';
  int? _child;
  int _version = 0;

  @override
  Widget build(BuildContext context) {
    final app = context.watch<AppState>();
    final isTeacher = app.role == 'teacher' || app.role == 'owner' || app.role == 'admin';
    final kids = app.students;
    final child = _child ?? (kids.isNotEmpty ? kids.first['id'] as int : null);
    return Scaffold(
      backgroundColor: Hessa.canvas,
      floatingActionButton: isTeacher
          ? FloatingActionButton(
              backgroundColor: Hessa.purple,
              foregroundColor: Colors.white,
              onPressed: () async {
                final created = await Navigator.of(context)
                    .push<bool>(MaterialPageRoute(builder: (_) => const NewTaskScreen()));
                if (created == true) setState(() => _version++);
              },
              child: const Icon(Icons.add),
            )
          : null,
      body: Loader<List<Map<String, dynamic>>>(
        key: ValueKey('$_version-$child'),
        load: () async => Api.rows(await app.api.get('assignments', query: {'page_size': 100})),
        builder: (context, all, reload) {
          var tasks = all;
          if (!isTeacher) {
            tasks = all.map((a) => {...a, 'mine': (a['my_status'] as Map?)?['$child']}).toList();
            String? st(Map a) => (a['mine'] as Map?)?['status'] as String?;
            if (_filter == 'todo') tasks = tasks.where((a) => st(a) == 'not_started').toList();
            if (_filter == 'submitted') tasks = tasks.where((a) => st(a) == 'submitted' || st(a) == 'late').toList();
            if (_filter == 'graded') tasks = tasks.where((a) => st(a) == 'graded').toList();
          }
          return ListView(
            padding: const EdgeInsets.all(20),
            children: [
              Text(context.t('tasks'), style: const TextStyle(fontSize: 26, fontWeight: FontWeight.w800)),
              if (!isTeacher) ...[
                ChildPicker(selected: child, onChanged: (id) => setState(() => _child = id)),
                const SizedBox(height: 8),
                SingleChildScrollView(
                  scrollDirection: Axis.horizontal,
                  child: Row(children: [
                    for (final f in const ['all', 'todo', 'submitted', 'graded'])
                      Padding(
                        padding: const EdgeInsetsDirectional.only(end: 8),
                        child: ChoiceChip(
                          label: Text(context.t(f == 'todo' ? 'toDo' : f)),
                          selected: _filter == f,
                          onSelected: (_) => setState(() => _filter = f),
                        ),
                      ),
                  ]),
                ),
              ],
              const SizedBox(height: 12),
              if (tasks.isEmpty) const EmptyState(),
              for (final a in tasks)
                TaskTile(task: a, studentId: child, teacherView: isTeacher, onChanged: reload),
            ],
          );
        },
      ),
    );
  }
}

class TaskTile extends StatelessWidget {
  const TaskTile({super.key, required this.task, this.studentId, this.teacherView = false, this.onChanged});
  final Map<String, dynamic> task;
  final int? studentId;
  final bool teacherView;
  final VoidCallback? onChanged;

  @override
  Widget build(BuildContext context) {
    final mine = task['mine'] as Map?;
    return Padding(
      padding: const EdgeInsets.only(bottom: 10),
      child: HCard(
        onTap: () async {
          await Navigator.of(context).push(MaterialPageRoute(
            builder: (_) => teacherView
                ? SubmissionsScreen(task: task)
                : TaskDetailScreen(taskId: task['id'] as int, studentId: studentId),
          ));
          onChanged?.call();
        },
        child: Row(
          children: [
            const IconTile(icon: Icons.assignment_outlined, color: Hessa.purple, background: Hessa.purpleSoft, size: 48),
            const SizedBox(width: 14),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text('${task['title']}', style: const TextStyle(fontWeight: FontWeight.w700)),
                  Text('${task['subject_name'] ?? task['group_name']} · ${context.t('dueAt')} ${fmtDateTime(task['due_at'] as String?)}',
                      style: const TextStyle(color: Hessa.muted, fontSize: 13)),
                ],
              ),
            ),
            if (teacherView)
              Text('${task['submitted_count']}', style: const TextStyle(fontWeight: FontWeight.w800, color: Hessa.purple))
            else
              StatusChip(mine?['status'] as String?),
          ],
        ),
      ),
    );
  }
}

/// One task for a student (can submit) or a parent (sees status and grade).
class TaskDetailScreen extends StatefulWidget {
  const TaskDetailScreen({super.key, required this.taskId, this.studentId});
  final int taskId;
  final int? studentId;

  @override
  State<TaskDetailScreen> createState() => _TaskDetailScreenState();
}

class _TaskDetailScreenState extends State<TaskDetailScreen> {
  final _answer = TextEditingController();
  File? _photo;
  bool _busy = false;
  String? _error;
  int _version = 0;

  @override
  void dispose() {
    _answer.dispose();
    super.dispose();
  }

  Future<void> _pick(ImageSource source) async {
    final x = await ImagePicker().pickImage(source: source, maxWidth: 2000, imageQuality: 80);
    if (x != null) setState(() => _photo = File(x.path));
  }

  Future<void> _submit(Api api, String lang) async {
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      await api.upload('assignments/${widget.taskId}/submit', {'text_answer': _answer.text}, file: _photo);
      if (!mounted) return;
      setState(() {
        _photo = null;
        _answer.clear();
        _version++;
      });
    } on ApiException catch (e) {
      if (mounted) setState(() => _error = e.toString());
    } catch (_) {
      if (mounted) setState(() => _error = tr(lang, 'error'));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final app = context.watch<AppState>();
    final lang = app.locale.languageCode;
    return Scaffold(
      appBar: AppBar(),
      body: Loader<Map<String, dynamic>>(
        key: ValueKey(_version),
        load: () async => await app.api.get('assignments/${widget.taskId}') as Map<String, dynamic>,
        builder: (context, a, reload) {
          final mine = (a['my_status'] as Map?)?['${widget.studentId}'] as Map?;
          final status = mine?['status'] as String?;
          final canSubmit = app.role == 'student' && status != 'graded';
          return ListView(
            padding: const EdgeInsets.all(20),
            children: [
              Text('${a['title']}', style: const TextStyle(fontSize: 24, fontWeight: FontWeight.w800)),
              const SizedBox(height: 6),
              Text('${a['group_name']} · ${context.t('dueAt')} ${fmtDateTime(a['due_at'] as String?)}',
                  style: const TextStyle(color: Hessa.muted)),
              const SizedBox(height: 12),
              Row(children: [
                StatusChip(status),
                const SizedBox(width: 10),
                if (mine?['grade'] != null)
                  Text('${context.t('grade')}: ${mine!['grade']}/${a['max_grade']}', style: const TextStyle(fontWeight: FontWeight.w800)),
              ]),
              SectionTitle(context.t('instructions')),
              HCard(child: Text('${a['instructions'] ?? '—'}')),
              if ((mine?['feedback'] as String?)?.isNotEmpty ?? false) ...[
                SectionTitle(context.t('feedback')),
                HCard(child: Text('${mine!['feedback']}')),
              ],
              if (canSubmit) ...[
                SectionTitle(context.t('submit')),
                TextField(
                  controller: _answer,
                  maxLines: 4,
                  decoration: InputDecoration(hintText: context.t('yourAnswer')),
                ),
                const SizedBox(height: 12),
                if (_photo != null)
                  ClipRRect(borderRadius: BorderRadius.circular(12), child: Image.file(_photo!, height: 180, fit: BoxFit.cover)),
                Row(children: [
                  Expanded(
                    child: OutlinedButton.icon(
                      onPressed: () => _pick(ImageSource.camera),
                      icon: const Icon(Icons.photo_camera_outlined),
                      label: Text(context.t('addPhoto')),
                    ),
                  ),
                  const SizedBox(width: 10),
                  IconButton.outlined(onPressed: () => _pick(ImageSource.gallery), icon: const Icon(Icons.photo_library_outlined)),
                ]),
                ErrorBanner(_error),
                const SizedBox(height: 16),
                FilledButton(
                  onPressed: _busy ? null : () => _submit(app.api, lang),
                  child: _busy
                      ? const SizedBox(width: 22, height: 22, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                      : Text(context.t('submit')),
                ),
              ],
            ],
          );
        },
      ),
    );
  }
}

/// Teacher: who submitted, and grading with feedback.
class SubmissionsScreen extends StatelessWidget {
  const SubmissionsScreen({super.key, required this.task});
  final Map<String, dynamic> task;

  Future<void> _grade(BuildContext context, Api api, Map<String, dynamic> row, VoidCallback reload) async {
    final sub = row['submission'] as Map<String, dynamic>;
    final grade = TextEditingController(text: sub['grade']?.toString() ?? '');
    final feedback = TextEditingController(text: '${sub['feedback'] ?? ''}');
    final ok = await showModalBottomSheet<bool>(
      context: context,
      isScrollControlled: true,
      builder: (ctx) => Padding(
        padding: EdgeInsets.fromLTRB(20, 20, 20, MediaQuery.of(ctx).viewInsets.bottom + 20),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text('${row['student_name']}', style: const TextStyle(fontSize: 20, fontWeight: FontWeight.w800)),
            if ('${sub['text_answer'] ?? ''}'.isNotEmpty)
              Padding(padding: const EdgeInsets.only(top: 10), child: HCard(child: Text('${sub['text_answer']}'))),
            if (sub['file'] != null)
              const Padding(
                padding: EdgeInsets.only(top: 8),
                child: Row(children: [Icon(Icons.attach_file, color: Hessa.purple), Text(' 📎')]),
              ),
            const SizedBox(height: 12),
            TextField(
              controller: grade,
              keyboardType: const TextInputType.numberWithOptions(decimal: true),
              decoration: InputDecoration(labelText: '${ctx.t('grade')} / ${task['max_grade']}'),
            ),
            const SizedBox(height: 12),
            TextField(controller: feedback, maxLines: 3, decoration: InputDecoration(labelText: ctx.t('feedback'))),
            const SizedBox(height: 16),
            FilledButton(onPressed: () => Navigator.pop(ctx, true), child: Text(ctx.t('save'))),
          ],
        ),
      ),
    );
    if (ok == true) {
      await api.post('submissions/${sub['id']}/grade', {'grade': grade.text, 'feedback': feedback.text});
      reload();
    }
    grade.dispose();
    feedback.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final api = context.read<AppState>().api;
    return Scaffold(
      appBar: AppBar(title: Text('${task['title']}')),
      body: Loader<List<dynamic>>(
        load: () async => await api.get('assignments/${task['id']}/submissions') as List<dynamic>,
        builder: (context, rows, reload) => ListView(
          padding: const EdgeInsets.all(20),
          children: [
            Text(context.t('submissions'), style: const TextStyle(fontSize: 22, fontWeight: FontWeight.w800)),
            const SizedBox(height: 12),
            if (rows.isEmpty) const EmptyState(),
            for (final r in rows.cast<Map<String, dynamic>>())
              Padding(
                padding: const EdgeInsets.only(bottom: 10),
                child: HCard(
                  onTap: r['submission'] == null ? null : () => _grade(context, api, r, reload),
                  child: Row(children: [
                    Expanded(child: Text('${r['student_name']}', style: const TextStyle(fontWeight: FontWeight.w700))),
                    if ((r['submission'] as Map?)?['grade'] != null)
                      Padding(
                        padding: const EdgeInsetsDirectional.only(end: 10),
                        child: Text('${(r['submission'] as Map)['grade']}/${task['max_grade']}',
                            style: const TextStyle(fontWeight: FontWeight.w800)),
                      ),
                    StatusChip(r['status'] as String?),
                  ]),
                ),
              ),
          ],
        ),
      ),
    );
  }
}

/// Teacher: post a new task to one of their groups.
class NewTaskScreen extends StatefulWidget {
  const NewTaskScreen({super.key});

  @override
  State<NewTaskScreen> createState() => _NewTaskScreenState();
}

class _NewTaskScreenState extends State<NewTaskScreen> {
  final _title = TextEditingController();
  final _instructions = TextEditingController();
  final _maxGrade = TextEditingController(text: '10');
  int? _group;
  DateTime _due = DateTime.now().add(const Duration(days: 3));
  bool _busy = false;
  String? _error;

  @override
  void dispose() {
    _title.dispose();
    _instructions.dispose();
    _maxGrade.dispose();
    super.dispose();
  }

  Future<void> _pickDue() async {
    final d = await showDatePicker(
      context: context,
      initialDate: _due,
      firstDate: DateTime.now(),
      lastDate: DateTime.now().add(const Duration(days: 365)),
    );
    if (d == null || !mounted) return;
    final t = await showTimePicker(context: context, initialTime: const TimeOfDay(hour: 22, minute: 0));
    if (!mounted) return;
    setState(() => _due = DateTime(d.year, d.month, d.day, t?.hour ?? 22, t?.minute ?? 0));
  }

  Future<void> _save(Api api, String lang) async {
    if (_group == null || _title.text.trim().isEmpty) return;
    setState(() {
      _busy = true;
      _error = null;
    });
    final navigator = Navigator.of(context);
    try {
      await api.post('assignments', {
        'group': _group,
        'title': _title.text.trim(),
        'instructions': _instructions.text,
        'due_at': _due.toUtc().toIso8601String(),
        'max_grade': _maxGrade.text,
      });
      navigator.pop(true);
    } on ApiException catch (e) {
      if (mounted) setState(() => _error = e.toString());
    } catch (_) {
      if (mounted) setState(() => _error = tr(lang, 'error'));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final app = context.watch<AppState>();
    return Scaffold(
      appBar: AppBar(),
      body: Loader<List<Map<String, dynamic>>>(
        load: () async => Api.rows(await app.api.get('groups')),
        builder: (context, groups, reload) => ListView(
          padding: const EdgeInsets.all(20),
          children: [
            DropdownButtonFormField<int>(
              initialValue: _group,
              items: [for (final g in groups) DropdownMenuItem(value: g['id'] as int, child: Text('${g['name']}'))],
              onChanged: (v) => setState(() => _group = v),
              decoration: const InputDecoration(prefixIcon: Icon(Icons.groups_outlined)),
            ),
            const SizedBox(height: 12),
            TextField(controller: _title, decoration: const InputDecoration(prefixIcon: Icon(Icons.title))),
            const SizedBox(height: 12),
            TextField(controller: _instructions, maxLines: 4, decoration: InputDecoration(hintText: context.t('instructions'))),
            const SizedBox(height: 12),
            Row(children: [
              Expanded(
                child: OutlinedButton.icon(
                  onPressed: _pickDue,
                  icon: const Icon(Icons.event),
                  label: Text(fmtDateTime(_due.toIso8601String())),
                ),
              ),
              const SizedBox(width: 10),
              SizedBox(
                width: 90,
                child: TextField(controller: _maxGrade, keyboardType: TextInputType.number, textAlign: TextAlign.center),
              ),
            ]),
            ErrorBanner(_error),
            const SizedBox(height: 20),
            FilledButton(
              onPressed: _busy ? null : () => _save(app.api, app.locale.languageCode),
              child: Text(context.t('save')),
            ),
          ],
        ),
      ),
    );
  }
}
