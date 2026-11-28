import 'dart:convert';
import 'dart:io';

import 'package:path_provider/path_provider.dart';

/// Last data seen from the server, so field workers can still read their jobs with no signal.
class JsonCache {
  static Future<File> _file(String name) async {
    final dir = Directory('${(await getApplicationDocumentsDirectory()).path}/cache');
    if (!dir.existsSync()) dir.createSync(recursive: true);
    return File('${dir.path}/${name.replaceAll(RegExp(r'[^A-Za-z0-9_-]'), '_')}.json');
  }

  static Future<void> save(String name, Object? data) async {
    try {
      (await _file(name)).writeAsStringSync(jsonEncode(data));
    } catch (_) {}
  }

  static Future<dynamic> load(String name) async {
    try {
      final f = await _file(name);
      return f.existsSync() ? jsonDecode(f.readAsStringSync()) : null;
    } catch (_) {
      return null;
    }
  }

  static Future<void> clear() async {
    try {
      final dir = Directory('${(await getApplicationDocumentsDirectory()).path}/cache');
      if (dir.existsSync()) dir.deleteSync(recursive: true);
    } catch (_) {}
  }
}
