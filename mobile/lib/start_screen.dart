import 'package:flutter/material.dart';

import 'citizen/verify_screen.dart';
import 'settings_screen.dart';
import 'theme.dart';
import 'widgets/common.dart';
import 'worker/worker_login_screen.dart';

/// First screen: choose citizen or field worker.
class StartScreen extends StatelessWidget {
  const StartScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final l = tr(context);
    return Scaffold(
      appBar: AppBar(
        title: const Text.rich(TextSpan(children: [
          TextSpan(text: 'Nagar', style: TextStyle(fontWeight: FontWeight.w700)),
          TextSpan(text: 'Seva', style: TextStyle(color: NS.mustard, fontWeight: FontWeight.w700)),
        ])),
        actions: [
          IconButton(
            tooltip: l.settings,
            icon: const Icon(Icons.settings_outlined),
            onPressed: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const SettingsScreen())),
          ),
        ],
      ),
      body: SafeArea(
        child: ListView(padding: const EdgeInsets.all(20), children: [
          const SizedBox(height: 8),
          Text(l.appTitle, style: Theme.of(context).textTheme.headlineMedium?.copyWith(
              fontFamily: 'serif', fontWeight: FontWeight.w700, color: NS.forest)),
          const SizedBox(height: 6),
          Text(l.tagline, style: const TextStyle(color: NS.muted, fontSize: 16)),
          const SizedBox(height: 28),
          _Choice(
            icon: Icons.campaign_outlined,
            color: NS.terra,
            title: l.iAmCitizen,
            subtitle: l.iAmCitizenSub,
            onTap: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const VerifyScreen())),
          ),
          _Choice(
            icon: Icons.engineering_outlined,
            color: NS.forest,
            title: l.iAmWorker,
            subtitle: l.iAmWorkerSub,
            onTap: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const WorkerLoginScreen())),
          ),
          const SizedBox(height: 18),
          const LanguagePicker(),
        ]),
      ),
    );
  }
}

class _Choice extends StatelessWidget {
  const _Choice({required this.icon, required this.color, required this.title, required this.subtitle, required this.onTap});
  final IconData icon;
  final Color color;
  final String title;
  final String subtitle;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) => Card(
        child: InkWell(
          borderRadius: BorderRadius.circular(14),
          onTap: onTap,
          child: Padding(
            padding: const EdgeInsets.all(18),
            child: Row(children: [
              CircleAvatar(radius: 26, backgroundColor: color, child: Icon(icon, color: Colors.white, size: 28)),
              const SizedBox(width: 16),
              Expanded(
                child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                  Text(title, style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w700, color: NS.forest)),
                  const SizedBox(height: 4),
                  Text(subtitle, style: const TextStyle(color: NS.muted)),
                ]),
              ),
              const Icon(Icons.chevron_right, color: NS.muted),
            ]),
          ),
        ),
      );
}
