import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:http/http.dart' as http;

import 'app_state.dart';

/// An error the server (or the network) gave us, with a message that can be shown to the user.
class ApiException implements Exception {
  ApiException(this.status, this.message);

  /// 0 = no connection.
  final int status;
  final String message;

  bool get offline => status == 0;
  bool get stale => status == 409 && message.contains('someone else');

  @override
  String toString() => message;
}

/// A photo to upload, with what the app knows about how it was taken.
class PhotoUpload {
  PhotoUpload(this.file, this.capture);
  final File file;
  final Map<String, dynamic> capture; // source, latitude, longitude, accuracy_m, taken_at
}

/// Thin client for the NagarSeva API. Citizens and field workers both use `Authorization: Bearer`.
class Api {
  Api(this.state, {http.Client? client}) : _client = client ?? http.Client();

  final AppState state;
  final http.Client _client;
  static const _timeout = Duration(seconds: 30);
  static const _uploadTimeout = Duration(seconds: 120);

  Uri uri(String path) => Uri.parse('${state.server}$path');

  Map<String, String> get authHeaders => {
        if (state.token != null) 'Authorization': 'Bearer ${state.token}',
      };

  Future<dynamic> get(String path) => _send(() => _client.get(uri(path), headers: authHeaders).timeout(_timeout));

  Future<dynamic> post(String path, [Map<String, dynamic>? body]) => _send(() => _client
      .post(uri(path), headers: {...authHeaders, 'Content-Type': 'application/json'}, body: jsonEncode(body ?? {}))
      .timeout(_timeout));

  Future<dynamic> multipart(String path, Map<String, String> fields, List<(String, File)> files) => _send(() async {
        final req = http.MultipartRequest('POST', uri(path))
          ..headers.addAll(authHeaders)
          ..fields.addAll(fields);
        for (final (field, file) in files) {
          req.files.add(await http.MultipartFile.fromPath(field, file.path, filename: file.uri.pathSegments.last));
        }
        return http.Response.fromStream(await _client.send(req).timeout(_uploadTimeout));
      });

  Future<dynamic> _send(Future<http.Response> Function() call) async {
    http.Response r;
    try {
      r = await call();
    } on SocketException {
      throw ApiException(0, 'offline');
    } on TimeoutException {
      throw ApiException(0, 'offline');
    } on http.ClientException {
      throw ApiException(0, 'offline');
    }
    dynamic data;
    try {
      data = r.body.isEmpty ? null : jsonDecode(utf8.decode(r.bodyBytes));
    } catch (_) {
      data = null;
    }
    if (r.statusCode >= 400) {
      final detail = data is Map ? data['detail'] : null;
      throw ApiException(r.statusCode, detail is String ? detail : 'Error ${r.statusCode}');
    }
    return data;
  }

  /// Image endpoints need the login token, so photos are loaded with these headers.
  String imageUrl(String path) => uri(path).toString();

  /// Capture info for each photo, in the format the server expects (`capture_info`).
  static String captureJson(List<PhotoUpload> photos) => jsonEncode([for (final p in photos) p.capture]);
}
