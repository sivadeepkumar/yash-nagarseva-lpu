import 'package:flutter/material.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:latlong2/latlong.dart';
import 'package:url_launcher/url_launcher.dart';

import '../core/api.dart';
import '../core/capture.dart';
import '../core/json_cache.dart';
import '../main.dart';
import '../theme.dart';
import '../widgets/common.dart';
import '../widgets/map_tiles.dart';

/// Opens a job by id (e.g. from a push notification).
class JobDetailRoute extends StatelessWidget {
  const JobDetailRoute({super.key, required this.complaintId});
  final String complaintId;
  @override
  Widget build(BuildContext context) => JobDetailScreen(row: {'complaint_id': complaintId});
}

class JobDetailScreen extends StatefulWidget {
  const JobDetailScreen({super.key, required this.row});
  final Map<String, dynamic> row;
  @override
  State<JobDetailScreen> createState() => _JobDetailScreenState();
}

class _JobDetailScreenState extends State<JobDetailScreen> {
  Map<String, dynamic>? d;
  bool _cached = false, _busy = false;
  String? _error;
  PhotoUpload? _after;
  final _note = TextEditingController();

  String get id => widget.row['complaint_id'];

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) => _load());
  }

  Future<void> _load() async {
    try {
      final r = await NagarSevaApp.services(context).api.get('/api/staff/complaints/$id') as Map<String, dynamic>;
      JsonCache.save('job_$id', r);
      if (mounted) setState(() { d = r; _cached = false; _error = null; });
    } on ApiException catch (e) {
      if (e.offline) {
        final c = await JsonCache.load('job_$id');
        if (mounted) setState(() { d = (c as Map?)?.cast<String, dynamic>() ?? widget.row; _cached = true; });
      } else if (mounted) {
        setState(() => _error = e.message);
      }
    }
  }

  Future<void> _start() async {
    final l = tr(context);
    final services = NagarSevaApp.services(context);
    setState(() => _busy = true);
    try {
      await services.api.post('/api/staff/complaints/$id/start', {'version': d!['version']});
      if (mounted) toast(context, l.workStarted);
      await _load();
    } on ApiException catch (e) {
      if (e.offline) {
        await services.queue.add(complaintId: id, action: 'start');
        if (mounted) {
          toast(context, l.savedOffline);
          setState(() => d = {...d!, 'status': 'IN_PROGRESS'}); // shown locally until it is sent
        }
      } else if (mounted) {
        toast(context, e.message, error: true);
        if (e.stale) _load();
      }
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _resolve() async {
    final l = tr(context);
    if (_after == null) return toast(context, l.needAfterPhoto, error: true);
    if (_note.text.trim().length < 5) return toast(context, l.needNote, error: true);
    final services = NagarSevaApp.services(context);
    setState(() => _busy = true);
    try {
      await services.api.multipart('/api/staff/complaints/$id/resolve', {
        'version': '${d!['version']}',
        'note': _note.text.trim(),
        'capture_info': Api.captureJson([_after!]),
      }, [('photo', _after!.file)]);
      if (mounted) {
        toast(context, l.resolvedDone);
        Navigator.pop(context);
      }
    } on ApiException catch (e) {
      if (e.offline) {
        await services.queue.add(complaintId: id, action: 'resolve', note: _note.text.trim(),
            photo: _after!.file, capture: _after!.capture);
        if (mounted) {
          toast(context, l.savedOffline);
          Navigator.pop(context);
        }
      } else if (mounted) {
        toast(context, e.message, error: true);
        if (e.stale) _load();
      }
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _openMaps() async {
    final lat = d!['latitude'], lng = d!['longitude'];
    final geo = Uri.parse('geo:$lat,$lng?q=$lat,$lng($id)');
    final web = Uri.parse('https://www.openstreetmap.org/?mlat=$lat&mlon=$lng#map=18/$lat/$lng');
    if (!await launchUrl(geo, mode: LaunchMode.externalApplication)) {
      await launchUrl(web, mode: LaunchMode.externalApplication);
    }
  }

  @override
  Widget build(BuildContext context) {
    final l = tr(context);
    final queue = NagarSevaApp.services(context).queue;
    final pending = queue.pendingFor(id);
    bool queued(String action) => queue.items.any((i) => i.complaintId == id && i.action == action);
    if (d == null) {
      return Scaffold(
        appBar: AppBar(title: Text(id)),
        body: Center(child: _error != null ? Padding(padding: const EdgeInsets.all(20), child: Note(_error!, color: NS.red))
            : const CircularProgressIndicator()),
      );
    }
    final status = d!['status'] as String? ?? '';
    final images = (d!['images'] as List?) ?? const [];
    final hasPoint = d!['latitude'] != null;
    // A job started offline can also be resolved offline: the queue sends them in order.
    final canStart = status == 'ASSIGNED' && !queued('start');
    final canResolve = (status == 'ASSIGNED' || status == 'IN_PROGRESS') && !queued('resolve');
    return Scaffold(
      appBar: AppBar(title: Text(id)),
      body: RefreshIndicator(
        onRefresh: _load,
        child: ListView(padding: const EdgeInsets.all(16), children: [
          if (_cached) Note(l.cachedNote, color: NS.mustard, icon: Icons.cloud_off),
          if (pending > 0) Note(l.waitingUpload('$pending'), color: NS.mustard, icon: Icons.cloud_upload_outlined),
          if (d!['category'] != null) Text(categoryLabel(l, d!['category']), style: Theme.of(context).textTheme.titleLarge),
          const SizedBox(height: 8),
          Wrap(spacing: 8, children: [
            if (status.isNotEmpty) StatusPill(status),
            if (d!['severity'] != null) SeverityPill(d!['severity']),
            if ((d!['reporter_count'] ?? 1) > 1) Pill(l.reporters('${d!['reporter_count']}'), NS.mustard, light: true),
          ]),
          if (images.isNotEmpty) ...[
            SectionTitle(l.photos),
            Wrap(spacing: 8, runSpacing: 8, children: [
              for (final im in images)
                AuthImage('/api/staff/complaints/$id/images/${im['image_id']}',
                    border: im['kind'] == 'after' ? NS.sage : null),
            ]),
          ],
          if (d!['description'] != null) ...[
            SectionTitle(l.citizenWrote),
            Text(d!['description']),
            if (d!['landmark'] != null) Padding(padding: const EdgeInsets.only(top: 4),
                child: Text('📍 ${d!['landmark']}', style: const TextStyle(color: NS.muted))),
          ],
          if (hasPoint) ...[
            const SizedBox(height: 14),
            ClipRRect(
              borderRadius: BorderRadius.circular(12),
              child: SizedBox(
                height: 180,
                child: FlutterMap(
                  options: MapOptions(initialCenter: LatLng(d!['latitude'], d!['longitude']), initialZoom: 17),
                  children: [
                    osmTiles(),
                    MarkerLayer(markers: [
                      Marker(point: LatLng(d!['latitude'], d!['longitude']), width: 40, height: 40,
                          alignment: Alignment.topCenter,
                          child: const Icon(Icons.location_on, color: NS.terra, size: 40)),
                    ]),
                    const OsmAttribution(),
                  ],
                ),
              ),
            ),
            TextButton.icon(onPressed: _openMaps, icon: const Icon(Icons.directions), label: Text(l.openMap)),
          ],
          if (canStart) ...[
            const SizedBox(height: 10),
            FilledButton.icon(
              style: FilledButton.styleFrom(backgroundColor: NS.forest),
              onPressed: _busy ? null : _start,
              icon: const Icon(Icons.play_arrow),
              label: Text(l.startWork),
            ),
          ],
          if (canResolve) ...[
            SectionTitle(l.markResolved),
            Text(l.afterPhoto, style: const TextStyle(fontWeight: FontWeight.w600)),
            const SizedBox(height: 8),
            if (_after != null)
              Padding(
                padding: const EdgeInsets.only(bottom: 8),
                child: ClipRRect(borderRadius: BorderRadius.circular(10),
                    child: Image.file(_after!.file, height: 180, width: double.infinity, fit: BoxFit.cover)),
              ),
            Row(children: [
              Expanded(
                child: FilledButton.icon(
                  onPressed: _busy ? null : () async {
                    final p = await takePhoto();
                    if (p != null) setState(() => _after = p);
                  },
                  icon: const Icon(Icons.photo_camera),
                  label: Text(l.takePhoto),
                ),
              ),
              const SizedBox(width: 10),
              OutlinedButton.icon(
                onPressed: _busy ? null : () async {
                  final p = await takePhoto(fromGallery: true);
                  if (p != null) setState(() => _after = p);
                },
                icon: const Icon(Icons.photo_library_outlined),
                label: Text(l.fromGallery),
              ),
            ]),
            const SizedBox(height: 12),
            TextField(controller: _note, maxLines: 3,
                decoration: InputDecoration(labelText: l.whatDone, hintText: l.whatDoneHint)),
            const SizedBox(height: 12),
            FilledButton.icon(
              style: FilledButton.styleFrom(backgroundColor: NS.sage),
              onPressed: _busy ? null : _resolve,
              icon: const Icon(Icons.check),
              label: Text(l.markResolved),
            ),
          ],
          const SizedBox(height: 30),
        ]),
      ),
    );
  }
}
