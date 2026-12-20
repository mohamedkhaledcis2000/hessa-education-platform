import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../l10n.dart';
import '../../state/app_state.dart';
import '../../theme.dart';
import '../../widgets/common.dart';

class LanguageScreen extends StatefulWidget {
  const LanguageScreen({super.key});

  @override
  State<LanguageScreen> createState() => _LanguageScreenState();
}

class _LanguageScreenState extends State<LanguageScreen> {
  String? _choice;

  @override
  Widget build(BuildContext context) {
    final app = context.watch<AppState>();
    final choice = _choice ?? app.locale.languageCode;
    return Scaffold(
      body: SafeArea(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const SizedBox(height: 24),
              const HessaLogo(),
              const SizedBox(height: 32),
              Text(context.t('chooseLanguage'), style: const TextStyle(fontSize: 32, fontWeight: FontWeight.w800, height: 1.15)),
              const SizedBox(height: 8),
              Text(context.t('chooseLanguageAlt'),
                  style: const TextStyle(fontSize: 18, color: Hessa.purple, fontWeight: FontWeight.w600)),
              const SizedBox(height: 8),
              Text(context.t('changeLater'), style: const TextStyle(color: Hessa.muted)),
              const SizedBox(height: 28),
              _LanguageOption(
                code: 'ar', badge: 'ع', title: 'العربية', subtitle: 'Arabic · RTL',
                selected: choice == 'ar', onTap: () => setState(() => _choice = 'ar'),
              ),
              const SizedBox(height: 14),
              _LanguageOption(
                code: 'en', badge: 'En', title: 'English', subtitle: 'LTR · الإنجليزية',
                selected: choice == 'en', onTap: () => setState(() => _choice = 'en'),
              ),
              const Spacer(),
              FilledButton(
                key: const Key('continue'),
                onPressed: () => context.read<AppState>().setLanguage(choice),
                child: Text(tr(choice, 'continue')),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _LanguageOption extends StatelessWidget {
  const _LanguageOption({
    required this.code, required this.badge, required this.title,
    required this.subtitle, required this.selected, required this.onTap,
  });
  final String code;
  final String badge;
  final String title;
  final String subtitle;
  final bool selected;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return HCard(
      key: Key('lang-$code'),
      selected: selected,
      onTap: onTap,
      child: Row(
        children: [
          Container(
            width: 64,
            height: 64,
            alignment: Alignment.center,
            decoration: BoxDecoration(
              color: selected ? Hessa.purple : Hessa.purpleSoft,
              borderRadius: BorderRadius.circular(16),
            ),
            child: Text(badge,
                style: TextStyle(fontSize: 22, fontWeight: FontWeight.w700, color: selected ? Colors.white : Hessa.purple)),
          ),
          const SizedBox(width: 16),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(title, style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w700)),
                Text(subtitle, style: const TextStyle(color: Hessa.muted)),
              ],
            ),
          ),
          Icon(selected ? Icons.radio_button_checked : Icons.radio_button_off,
              color: selected ? Hessa.purple : Hessa.line, size: 28),
        ],
      ),
    );
  }
}
