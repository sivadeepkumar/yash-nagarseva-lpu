import 'dart:convert';
import 'dart:io';

import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:nagarseva/core/api.dart';
import 'package:nagarseva/core/app_state.dart';
import 'package:nagarseva/core/offline_queue.dart';
import 'package:shared_preferences/shared_preferences.dart';

/// A fake server: job status/version per complaint, records what was sent.
class FakeServer {
  final jobs = <String, Map<String, dynamic>>{};
  final calls = <String>[];
  bool offline = false;
  int staleOnce = 0; // answer the next N writes with "updated by someone else"

  MockClient get client => MockClient((req) async {
        if (offline) throw const SocketException('no network');
        final path = req.url.path;
        calls.add('${req.method} $path');
        final m = RegExp(r'/api/staff/complaints/([^/]+)(?:/(\w+))?$').firstMatch(path);
        if (m == null) return http.Response('{"detail":"Not found"}', 404);
        final job = jobs[m.group(1)];
        if (job == null) return http.Response('{"detail":"Complaint not found."}', 404);
        final action = m.group(2);
        if (action == null) return http.Response(jsonEncode(job), 200);
        if (staleOnce > 0) {
          staleOnce--;
          job['version']++;
          return http.Response('{"detail":"This complaint was updated by someone else. Please reload and try again."}', 409);
        }
        if (action == 'start') {
          if (job['status'] != 'ASSIGNED') return http.Response('{"detail":"Can\'t start"}', 409);
          job['status'] = 'IN_PROGRESS';
        } else if (action == 'resolve') {
          if (!['ASSIGNED', 'IN_PROGRESS'].contains(job['status'])) {
            return http.Response('{"detail":"Can\'t do \'resolve\' while the complaint is ${job['status']}."}', 409);
          }
          job['status'] = 'RESOLVED';
        }
        job['version']++;
        return http.Response(jsonEncode(job), 200);
      });
}

Future<AppState> makeState() async {
  SharedPreferences.setMockInitialValues({});
  FlutterSecureStorage.setMockInitialValues({});
  final s = await AppState.load();
  s.token = 'tok';
  return s;
}

void main() {
  late Directory tmp;
  setUp(() => tmp = Directory.systemTemp.createTempSync('ns_test_'));
  tearDown(() => tmp.deleteSync(recursive: true));

  test('server address is cleaned up', () {
    expect(AppState.normalizeServer('192.168.1.20:8000/'), 'http://192.168.1.20:8000');
    expect(AppState.normalizeServer(' https://city.example.org// '), 'https://city.example.org');
  });

  test('API errors: offline vs server message', () async {
    final state = await makeState();
    final off = Api(state, client: MockClient((_) async => throw const SocketException('x')));
    await expectLater(off.get('/api/me'), throwsA(isA<ApiException>().having((e) => e.offline, 'offline', true)));
    final bad = Api(state, client: MockClient((_) async => http.Response('{"detail":"Wrong OTP."}', 400)));
    await expectLater(bad.get('/x'), throwsA(isA<ApiException>().having((e) => e.message, 'message', 'Wrong OTP.')));
  });

  test('requests carry the bearer token', () async {
    final state = await makeState();
    String? auth;
    final api = Api(state, client: MockClient((r) async {
      auth = r.headers['Authorization'];
      return http.Response('{}', 200);
    }));
    await api.get('/api/me');
    expect(auth, 'Bearer tok');
  });

  test('offline queue keeps actions while offline and sends them in order later', () async {
    final server = FakeServer()..offline = true;
    server.jobs['GRV-1'] = {'complaint_id': 'GRV-1', 'status': 'ASSIGNED', 'version': 3};
    final q = OfflineQueue(Api(await makeState(), client: server.client), dir: tmp);
    await q.load();
    final photo = File('${tmp.path}/after.jpg')..writeAsBytesSync([1, 2, 3]);
    await q.add(complaintId: 'GRV-1', action: 'start');
    await q.add(complaintId: 'GRV-1', action: 'resolve', note: 'Filled the pothole', photo: photo,
        capture: {'source': 'camera', 'latitude': 17.4, 'longitude': 78.3});
    expect(await q.sync(), 0);
    expect(q.items.length, 2);

    // survives an app restart
    final q2 = OfflineQueue(Api(await makeState(), client: server.client), dir: tmp);
    await q2.load();
    expect(q2.items.map((e) => e.action), ['start', 'resolve']);

    server.offline = false;
    expect(await q2.sync(), 2);
    expect(q2.items, isEmpty);
    expect(server.jobs['GRV-1']!['status'], 'RESOLVED');
    expect(server.calls.where((c) => c.startsWith('POST')), [
      'POST /api/staff/complaints/GRV-1/start',
      'POST /api/staff/complaints/GRV-1/resolve',
    ]);
    // the saved photo copy is cleaned up
    expect(Directory('${tmp.path}/outbox').listSync().whereType<File>().where((f) => f.path.endsWith('.jpg')), isEmpty);
  });

  test('a version bump is retried once; a real conflict is shown to the worker', () async {
    final server = FakeServer();
    server.jobs['GRV-2'] = {'complaint_id': 'GRV-2', 'status': 'IN_PROGRESS', 'version': 1};
    server.jobs['GRV-3'] = {'complaint_id': 'GRV-3', 'status': 'REJECTED', 'version': 5};
    final q = OfflineQueue(Api(await makeState(), client: server.client), dir: tmp);
    await q.load();
    await q.add(complaintId: 'GRV-2', action: 'resolve', note: 'Cleared the drain');
    await q.add(complaintId: 'GRV-3', action: 'resolve', note: 'Cleared the drain');
    server.staleOnce = 1;
    expect(await q.sync(), 1);
    expect(server.jobs['GRV-2']!['status'], 'RESOLVED');
    expect(q.items.single.complaintId, 'GRV-3');
    expect(q.failed.single.error, contains('REJECTED'));
  });

  test('already done on the server (reply was lost): nothing is sent twice', () async {
    final server = FakeServer();
    server.jobs['GRV-4'] = {'complaint_id': 'GRV-4', 'status': 'RESOLVED', 'version': 9};
    final q = OfflineQueue(Api(await makeState(), client: server.client), dir: tmp);
    await q.load();
    await q.add(complaintId: 'GRV-4', action: 'resolve', note: 'Done earlier');
    expect(await q.sync(), 1);
    expect(server.calls.where((c) => c.startsWith('POST')), isEmpty);
  });

  test('capture info is sent as a JSON list, one entry per photo', () {
    final s = Api.captureJson([
      PhotoUpload(File('a.jpg'), {'source': 'camera', 'latitude': 1.0}),
      PhotoUpload(File('b.jpg'), {'source': 'gallery'}),
    ]);
    expect(jsonDecode(s), [
      {'source': 'camera', 'latitude': 1.0},
      {'source': 'gallery'},
    ]);
  });
}
