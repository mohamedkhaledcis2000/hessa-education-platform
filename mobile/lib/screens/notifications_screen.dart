import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../l10n.dart';
import '../services/api.dart';
import '../state/app_state.dart';
import '../theme.dart';
import '../widgets/common.dart';

class NotificationsScreen extends StatelessWidget {
  const NotificationsScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final api = context.read<AppState>().api;
    return Scaffold(
      appBar: AppBar(
        title: Text(context.t('notifications')),
        actions: [
          IconButton(
            icon: const Icon(Icons.done_all),
            onPressed: () => api.post('notifications/read_all'),
          ),
        ],
      ),
      body: Loader<List<Map<String, dynamic>>>(
        load: () async => Api.rows(await api.get('notifications')),
        builder: (context, items, reload) => ListView(
          padding: const EdgeInsets.all(20),
          children: [
            if (items.isEmpty) const EmptyState(),
            for (final n in items)
              Padding(
                padding: const EdgeInsets.only(bottom: 10),
                child: HCard(
                  onTap: () async {
                    await api.post('notifications/${n['id']}/read');
                    reload();
                  },
                  child: Row(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Container(
                        margin: const EdgeInsets.only(top: 6),
                        width: 8,
                        height: 8,
                        decoration: BoxDecoration(
                          shape: BoxShape.circle,
                          color: n['read_at'] == null ? Hessa.purple : Hessa.line,
                        ),
                      ),
                      const SizedBox(width: 12),
                      Expanded(
                        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                          Text('${n['title']}', style: const TextStyle(fontWeight: FontWeight.w700)),
                          Text('${n['body']}', style: const TextStyle(color: Hessa.muted)),
                          const SizedBox(height: 4),
                          Text(fmtDateTime(n['created_at'] as String?), style: const TextStyle(color: Hessa.muted, fontSize: 12)),
                        ]),
                      ),
                    ],
                  ),
                ),
              ),
          ],
        ),
      ),
    );
  }
}
