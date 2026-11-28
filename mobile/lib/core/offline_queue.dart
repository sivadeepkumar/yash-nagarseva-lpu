import 'dart:convert';
import 'dart:io';

import 'package:flutter/foundation.dart';
import 'package:path_provider/path_provider.dart';

import 'api.dart';

/// One field-worker action waiting to be sent (start work / mark resolved).
class PendingAction {
  PendingAction({
    required this.id,
    required this.complaintId,
    required this.action,
    this.note = '',
    this.photoPath,
    this.capture,
    required this.createdAt,
    this.error,
  });

  final String id;
  final String complaintId;
  final String action; // start | resolve
  final String note;
  final String? photoPath;
  final Map<String, dynamic>? capture;
  final DateTime createdAt;
  String? error; // set when the server refused it (needs the worker's attention)

  Map<String, dynamic> toJson() => {
        'id': id, 'complaint_id': complaintId, 'action': action, 'note': note, 'photo_path': photoPath,
        'capture': capture, 'created_at': createdAt.toIso8601String(), 'error': error,
      };

  factory PendingAction.fromJson(Map<String, dynamic> j) => PendingAction(
        id: j['id'], complaintId: j['complaint_id'], action: j['action'], note: j['note'] ?? '',
        photoPath: j['photo_path'], capture: (j['capture'] as Map?)?.cast<String, dynamic>(),
        createdAt: DateTime.parse(j['created_at']), error: j['error'],
      );
}

/// Field workers often have no signal on site. Actions are saved on the phone (with a copy of the photo)
/// and sent in order when the connection is back. The server's rules still decide: if the job changed
/// meanwhile, the action is refused and shown to the worker instead of being forced through.
class OfflineQueue extends ChangeNotifier {
  OfflineQueue(this.api, {Directory? dir}) : _dirOverride = dir;

  final Api api;
  final Directory? _dirOverride;
  final List<PendingAction> items = [];
  bool _syncing = false;
  bool get syncing => _syncing;

  Future<Directory> _dir() async {
    final base = _dirOverride ?? await getApplicationDocumentsDirectory();
    final d = Directory('${base.path}/outbox');
    if (!d.existsSync()) d.createSync(recursive: true);
    return d;
  }

  Future<File> _file() async => File('${(await _dir()).path}/queue.json');

  Future<void> load() async {
    final f = await _file();
    items.clear();
    if (f.existsSync()) {
      try {
        items.addAll((jsonDecode(f.readAsStringSync()) as List).map((e) => PendingAction.fromJson(e)));
      } catch (_) {/* a damaged file is ignored rather than crashing the app */}
    }
    notifyListeners();
  }

  Future<void> _save() async {
    final f = await _file();
    final tmp = File('${f.path}.tmp');
    tmp.writeAsStringSync(jsonEncode(items.map((e) => e.toJson()).toList()));
    tmp.renameSync(f.path); // atomic replace
    notifyListeners();
  }

  int pendingFor(String complaintId) => items.where((i) => i.complaintId == complaintId).length;
  List<PendingAction> get failed => items.where((i) => i.error != null).toList();

  Future<PendingAction> add({required String complaintId, required String action, String note = '',
      File? photo, Map<String, dynamic>? capture}) async {
    final id = '${DateTime.now().microsecondsSinceEpoch}';
    String? kept;
    if (photo != null) {
      kept = '${(await _dir()).path}/$id.jpg';
      await photo.copy(kept); // the picker's temp file may be deleted later
    }
    final a = PendingAction(id: id, complaintId: complaintId, action: action, note: note, photoPath: kept,
        capture: capture, createdAt: DateTime.now());
    items.add(a);
    await _save();
    return a;
  }

  Future<void> remove(PendingAction a) async {
    items.remove(a);
    if (a.photoPath != null) {
      final f = File(a.photoPath!);
      if (f.existsSync()) f.deleteSync();
    }
    await _save();
  }

  /// Send everything waiting, oldest first. Returns how many were sent.
  Future<int> sync() async {
    if (_syncing) return 0;
    _syncing = true;
    notifyListeners();
    var sent = 0;
    try {
      for (final a in List<PendingAction>.from(items)) {
        if (a.error != null) continue; // waiting for the worker to look at it
        try {
          await _sendOne(a);
          await remove(a);
          sent++;
        } on ApiException catch (e) {
          if (e.offline) break; // still no signal: keep the rest in order and try later
          a.error = e.message;
          await _save();
        }
      }
    } finally {
      _syncing = false;
      notifyListeners();
    }
    return sent;
  }

  Future<void> retry(PendingAction a) async {
    a.error = null;
    await _save();
    await sync();
  }

  Future<void> _sendOne(PendingAction a) async {
    for (var attempt = 0; attempt < 2; attempt++) {
      final job = await api.get('/api/staff/complaints/${a.complaintId}') as Map<String, dynamic>;
      final status = job['status'] as String;
      // Already done (e.g. the reply was lost last time): nothing to send.
      if (a.action == 'start' && const ['IN_PROGRESS', 'RESOLVED', 'CLOSED'].contains(status)) return;
      if (a.action == 'resolve' && (status == 'RESOLVED' || status == 'CLOSED')) return;
      if (a.action == 'start' && status != 'ASSIGNED') {
        throw ApiException(409, 'This job is now $status. Check it with your department.');
      }
      try {
        if (a.action == 'start') {
          await api.post('/api/staff/complaints/${a.complaintId}/start', {'version': job['version']});
        } else {
          await api.multipart('/api/staff/complaints/${a.complaintId}/resolve', {
            'version': '${job['version']}',
            'note': a.note,
            if (a.capture != null) 'capture_info': jsonEncode([a.capture]),
          }, [
            if (a.photoPath != null) ('photo', File(a.photoPath!)),
          ]);
        }
        return;
      } on ApiException catch (e) {
        // Version moved on (e.g. a new duplicate report was linked): read again and retry once.
        // Real conflicts (reassigned, rejected) are still refused by the server's status rules.
        if (!e.stale || attempt == 1) rethrow;
      }
    }
  }
}
