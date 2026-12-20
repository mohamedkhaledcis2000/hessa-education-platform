import 'package:flutter/material.dart';

import '../l10n.dart';
import '../theme.dart';

/// The HESSA "H" mark with the word mark.
class HessaLogo extends StatelessWidget {
  const HessaLogo({super.key, this.color = Hessa.purple, this.size = 34});
  final Color color;
  final double size;

  @override
  Widget build(BuildContext context) {
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        SizedBox(
          width: size,
          height: size,
          child: CustomPaint(painter: _HMarkPainter(color)),
        ),
        SizedBox(width: size * 0.3),
        Text('HESSA', style: TextStyle(color: color, fontSize: size * 0.7, fontWeight: FontWeight.w800, letterSpacing: -0.5)),
      ],
    );
  }
}

class _HMarkPainter extends CustomPainter {
  _HMarkPainter(this.color);
  final Color color;

  @override
  void paint(Canvas canvas, Size s) {
    final p = Paint()..color = color;
    final w = s.width, h = s.height;
    final r = Radius.circular(w * 0.08);
    canvas.drawRRect(RRect.fromRectAndRadius(Rect.fromLTWH(0, 0, w * 0.28, h), r), p);
    canvas.drawRRect(RRect.fromRectAndRadius(Rect.fromLTWH(w * 0.72, 0, w * 0.28, h), r), p);
    canvas.drawRect(Rect.fromLTWH(w * 0.28, h * 0.42, w * 0.44, h * 0.16), p);
    final notch = Paint()..color = color.withValues(alpha: 0.55);
    canvas.drawRect(Rect.fromLTWH(w * 0.4, h * 0.2, w * 0.2, h * 0.16), notch);
  }

  @override
  bool shouldRepaint(covariant _HMarkPainter old) => old.color != color;
}

class HCard extends StatelessWidget {
  const HCard({super.key, required this.child, this.padding = const EdgeInsets.all(16), this.onTap, this.selected = false});
  final Widget child;
  final EdgeInsets padding;
  final VoidCallback? onTap;
  final bool selected;

  @override
  Widget build(BuildContext context) {
    return Material(
      color: Colors.white,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(18),
        side: BorderSide(color: selected ? Hessa.purple : Hessa.line, width: selected ? 2 : 1),
      ),
      child: InkWell(
        borderRadius: BorderRadius.circular(18),
        onTap: onTap,
        child: Padding(padding: padding, child: child),
      ),
    );
  }
}

class IconTile extends StatelessWidget {
  const IconTile({super.key, required this.icon, required this.color, required this.background, this.size = 56});
  final IconData icon;
  final Color color;
  final Color background;
  final double size;

  @override
  Widget build(BuildContext context) {
    return Container(
      width: size,
      height: size,
      decoration: BoxDecoration(color: background, borderRadius: BorderRadius.circular(16)),
      child: Icon(icon, color: color, size: size * 0.45),
    );
  }
}

const _statusColors = <String, List<Color>>{
  'graded': [Hessa.green, Hessa.greenSoft],
  'present': [Hessa.green, Hessa.greenSoft],
  'paid': [Hessa.green, Hessa.greenSoft],
  'done': [Hessa.green, Hessa.greenSoft],
  'submitted': [Hessa.purple, Hessa.purpleSoft],
  'scheduled': [Hessa.purple, Hessa.purpleSoft],
  'late': [Hessa.amber, Hessa.amberSoft],
  'partial': [Hessa.amber, Hessa.amberSoft],
  'makeup': [Hessa.amber, Hessa.amberSoft],
  'missed': [Hessa.red, Hessa.redSoft],
  'absent': [Hessa.red, Hessa.redSoft],
  'unpaid': [Hessa.red, Hessa.redSoft],
  'cancelled': [Hessa.red, Hessa.redSoft],
};

class StatusChip extends StatelessWidget {
  const StatusChip(this.status, {super.key});
  final String? status;

  @override
  Widget build(BuildContext context) {
    if (status == null) return const Text('—', style: TextStyle(color: Hessa.muted));
    final c = _statusColors[status] ?? [Hessa.muted, Hessa.canvas];
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
      decoration: BoxDecoration(color: c[1], borderRadius: BorderRadius.circular(20)),
      child: Text(context.t(status!), style: TextStyle(color: c[0], fontSize: 12, fontWeight: FontWeight.w700)),
    );
  }
}

class StatBox extends StatelessWidget {
  const StatBox({super.key, required this.label, required this.value, required this.icon, required this.color, required this.background});
  final String label;
  final String value;
  final IconData icon;
  final Color color;
  final Color background;

  @override
  Widget build(BuildContext context) {
    return HCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          IconTile(icon: icon, color: color, background: background, size: 40),
          const SizedBox(height: 12),
          Text(value, style: const TextStyle(fontSize: 22, fontWeight: FontWeight.w800)),
          Text(label, style: const TextStyle(color: Hessa.muted, fontSize: 13)),
        ],
      ),
    );
  }
}

class SectionTitle extends StatelessWidget {
  const SectionTitle(this.text, {super.key, this.trailing});
  final String text;
  final Widget? trailing;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(top: 20, bottom: 10),
      child: Row(
        children: [
          Expanded(child: Text(text, style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w800))),
          if (trailing != null) trailing!,
        ],
      ),
    );
  }
}

class EmptyState extends StatelessWidget {
  const EmptyState({super.key});

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.all(32),
      child: Center(child: Text(context.t('noData'), style: const TextStyle(color: Hessa.muted))),
    );
  }
}

class ErrorBanner extends StatelessWidget {
  const ErrorBanner(this.message, {super.key});
  final String? message;

  @override
  Widget build(BuildContext context) {
    if (message == null || message!.isEmpty) return const SizedBox.shrink();
    return Container(
      margin: const EdgeInsets.only(top: 12),
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(color: Hessa.redSoft, borderRadius: BorderRadius.circular(12)),
      child: Text(message!, style: const TextStyle(color: Hessa.red)),
    );
  }
}

/// Loads data once and shows a spinner, an error with retry, or the content.
class Loader<T> extends StatefulWidget {
  const Loader({super.key, required this.load, required this.builder});
  final Future<T> Function() load;
  final Widget Function(BuildContext context, T data, VoidCallback reload) builder;

  @override
  State<Loader<T>> createState() => _LoaderState<T>();
}

class _LoaderState<T> extends State<Loader<T>> {
  late Future<T> _future;

  @override
  void initState() {
    super.initState();
    _future = widget.load();
  }

  void _reload() => setState(() => _future = widget.load());

  @override
  Widget build(BuildContext context) {
    return FutureBuilder<T>(
      future: _future,
      builder: (context, snap) {
        if (snap.connectionState != ConnectionState.done) {
          return const Center(child: Padding(padding: EdgeInsets.all(32), child: CircularProgressIndicator()));
        }
        if (snap.hasError) {
          return Center(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              children: [
                Text(context.t('error'), style: const TextStyle(color: Hessa.muted)),
                TextButton(onPressed: _reload, child: const Icon(Icons.refresh)),
              ],
            ),
          );
        }
        return RefreshIndicator(
          onRefresh: () async => _reload(),
          child: widget.builder(context, snap.data as T, _reload),
        );
      },
    );
  }
}

String fmtDate(String? iso) {
  if (iso == null || iso.isEmpty) return '—';
  final d = DateTime.tryParse(iso)?.toLocal();
  if (d == null) return iso;
  return '${d.day.toString().padLeft(2, '0')}/${d.month.toString().padLeft(2, '0')}';
}

String fmtDateTime(String? iso) {
  final d = iso == null ? null : DateTime.tryParse(iso)?.toLocal();
  if (d == null) return '—';
  return '${fmtDate(iso)} ${d.hour.toString().padLeft(2, '0')}:${d.minute.toString().padLeft(2, '0')}';
}

String hhmm(String? t) => t == null || t.length < 5 ? '' : t.substring(0, 5);

String money(dynamic v, String unit) {
  final n = double.tryParse('$v') ?? 0;
  return '${n.toStringAsFixed(n == n.roundToDouble() ? 0 : 2)} $unit';
}
