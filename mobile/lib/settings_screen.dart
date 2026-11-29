import 'package:flutter/material.dart';
import 'package:google_sign_in/google_sign_in.dart';

import 'core/app_state.dart';
import 'core/json_cache.dart';
import 'core/push.dart';
import 'main.dart';
import 'theme.dart';
import 'widgets/common.dart';

const languages = {'en': 'English', 'hi': 'हिन्दी', 'te': 'తెలుగు'};

class LanguagePicker extends StatelessWidget {
  const LanguagePicker({super.key});

  @override
  Widget build(BuildContext context) {
    final state = AppScope.of(context);
    return Wrap(spacing: 8, crossAxisAlignment: WrapCrossAlignment.center, children: [
      const Icon(Icons.translate, color: NS.muted, size: 20),
      for (final e in languages.entries)
        ChoiceChip(
          label: Text(e.value),
          selected: state.lang == e.key,
          onSelected: (_) async {
            await state.setLang(e.key);
            if (context.mounted) Push.register(NagarSevaApp.services(context).api, state); // push texts follow the language
          },
        ),
    ]);
  }
}

class SettingsScreen extends StatefulWidget {
  const SettingsScreen({super.key});
  @override
  State<SettingsScreen> createState() => _SettingsScreenState();
}

class _SettingsScreenState extends State<SettingsScreen> {
  late final _server = TextEditingController(text: AppScope.read(context).server);
  bool _testing = false;

  Future<void> _test() async {
    final state = AppScope.read(context);
    await state.setServer(_server.text);
    _server.text = state.server;
    if (!mounted) return;
    final api = NagarSevaApp.services(context).api;
    setState(() => _testing = true);
    try {
      await api.get('/api/health');
      if (mounted) toast(context, tr(context).connectionOk);
    } catch (e) {
      if (mounted) toast(context, errorText(context, e), error: true);
    } finally {
      if (mounted) setState(() => _testing = false);
    }
  }

  Future<void> _logout() async {
    final state = AppScope.read(context);
    final services = NagarSevaApp.services(context);
    final api = services.api;
    final l = tr(context);
    if (services.queue.items.isNotEmpty) {
      // Unsent work would be lost: make the worker choose.
      final ok = await showDialog<bool>(
        context: context,
        builder: (c) => AlertDialog(
          content: Text(l.waitingUpload('${services.queue.items.length}')),
          actions: [
            TextButton(onPressed: () => Navigator.pop(c, false), child: Text(l.cancel)),
            TextButton(onPressed: () => Navigator.pop(c, true), child: Text(l.logout)),
          ],
        ),
      );
      if (ok != true) return;
      for (final a in List.of(services.queue.items)) {
        await services.queue.remove(a);
      }
    }
    await JsonCache.clear();
    await Push.unregister(api, state);
    try {
      await api.post(state.mode == AppMode.worker ? '/api/staff/logout' : '/api/auth/logout');
    } catch (_) {}
    if (state.mode == AppMode.citizen) {
      try {
        await GoogleSignIn.instance.signOut(); // next person on this phone picks their own Google account
      } catch (_) {} // Google was never used on this phone
    }
    await state.signOut();
    if (mounted) Navigator.of(context).popUntil((r) => r.isFirst);
  }

  @override
  Widget build(BuildContext context) {
    final l = tr(context);
    final state = AppScope.of(context);
    return Scaffold(
      appBar: AppBar(title: Text(l.settings)),
      body: ListView(padding: const EdgeInsets.all(20), children: [
        Text(l.language, style: const TextStyle(fontWeight: FontWeight.w700, color: NS.forest)),
        const SizedBox(height: 8),
        const LanguagePicker(),
        const SizedBox(height: 24),
        Text(l.serverAddress, style: const TextStyle(fontWeight: FontWeight.w700, color: NS.forest)),
        const SizedBox(height: 8),
        TextField(controller: _server, keyboardType: TextInputType.url, autocorrect: false,
            decoration: InputDecoration(helperText: l.serverHint, helperMaxLines: 2)),
        const SizedBox(height: 12),
        OutlinedButton.icon(
          onPressed: _testing ? null : _test,
          icon: _testing
              ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2))
              : const Icon(Icons.wifi_tethering),
          label: Text('${l.save} · ${l.testConnection}'),
        ),
        if (state.loggedIn) ...[
          const SizedBox(height: 32),
          if (state.displayName.isNotEmpty) Text(state.displayName, style: const TextStyle(color: NS.muted)),
          const SizedBox(height: 8),
          OutlinedButton.icon(onPressed: _logout, icon: const Icon(Icons.logout), label: Text(l.logout)),
        ],
      ]),
    );
  }
}
