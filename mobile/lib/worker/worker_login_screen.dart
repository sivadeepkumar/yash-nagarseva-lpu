import 'package:flutter/material.dart';

import '../core/app_state.dart';
import '../core/push.dart';
import '../main.dart';
import '../theme.dart';
import '../widgets/common.dart';

class WorkerLoginScreen extends StatefulWidget {
  const WorkerLoginScreen({super.key});
  @override
  State<WorkerLoginScreen> createState() => _WorkerLoginScreenState();
}

class _WorkerLoginScreenState extends State<WorkerLoginScreen> {
  final _user = TextEditingController();
  final _pass = TextEditingController();
  bool _busy = false, _hide = true;
  String? _error;

  Future<void> _login() async {
    setState(() { _busy = true; _error = null; });
    final services = NagarSevaApp.services(context);
    final state = AppScope.read(context);
    try {
      final r = await services.api.post('/api/staff/token-login',
          {'username': _user.text.trim(), 'password': _pass.text});
      await state.signIn(AppMode.worker, r['token'], '${r['display_name']} · ${r['department_name']}');
      Push.register(services.api, state);
      if (mounted) Navigator.of(context).popUntil((r) => r.isFirst);
    } catch (e) {
      if (mounted) setState(() { _error = errorText(context, e); _busy = false; });
    }
  }

  @override
  Widget build(BuildContext context) {
    final l = tr(context);
    return Scaffold(
      appBar: AppBar(title: Text(l.workerLogin)),
      body: AutofillGroup(
        child: ListView(padding: const EdgeInsets.all(20), children: [
          TextField(controller: _user, autocorrect: false, textInputAction: TextInputAction.next,
              autofillHints: const [AutofillHints.username], decoration: InputDecoration(labelText: l.username)),
          const SizedBox(height: 14),
          TextField(
            controller: _pass,
            obscureText: _hide,
            autofillHints: const [AutofillHints.password],
            onSubmitted: (_) => _login(),
            decoration: InputDecoration(
              labelText: l.password,
              suffixIcon: IconButton(icon: Icon(_hide ? Icons.visibility : Icons.visibility_off),
                  onPressed: () => setState(() => _hide = !_hide)),
            ),
          ),
          if (_error != null) Note(_error!, color: NS.red, icon: Icons.error_outline),
          const SizedBox(height: 18),
          FilledButton(style: FilledButton.styleFrom(backgroundColor: NS.forest),
              onPressed: _busy ? null : _login, child: Text(l.login)),
        ]),
      ),
    );
  }
}
