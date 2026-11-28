import 'package:flutter/material.dart';

import '../main.dart';
import '../theme.dart';
import '../widgets/common.dart';

/// "My complaints": the citizen's complaints, newest first.
class ComplaintsScreen extends StatefulWidget {
  const ComplaintsScreen({super.key});
  @override
  State<ComplaintsScreen> createState() => ComplaintsScreenState();
}

class ComplaintsScreenState extends State<ComplaintsScreen> {
  List<dynamic>? _rows;
  String? _error;

  @override
  void initState() {
    super.initState();
    reload();
  }

  Future<void> reload() async {
    try {
      final r = await NagarSevaApp.services(context).api.get('/api/complaints');
      if (mounted) setState(() { _rows = r as List; _error = null; });
    } catch (e) {
      if (mounted) setState(() => _error = errorText(context, e));
    }
  }

  @override
  Widget build(BuildContext context) {
    final l = tr(context);
    return RefreshIndicator(
      onRefresh: reload,
      child: ListView(padding: const EdgeInsets.all(16), children: [
        if (_error != null) Note(_error!, color: NS.red, icon: Icons.cloud_off),
        if (_rows == null && _error == null) const Padding(padding: EdgeInsets.all(40), child: Center(child: CircularProgressIndicator())),
        if (_rows != null && _rows!.isEmpty) Padding(padding: const EdgeInsets.all(30), child: Center(child: Text(l.noComplaints))),
        for (final r in _rows ?? const [])
          Card(
            child: ListTile(
              contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
              title: Text(categoryLabel(l, r['routing']?['category'] ?? r['classification']['category']),
                  style: const TextStyle(fontWeight: FontWeight.w700, color: NS.forest)),
              subtitle: Padding(
                padding: const EdgeInsets.only(top: 6),
                child: Wrap(spacing: 8, runSpacing: 6, crossAxisAlignment: WrapCrossAlignment.center, children: [
                  StatusPill(r['status']),
                  SeverityPill(r['classification']['severity']),
                  Text('${r['complaint_id']} · ${formatDate(context, r['created_at'])}',
                      style: const TextStyle(fontSize: 12.5, color: NS.muted)),
                ]),
              ),
              trailing: const Icon(Icons.chevron_right),
              onTap: () async {
                await Navigator.push(context, MaterialPageRoute(builder: (_) => ComplaintDetailScreen(data: r)));
                reload();
              },
            ),
          ),
      ]),
    );
  }
}

/// Opens a complaint by id (e.g. from a push notification).
class CitizenComplaintRoute extends StatelessWidget {
  const CitizenComplaintRoute({super.key, required this.complaintId});
  final String complaintId;
  @override
  Widget build(BuildContext context) => FutureBuilder(
        future: NagarSevaApp.services(context).api.get('/api/complaints/$complaintId'),
        builder: (context, snap) {
          if (snap.hasData) return ComplaintDetailScreen(data: snap.data as Map<String, dynamic>);
          return Scaffold(
            appBar: AppBar(title: Text(complaintId)),
            body: Center(child: snap.hasError ? Text(errorText(context, snap.error!)) : const CircularProgressIndicator()),
          );
        },
      );
}

class ComplaintDetailScreen extends StatefulWidget {
  const ComplaintDetailScreen({super.key, required this.data});
  final Map<String, dynamic> data;
  @override
  State<ComplaintDetailScreen> createState() => _ComplaintDetailScreenState();
}

class _ComplaintDetailScreenState extends State<ComplaintDetailScreen> {
  late Map<String, dynamic> d = widget.data;
  final _reason = TextEditingController();
  bool _busy = false;

  Future<void> _refresh() async {
    try {
      final r = await NagarSevaApp.services(context).api.get('/api/complaints/${d['complaint_id']}');
      if (mounted) setState(() => d = Map<String, dynamic>.from(r));
    } catch (_) {}
  }

  Future<void> _reopen() async {
    final l = tr(context);
    if (_reason.text.trim().length < 5) return toast(context, l.reasonTooShort, error: true);
    setState(() => _busy = true);
    try {
      final r = await NagarSevaApp.services(context).api
          .post('/api/complaints/${d['complaint_id']}/reopen', {'reason': _reason.text.trim()});
      if (!mounted) return;
      setState(() => d = Map<String, dynamic>.from(r));
      toast(context, l.reopened);
    } catch (e) {
      if (mounted) toast(context, errorText(context, e), error: true);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final l = tr(context);
    final id = d['complaint_id'];
    final c = d['classification'];
    final dup = d['duplicate'];
    return Scaffold(
      appBar: AppBar(title: Text(id)),
      body: RefreshIndicator(
        onRefresh: _refresh,
        child: ListView(padding: const EdgeInsets.all(16), children: [
          Text(categoryLabel(l, d['routing']?['category'] ?? c['category']), style: Theme.of(context).textTheme.titleLarge),
          const SizedBox(height: 8),
          Wrap(spacing: 8, children: [StatusPill(d['status']), SeverityPill(c['severity'])]),
          const SizedBox(height: 6),
          Text(d['current_department_name'] ?? '', style: const TextStyle(color: NS.muted)),
          if (dup['is_duplicate'] == true) Note(l.linkedTo(dup['master_complaint_id']), color: NS.mustard, icon: Icons.link),
          if (d['rejection_reason'] != null) Note(l.rejectedNote(d['rejection_reason']), color: NS.red, icon: Icons.block),
          if (d['resolution_note'] != null) Note(l.fixedNote(d['resolution_note']), color: NS.sage, icon: Icons.check_circle_outline),
          const SizedBox(height: 8),
          Text(d['complaint']['description']),
          SectionTitle(l.photos),
          Wrap(spacing: 8, runSpacing: 8, children: [
            for (final im in d['images']) AuthImage('/api/complaints/$id/images/${im['image_id']}'),
          ]),
          if ((d['after_images'] as List).isNotEmpty) ...[
            SectionTitle(l.afterFix),
            Wrap(spacing: 8, runSpacing: 8, children: [
              for (final im in d['after_images'])
                AuthImage('/api/complaints/${im['complaint_id']}/images/${im['image_id']}', border: NS.sage),
            ]),
          ],
          SectionTitle(l.whatHappened),
          Timeline(d['timeline'] as List),
          if (d['can_reopen'] == true)
            Card(
              color: NS.clay,
              child: Padding(
                padding: const EdgeInsets.all(14),
                child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
                  Text(l.reopenTitle, style: const TextStyle(fontWeight: FontWeight.w700, color: NS.forest)),
                  Text(l.reopenUntil(formatDate(context, d['reopen_until']))),
                  const SizedBox(height: 8),
                  TextField(controller: _reason, maxLines: 3, decoration: InputDecoration(hintText: l.reopenHint, fillColor: Colors.white)),
                  const SizedBox(height: 8),
                  FilledButton(onPressed: _busy ? null : _reopen, child: Text(l.reopen)),
                ]),
              ),
            ),
          const SizedBox(height: 24),
        ]),
      ),
    );
  }
}
