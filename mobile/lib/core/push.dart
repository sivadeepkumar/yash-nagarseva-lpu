import 'dart:async';
import 'dart:io';

import 'package:firebase_core/firebase_core.dart';
import 'package:firebase_messaging/firebase_messaging.dart';
import 'package:flutter/foundation.dart';

import 'api.dart';
import 'app_state.dart';

/// Push notifications through Firebase Cloud Messaging.
///
/// OFF unless the build passes the Firebase settings (no google-services.json needed):
///   flutter build apk --dart-define-from-file=push.json
/// with push.json = {"FIREBASE_API_KEY": "...", "FIREBASE_APP_ID": "...", "FIREBASE_SENDER_ID": "...",
///                   "FIREBASE_PROJECT_ID": "..."}
class Push {
  static const _apiKey = String.fromEnvironment('FIREBASE_API_KEY');
  static const _appId = String.fromEnvironment('FIREBASE_APP_ID');
  static const _senderId = String.fromEnvironment('FIREBASE_SENDER_ID');
  static const _projectId = String.fromEnvironment('FIREBASE_PROJECT_ID');

  static bool get configured => _apiKey.isNotEmpty && _appId.isNotEmpty && _senderId.isNotEmpty && _projectId.isNotEmpty;
  static bool _ready = false;

  /// Complaint ids from tapped notifications; the app opens them.
  static final opened = StreamController<String>.broadcast();

  /// Foreground messages: (title, complaint id), shown as a banner by the app.
  static final foreground = StreamController<(String, String)>.broadcast();

  static Future<void> init() async {
    if (!configured || _ready) return;
    try {
      await Firebase.initializeApp(
        options: const FirebaseOptions(apiKey: _apiKey, appId: _appId, messagingSenderId: _senderId, projectId: _projectId),
      );
      FirebaseMessaging.onMessage.listen((m) {
        final id = m.data['complaint_id'];
        if (id is String) foreground.add((m.notification?.title ?? '', id));
      });
      FirebaseMessaging.onMessageOpenedApp.listen((m) {
        final id = m.data['complaint_id'];
        if (id is String) opened.add(id);
      });
      final first = await FirebaseMessaging.instance.getInitialMessage();
      final id = first?.data['complaint_id'];
      if (id is String) scheduleMicrotask(() => opened.add(id));
      _ready = true;
    } catch (e) {
      debugPrint('push init failed: $e');
    }
  }

  /// The FCM registration token, which the server targets with the FCM HTTP v1 API (`message.token`).
  /// firebase_messaging 17 marks getToken() deprecated in favour of register()/onRegistered, which return a
  /// Firebase Installation ID for a newer direct-send path; switch both app and server together if adopting it.
  // ignore: deprecated_member_use
  static Future<String?> _token() => FirebaseMessaging.instance.getToken();

  static String get _platform => Platform.isIOS ? 'ios' : 'android';

  /// After login: ask permission and tell the server this phone's token.
  static Future<void> register(Api api, AppState state) async {
    if (!_ready || !state.loggedIn) return;
    try {
      await FirebaseMessaging.instance.requestPermission();
      final token = await _token();
      if (token == null) return;
      final path = state.mode == AppMode.worker ? '/api/staff/devices' : '/api/devices';
      await api.post(path, {'token': token, 'platform': _platform, 'lang': state.lang});
    } catch (e) {
      debugPrint('push register failed: $e');
    }
  }

  /// Before logout: stop pushes to this phone.
  static Future<void> unregister(Api api, AppState state) async {
    if (!_ready || !state.loggedIn) return;
    try {
      final token = await _token();
      if (token == null) return;
      final path = state.mode == AppMode.worker ? '/api/staff/devices' : '/api/devices';
      await api.post(path, {'token': token, 'remove': true});
    } catch (_) {}
  }
}
