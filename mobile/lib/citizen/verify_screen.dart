import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:google_sign_in/google_sign_in.dart';

import '../core/api.dart';
import '../core/app_state.dart';
import '../core/push.dart';
import '../main.dart';
import '../theme.dart';
import '../widgets/common.dart';

/// Citizen sign-in: "Continue with Google", then (first time only) Aadhaar number with consent.
/// There is no phone number / OTP step.
class VerifyScreen extends StatefulWidget {
  const VerifyScreen({super.key});
  @override
  State<VerifyScreen> createState() => _VerifyScreenState();
}

class _VerifyScreenState extends State<VerifyScreen> {
  final _aadhaar = TextEditingController();
  bool _googleReady = false, _loading = true, _needsAadhaar = false, _consent = false, _busy = false;
  String? _idToken, _error;
  static String? _googleInitFor; // GoogleSignIn.initialize may run only once per app start

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) => _loadGoogle());
  }

  /// Ask our server for its Google Client ID; without it nobody can sign in.
  Future<void> _loadGoogle() async {
    try {
      final cfg = await NagarSevaApp.services(context).api.get('/api/auth/config');
      final id = cfg['google_client_id'];
      if (id is String && id.isNotEmpty) {
        if (_googleInitFor == null) {
          await GoogleSignIn.instance.initialize(serverClientId: id);
          _googleInitFor = id;
        }
        _googleReady = _googleInitFor == id && GoogleSignIn.instance.supportsAuthenticate();
      }
    } catch (_) {
      // server unreachable or Google not available on this phone: shown below
    }
    if (mounted) setState(() => _loading = false);
  }

  Future<void> _google() async {
    final l = tr(context);
    setState(() { _busy = true; _error = null; });
    try {
      final account = await GoogleSignIn.instance.authenticate();
      _idToken = account.authentication.idToken;
      if (_idToken == null) throw const GoogleSignInException(code: GoogleSignInExceptionCode.unknownError);
      if (mounted) await _send();
    } on GoogleSignInException catch (e) {
      if (mounted) {
        setState(() {
          _busy = false;
          _error = e.code == GoogleSignInExceptionCode.canceled ? null : l.googleFailed;
        });
      }
    }
  }

  Future<void> _confirmAadhaar() async {
    final l = tr(context);
    final a = _aadhaar.text.replaceAll(RegExp(r'\D'), '');
    if (a.length != 12) return setState(() => _error = l.aadhaarInvalid);
    if (!_consent) return setState(() => _error = l.consentNeeded);
    setState(() { _busy = true; _error = null; });
    await _send(aadhaar: a);
  }

  /// Step 1 (Google token only) or step 2 (same token + Aadhaar + consent).
  Future<void> _send({String? aadhaar}) async {
    final services = NagarSevaApp.services(context);
    final state = AppScope.read(context);
    try {
      final body = <String, dynamic>{'credential': _idToken};
      if (aadhaar != null) body.addAll({'aadhaar': aadhaar, 'consent': true});
      final r = await services.api.post('/api/auth/google', body);
      if (r['needs_aadhaar'] == true) {
        if (mounted) setState(() { _needsAadhaar = true; _busy = false; });
        return;
      }
      _idToken = null;
      await state.signIn(AppMode.citizen, r['token'], r['citizen_ref']);
      Push.register(services.api, state);
      if (mounted) Navigator.of(context).popUntil((r) => r.isFirst);
    } catch (e) {
      if (!mounted) return;
      final expired = e is ApiException && e.status == 401; // Google token too old: start again
      setState(() {
        _error = errorText(context, e);
        _busy = false;
        if (expired) { _idToken = null; _needsAadhaar = false; }
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    final l = tr(context);
    return Scaffold(
      appBar: AppBar(title: Text(l.verifyTitle)),
      body: ListView(padding: const EdgeInsets.all(20), children: [
        Text(l.verifyLead, style: const TextStyle(color: NS.muted, fontSize: 15.5)),
        const SizedBox(height: 18),
        Card(
          child: Padding(
            padding: const EdgeInsets.all(18),
            child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
              StepLabel(1, l.googleStep),
              if (_loading)
                const Padding(padding: EdgeInsets.all(12), child: Center(child: CircularProgressIndicator()))
              else if (!_googleReady)
                Note(l.signInNotReady, color: NS.mustard, icon: Icons.info_outline)
              else if (_needsAadhaar)
                Note(l.googleThenAadhaar, icon: Icons.check_circle_outline)
              else ...[
                OutlinedButton.icon(
                  style: OutlinedButton.styleFrom(
                    minimumSize: const Size.fromHeight(52),
                    backgroundColor: Colors.white,
                    foregroundColor: NS.ink,
                    side: const BorderSide(color: NS.line),
                    shape: const StadiumBorder(),
                  ),
                  onPressed: _busy ? null : _google,
                  icon: const Text('G',
                      style: TextStyle(color: Color(0xFF4285F4), fontWeight: FontWeight.w800, fontSize: 20)),
                  label: Text(l.googleContinue, style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 15.5)),
                ),
                const SizedBox(height: 6),
                Text(l.googleHint, textAlign: TextAlign.center, style: const TextStyle(color: NS.muted, fontSize: 13)),
              ],
              if (_needsAadhaar) ...[
                const SizedBox(height: 14),
                StepLabel(2, l.aadhaarStep),
                TextField(
                  controller: _aadhaar,
                  keyboardType: TextInputType.number,
                  inputFormatters: [FilteringTextInputFormatter.digitsOnly, LengthLimitingTextInputFormatter(12),
                    _AadhaarSpaces()],
                  decoration: const InputDecoration(hintText: 'XXXX XXXX XXXX'),
                ),
                const SizedBox(height: 6),
                Text(l.aadhaarHint, style: const TextStyle(color: NS.muted, fontSize: 13)),
                CheckboxListTile(
                  contentPadding: EdgeInsets.zero,
                  controlAffinity: ListTileControlAffinity.leading,
                  value: _consent,
                  onChanged: (v) => setState(() => _consent = v ?? false),
                  title: Text(l.consent, style: const TextStyle(fontSize: 14)),
                ),
                const SizedBox(height: 8),
                FilledButton(
                  style: FilledButton.styleFrom(backgroundColor: NS.forest),
                  onPressed: _busy ? null : _confirmAadhaar,
                  child: Text(l.verifyContinue),
                ),
              ],
              if (_error != null) Note(_error!, color: NS.red, icon: Icons.error_outline),
            ]),
          ),
        ),
        const SizedBox(height: 10),
        Text(l.aadhaarDemoNote, style: const TextStyle(color: NS.muted, fontSize: 12.5)),
      ]),
    );
  }
}

/// Shows the Aadhaar number as "1234 5678 9012" while typing.
class _AadhaarSpaces extends TextInputFormatter {
  @override
  TextEditingValue formatEditUpdate(TextEditingValue oldValue, TextEditingValue newValue) {
    final digits = newValue.text.replaceAll(' ', '');
    final b = StringBuffer();
    for (var i = 0; i < digits.length; i++) {
      if (i > 0 && i % 4 == 0) b.write(' ');
      b.write(digits[i]);
    }
    final s = b.toString();
    return TextEditingValue(text: s, selection: TextSelection.collapsed(offset: s.length));
  }
}
