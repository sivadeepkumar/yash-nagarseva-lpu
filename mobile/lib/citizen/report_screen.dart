import 'package:flutter/material.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:latlong2/latlong.dart';

import '../core/api.dart';
import '../core/capture.dart';
import '../main.dart';
import '../theme.dart';
import '../widgets/common.dart';
import '../widgets/map_tiles.dart';

/// The 3-field complaint form: description, photos (1-3), location.
class ReportScreen extends StatefulWidget {
  const ReportScreen({super.key, required this.onShowComplaints});
  final VoidCallback onShowComplaints;
  @override
  State<ReportScreen> createState() => _ReportScreenState();
}

class _ReportScreenState extends State<ReportScreen> {
  final _desc = TextEditingController();
  final _landmark = TextEditingController();
  final _map = MapController();
  final List<PhotoUpload> _photos = [];
  LatLng? _point;
  double? _accuracy;
  bool _locating = false, _sending = false;
  String? _error;
  Map<String, dynamic>? _result;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) => _locate(quiet: true));
  }

  Future<void> _locate({bool quiet = false}) async {
    final l = tr(context);
    setState(() => _locating = true);
    try {
      final s = await currentSpot();
      setState(() {
        _point = LatLng(s.latitude, s.longitude);
        _accuracy = s.accuracy;
      });
      try {
        _map.move(_point!, 17);
      } catch (_) {/* map not on screen yet; it opens at the point */}
    } on LocationException catch (e) {
      if (!quiet) {
        setState(() => _error = e.problem == LocationProblem.serviceOff ? l.locationOff : l.locationDenied);
      }
    } catch (_) {
      // timeout etc.: the citizen can tap the map instead
    } finally {
      if (mounted) setState(() => _locating = false);
    }
  }

  Future<void> _addPhoto({bool gallery = false}) async {
    if (_photos.length >= 3) return;
    final p = await takePhoto(fromGallery: gallery);
    if (p != null) setState(() => _photos.add(p));
  }

  Future<void> _submit() async {
    final l = tr(context);
    setState(() => _error = null);
    if (_desc.text.trim().length < 5) return setState(() => _error = l.needDescription);
    if (_photos.isEmpty) return setState(() => _error = l.needPhoto);
    if (_point == null) return setState(() => _error = l.needLocation);
    setState(() => _sending = true);
    try {
      final r = await NagarSevaApp.services(context).api.multipart('/api/complaints', {
        'description': _desc.text.trim(),
        'latitude': _point!.latitude.toStringAsFixed(7),
        'longitude': _point!.longitude.toStringAsFixed(7),
        if (_accuracy != null) 'accuracy_m': _accuracy!.toStringAsFixed(1),
        if (_landmark.text.trim().isNotEmpty) 'landmark': _landmark.text.trim(),
        'capture_info': Api.captureJson(_photos),
      }, [
        for (final p in _photos) ('photos', p.file),
      ]);
      setState(() => _result = Map<String, dynamic>.from(r));
    } catch (e) {
      setState(() => _error = errorText(context, e));
    } finally {
      if (mounted) setState(() => _sending = false);
    }
  }

  void _reset() {
    setState(() {
      _result = null;
      _photos.clear();
      _desc.clear();
      _landmark.clear();
    });
    _locate(quiet: true);
  }

  @override
  Widget build(BuildContext context) {
    if (_result != null) return _ResultView(result: _result!, onAnother: _reset, onShowComplaints: widget.onShowComplaints);
    final l = tr(context);
    return ListView(padding: const EdgeInsets.all(16), children: [
      Text(l.reportLead, style: const TextStyle(color: NS.muted)),
      const SizedBox(height: 14),
      Card(
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            StepLabel(1, l.stepProblem),
            TextField(controller: _desc, maxLines: 4, maxLength: 2000,
                decoration: InputDecoration(hintText: l.problemHint, helperText: l.anyLanguage)),
          ]),
        ),
      ),
      Card(
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            StepLabel(2, '${l.stepPhoto} · ${l.photoCount('${_photos.length}')}'),
            Row(children: [
              Expanded(
                child: FilledButton.icon(
                  onPressed: _photos.length >= 3 ? null : () => _addPhoto(),
                  icon: const Icon(Icons.photo_camera),
                  label: Text(l.takePhoto),
                ),
              ),
              const SizedBox(width: 10),
              OutlinedButton.icon(
                onPressed: _photos.length >= 3 ? null : () => _addPhoto(gallery: true),
                icon: const Icon(Icons.photo_library_outlined),
                label: Text(l.fromGallery),
              ),
            ]),
            if (_photos.isNotEmpty) ...[
              const SizedBox(height: 12),
              Wrap(spacing: 10, runSpacing: 10, children: [
                for (final p in _photos)
                  Stack(clipBehavior: Clip.none, children: [
                    ClipRRect(borderRadius: BorderRadius.circular(10),
                        child: Image.file(p.file, width: 92, height: 92, fit: BoxFit.cover)),
                    if (p.capture['source'] == 'camera' && p.capture['latitude'] != null)
                      const Positioned(left: 4, bottom: 4,
                          child: CircleAvatar(radius: 11, backgroundColor: NS.sage,
                              child: Icon(Icons.location_on, size: 14, color: Colors.white))),
                    Positioned(
                      right: -8, top: -8,
                      child: IconButton.filled(
                        style: IconButton.styleFrom(backgroundColor: NS.ink, minimumSize: const Size(28, 28),
                            padding: EdgeInsets.zero),
                        iconSize: 16,
                        onPressed: () => setState(() => _photos.remove(p)),
                        icon: const Icon(Icons.close),
                      ),
                    ),
                  ]),
              ]),
            ],
          ]),
        ),
      ),
      Card(
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            StepLabel(3, l.stepLocation),
            OutlinedButton.icon(
              onPressed: _locating ? null : () => _locate(),
              icon: _locating
                  ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2))
                  : const Icon(Icons.my_location),
              label: Text(l.useMyLocation),
            ),
            const SizedBox(height: 6),
            Text(
              _point == null
                  ? l.locationNotSet
                  : '${_point!.latitude.toStringAsFixed(5)}, ${_point!.longitude.toStringAsFixed(5)}'
                      '${_accuracy != null ? ' (±${_accuracy!.round()} m)' : ''}',
              style: const TextStyle(color: NS.muted, fontSize: 13),
            ),
            const SizedBox(height: 8),
            ClipRRect(
              borderRadius: BorderRadius.circular(12),
              child: SizedBox(
                height: 220,
                child: FlutterMap(
                  mapController: _map,
                  options: MapOptions(
                    initialCenter: _point ?? const LatLng(17.44, 78.35),
                    initialZoom: _point == null ? 11 : 17,
                    onTap: (_, p) => setState(() {
                      _point = p;
                      _accuracy = null; // chosen by hand
                    }),
                  ),
                  children: [
                    osmTiles(),
                    if (_point != null)
                      MarkerLayer(markers: [
                        Marker(point: _point!, width: 40, height: 40, alignment: Alignment.topCenter,
                            child: const Icon(Icons.location_on, color: NS.terra, size: 40)),
                      ]),
                    const OsmAttribution(),
                  ],
                ),
              ),
            ),
            const SizedBox(height: 12),
            TextField(controller: _landmark, maxLength: 120,
                decoration: InputDecoration(labelText: l.landmark, hintText: l.landmarkHint, counterText: '')),
          ]),
        ),
      ),
      if (_error != null) Note(_error!, color: NS.red, icon: Icons.error_outline),
      FilledButton(
        onPressed: _sending ? null : _submit,
        child: _sending
            ? Row(mainAxisSize: MainAxisSize.min, children: [
                const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white)),
                const SizedBox(width: 10),
                Text(l.submitting),
              ])
            : Text(l.submit),
      ),
      const SizedBox(height: 24),
    ]);
  }
}

class _ResultView extends StatelessWidget {
  const _ResultView({required this.result, required this.onAnother, required this.onShowComplaints});
  final Map<String, dynamic> result;
  final VoidCallback onAnother;
  final VoidCallback onShowComplaints;

  @override
  Widget build(BuildContext context) {
    final l = tr(context);
    final c = result['classification'] as Map;
    final d = result['duplicate'] as Map;
    final routing = result['routing'] as Map;
    return ListView(padding: const EdgeInsets.all(16), children: [
      Note(l.registered, color: NS.sage, icon: Icons.check_circle_outline),
      Text(result['complaint_id'], style: Theme.of(context).textTheme.headlineSmall),
      const SizedBox(height: 10),
      if (d['is_duplicate'] == true) Note(l.linkedTo(d['master_complaint_id']), color: NS.mustard, icon: Icons.link),
      if (routing['routing_status'] == 'NEEDS_TRIAGE') Note(l.triageNote, color: NS.blue, icon: Icons.person_search),
      Card(
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            _row(l.weThink, '${categoryLabel(l, routing['category'] ?? c['category'])} (${((c['confidence'] as num) * 100).round()}%)'),
            _row(l.sentTo, result['current_department_name'] ?? ''),
            Padding(
              padding: const EdgeInsets.symmetric(vertical: 6),
              child: Row(children: [
                SizedBox(width: 110, child: Text(l.severity, style: const TextStyle(color: NS.muted))),
                SeverityPill(c['severity']),
              ]),
            ),
          ]),
        ),
      ),
      FilledButton(onPressed: onShowComplaints, child: Text(l.myComplaints)),
      const SizedBox(height: 10),
      OutlinedButton(onPressed: onAnother, child: Text(l.reportAnother)),
    ]);
  }

  Widget _row(String k, String v) => Padding(
        padding: const EdgeInsets.symmetric(vertical: 6),
        child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
          SizedBox(width: 110, child: Text(k, style: const TextStyle(color: NS.muted))),
          Expanded(child: Text(v, style: const TextStyle(fontWeight: FontWeight.w700, color: NS.forest))),
        ]),
      );
}
