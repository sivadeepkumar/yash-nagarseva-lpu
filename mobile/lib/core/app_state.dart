import 'package:flutter/widgets.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:shared_preferences/shared_preferences.dart';

/// Who is using the app on this phone.
enum AppMode { none, citizen, worker }

/// App-wide state: server address, language, mode and the login token.
/// The token is kept in the phone's secure storage (Keychain / Keystore), everything else in preferences.
class AppState extends ChangeNotifier {
  AppState(this._prefs, this._secure);

  /// Default server for test builds: `--dart-define=API_BASE=http://192.168.1.20:8000`.
  static const defaultServer = String.fromEnvironment('API_BASE', defaultValue: 'http://10.0.2.2:8000');

  final SharedPreferences _prefs;
  final FlutterSecureStorage _secure;

  String server = defaultServer;
  String lang = 'en';
  AppMode mode = AppMode.none;
  String? token;
  String displayName = '';

  static Future<AppState> load() async {
    final s = AppState(await SharedPreferences.getInstance(), const FlutterSecureStorage());
    s.server = s._prefs.getString('server') ?? defaultServer;
    s.lang = s._prefs.getString('lang') ?? 'en';
    s.mode = AppMode.values.byName(s._prefs.getString('mode') ?? 'none');
    s.displayName = s._prefs.getString('displayName') ?? '';
    try {
      s.token = await s._secure.read(key: 'token');
    } catch (_) {
      s.token = null; // secure storage can fail after a backup restore; just log in again
    }
    if (s.token == null) s.mode = AppMode.none;
    return s;
  }

  bool get loggedIn => token != null && mode != AppMode.none;

  Future<void> setServer(String value) async {
    server = normalizeServer(value);
    await _prefs.setString('server', server);
    notifyListeners();
  }

  Future<void> setLang(String value) async {
    lang = value;
    await _prefs.setString('lang', value);
    notifyListeners();
  }

  Future<void> signIn(AppMode m, String t, String name) async {
    mode = m;
    token = t;
    displayName = name;
    await _secure.write(key: 'token', value: t);
    await _prefs.setString('mode', m.name);
    await _prefs.setString('displayName', name);
    notifyListeners();
  }

  Future<void> signOut() async {
    mode = AppMode.none;
    token = null;
    displayName = '';
    await _secure.delete(key: 'token');
    await _prefs.setString('mode', AppMode.none.name);
    notifyListeners();
  }

  static String normalizeServer(String v) {
    var s = v.trim();
    if (s.isEmpty) return defaultServer;
    if (!s.startsWith('http://') && !s.startsWith('https://')) s = 'http://$s';
    while (s.endsWith('/')) {
      s = s.substring(0, s.length - 1);
    }
    return s;
  }
}

/// Makes [AppState] available to every screen.
class AppScope extends InheritedNotifier<AppState> {
  const AppScope({super.key, required AppState state, required super.child}) : super(notifier: state);

  static AppState of(BuildContext context) =>
      context.dependOnInheritedWidgetOfExactType<AppScope>()!.notifier!;

  static AppState read(BuildContext context) =>
      (context.getElementForInheritedWidgetOfExactType<AppScope>()!.widget as AppScope).notifier!;
}
