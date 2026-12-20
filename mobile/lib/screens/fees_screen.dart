import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../l10n.dart';
import '../services/api.dart';
import '../state/app_state.dart';
import '../theme.dart';
import '../widgets/common.dart';
import 'home_screens.dart';

/// Parent: invoices and payments per child.
class FeesScreen extends StatefulWidget {
  const FeesScreen({super.key});

  @override
  State<FeesScreen> createState() => _FeesScreenState();
}

class _FeesScreenState extends State<FeesScreen> {
  int? _child;

  @override
  Widget build(BuildContext context) {
    final app = context.watch<AppState>();
    final kids = app.students;
    final child = _child ?? (kids.isNotEmpty ? kids.first['id'] as int : null);
    final unit = context.t('egp');
    return Loader<List<Map<String, dynamic>>>(
      key: ValueKey(child),
      load: () async => Api.rows(await app.api.get('invoices', query: {'student': child, 'page_size': 100})),
      builder: (context, invoices, reload) {
        final due = invoices
            .where((i) => i['status'] == 'unpaid' || i['status'] == 'partial')
            .fold<double>(0, (s, i) => s + (double.tryParse('${i['balance']}') ?? 0));
        return ListView(
          padding: const EdgeInsets.all(20),
          children: [
            Text(context.t('fees'), style: const TextStyle(fontSize: 26, fontWeight: FontWeight.w800)),
            ChildPicker(selected: child, onChanged: (id) => setState(() => _child = id)),
            const SizedBox(height: 12),
            Container(
              padding: const EdgeInsets.all(20),
              decoration: BoxDecoration(color: Hessa.purple, borderRadius: BorderRadius.circular(18)),
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Text(context.t('feesDue'), style: const TextStyle(color: Colors.white70)),
                const SizedBox(height: 6),
                Text(money(due, unit), style: const TextStyle(color: Colors.white, fontSize: 30, fontWeight: FontWeight.w800)),
              ]),
            ),
            const SizedBox(height: 16),
            if (invoices.isEmpty) const EmptyState(),
            for (final i in invoices)
              Padding(
                padding: const EdgeInsets.only(bottom: 10),
                child: HCard(
                  child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                    Row(children: [
                      Expanded(child: Text('${i['description']}', style: const TextStyle(fontWeight: FontWeight.w700))),
                      StatusChip(i['status'] as String?),
                    ]),
                    const SizedBox(height: 6),
                    Text('${context.t('total')}: ${money(i['total'], unit)} · ${context.t('balance')}: ${money(i['balance'], unit)}',
                        style: const TextStyle(color: Hessa.muted, fontSize: 13)),
                    if ((i['discount_reason'] as String?)?.isNotEmpty ?? false)
                      Text('−${money(i['discount'], unit)} ${i['discount_reason']}',
                          style: const TextStyle(color: Hessa.green, fontSize: 13)),
                    for (final p in (i['payments'] as List? ?? []).cast<Map<String, dynamic>>())
                      Text('✓ ${p['receipt_number']} · ${money(p['amount'], unit)} · ${fmtDate(p['paid_at'] as String?)}',
                          style: const TextStyle(color: Hessa.muted, fontSize: 12)),
                  ]),
                ),
              ),
          ],
        );
      },
    );
  }
}
