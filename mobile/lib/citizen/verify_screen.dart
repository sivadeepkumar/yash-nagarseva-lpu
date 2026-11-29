import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:google_sign_in/google_sign_in.dart';

import '../core/app_state.dart';
import '../core/push.dart';
import '../main.dart';
import '../theme.dart';
import '../widgets/common.dart';

/// Citizen sign-in: "Continue with Google" (shown when the server has a Google Client ID), or
/// mobile OTP + Aadhaar (with consent). Returning mobile citizens need only the OTP.
class VerifyScreen extends StatefulWidget {
  const VerifyScreen({super.key});
  @override
  State<VerifyScreen> createState() => _VerifyScreenState();
}

class _VerifyScreenState extends State<VerifyScreen> {
  final _mobile = TextEditingController();
  final _otp = TextEditingController();
  final _aadhaar = TextEditingController();
  bool _otpSent = false, _needsAadhaar = true, _consent = false, _busy = false;
  String? _demoOtp, _error, _googleError;
  bool _googleReady = false;
  static String? _googleInitFor; // GoogleSignIn.initialize may run only once per app start

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) => _loadGoogle());
  }

  /// Ask our server for its Google Client ID; no ID means Google sign-in is off.
  Future<void> _loadGoogle() async {
    try {
      final cfg = await NagarSevaApp.services(context).api.get('/api/auth/config');
      final id = cfg['google_client_id'];
      if (id is! String || id.isEmpty) return;
      if (_googleInitFor == null) {
        await GoogleSignIn.instance.initialize(serverClientId: id);
        _googleInitFor = id;
      }
      if (_googleInitFor != id || !GoogleSignIn.instance.supportsAuthenticate()) return;
      if (mounted) setState(() => _googleReady = true);
    } catch (_) {
      // server unreachable or Google not set up on this phone: the mobile number way still works
    }
  }

  Future<void> _google() async {
    final l = tr(context);
    setState(() { _busy = true; _googleError = null; _error = null; });
    final services = NagarSevaApp.services(context);
    final state = AppScope.read(context);
    try {
      final account = await GoogleSignIn.instance.authenticate();
      final idToken = account.authentication.idToken;
      if (idToken == null) throw const GoogleSignInException(code: GoogleSignInExceptionCode.unknownError);
      final r = await services.api.post('/api/auth/google', {'credential': idToken});
      await state.signIn(AppMode.citizen, r['token'], r['citizen_ref']);
      Push.register(services.api, state);
      if (mounted) Navigator.of(context).popUntil((r) => r.isFirst);
    } on GoogleSignInException catch (e) {
      if (mounted) {
        setState(() {
          _busy = false;
          _googleError = e.code == GoogleSignInExceptionCode.canceled ? null : l.googleFailed;
        });
      }
    } catch (e) {
      if (mounted) setState(() { _busy = false; _googleError = errorText(context, e); });
    }
  }

  Future<void> _sendOtp() async {
    final l = tr(context);
    final m = _mobile.text.trim();
    if (!RegExp(r'^[6-9]\d{9}$').hasMatch(m)) return setState(() => _error = l.mobileInvalid);
    setState(() { _busy = true; _error = null; });
    try {
      final r = await NagarSevaApp.services(context).api.post('/api/auth/request-otp', {'mobile': m});
      setState(() {
        _otpSent = true;
        _needsAadhaar = r['needs_aadhaar'] == true;
        _demoOtp = r['demo_otp'];
      });
    } catch (e) {
      setState(() => _error = errorText(context, e));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _verify() async {
    final l = tr(context);
    final body = <String, dynamic>{'mobile': _mobile.text.trim(), 'otp': _otp.text.trim()};
    if (_needsAadhaar) {
      final a = _aadhaar.text.replaceAll(RegExp(r'\D'), '');
      if (a.length != 12) return setState(() => _error = l.aadhaarInvalid);
      if (!_consent) return setState(() => _error = l.consentNeeded);
      body['aadhaar'] = a;
      body['consent'] = true;
    }
    setState(() { _busy = true; _error = null; });
    final services = NagarSevaApp.services(context);
    final state = AppScope.read(context);
    try {
      final r = await services.api.post('/api/auth/verify', body);
      await state.signIn(AppMode.citizen, r['token'], r['citizen_ref']);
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
      appBar: AppBar(title: Text(l.verifyTitle)),
      body: ListView(padding: const EdgeInsets.all(20), children: [
        Text(l.verifyLead, style: const TextStyle(color: NS.muted, fontSize: 15.5)),
        const SizedBox(height: 18),
        if (_googleReady) ...[
          OutlinedButton.icon(
            style: OutlinedButton.styleFrom(
              minimumSize: const Size.fromHeight(52),
              backgroundColor: Colors.white,
              foregroundColor: NS.ink,
              side: const BorderSide(color: NS.line),
              shape: const StadiumBorder(),
            ),
            onPressed: _busy ? null : _google,
            icon: const Text('G', style: TextStyle(color: Color(0xFF4285F4), fontWeight: FontWeight.w800, fontSize: 20)),
            label: Text(l.googleContinue, style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 15.5)),
          ),
          const SizedBox(height: 6),
          Text(l.googleHint, textAlign: TextAlign.center, style: const TextStyle(color: NS.muted, fontSize: 13)),
          if (_googleError != null) Note(_googleError!, color: NS.red, icon: Icons.error_outline),
          Padding(
            padding: const EdgeInsets.symmetric(vertical: 16),
            child: Row(children: [
              const Expanded(child: Divider(color: NS.line)),
              Padding(
                padding: const EdgeInsets.symmetric(horizontal: 12),
                child: Text(l.orUseMobile, style: const TextStyle(color: NS.muted, fontSize: 13)),
              ),
              const Expanded(child: Divider(color: NS.line)),
            ]),
          ),
        ],
        Card(
          child: Padding(
            padding: const EdgeInsets.all(18),
            child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
              StepLabel(1, l.mobileNumber),
              Row(children: [
                Expanded(
                  child: TextField(
                    controller: _mobile,
                    keyboardType: TextInputType.phone,
                    maxLength: 10,
                    inputFormatters: [FilteringTextInputFormatter.digitsOnly],
                    decoration: const InputDecoration(prefixText: '+91 ', counterText: ''),
                    autofillHints: const [AutofillHints.telephoneNumberNational],
                  ),
                ),
                const SizedBox(width: 10),
                FilledButton(
                  style: FilledButton.styleFrom(minimumSize: const Size(110, 50)),
                  onPressed: _busy ? null : _sendOtp,
                  child: Text(_otpSent ? l.resendOtp : l.sendOtp),
                ),
              ]),
              if (_demoOtp != null) Note(l.demoOtp(_demoOtp!), color: NS.mustard, icon: Icons.info_outline),
              if (_otpSent) ...[
                const SizedBox(height: 14),
                StepLabel(2, l.enterOtp),
                TextField(
                  controller: _otp,
                  keyboardType: TextInputType.number,
                  maxLength: 6,
                  inputFormatters: [FilteringTextInputFormatter.digitsOnly],
                  decoration: const InputDecoration(counterText: ''),
                  autofillHints: const [AutofillHints.oneTimeCode],
                ),
                if (_needsAadhaar) ...[
                  const SizedBox(height: 14),
                  StepLabel(3, l.aadhaarNumber),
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
                ],
                const SizedBox(height: 8),
                FilledButton(
                  style: FilledButton.styleFrom(backgroundColor: NS.forest),
                  onPressed: _busy ? null : _verify,
                  child: Text(l.verifyContinue),
                ),
              ],
              if (_error != null) Note(_error!, color: NS.red, icon: Icons.error_outline),
            ]),
          ),
        ),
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
