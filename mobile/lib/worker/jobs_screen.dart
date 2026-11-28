import 'dart:async';

import 'package:connectivity_plus/connectivity_plus.dart';
import 'package:flutter/material.dart';

import '../core/api.dart';
import '../core/json_cache.dart';
import '../core/offline_queue.dart';
import '../main.dart';
import '../settings_screen.dart';
import '../theme.dart';
import '../widgets/common.dart';
import 'job_detail_screen.dart';

export 'job_detail_screen.dart' show JobDetailRoute;

/// Field worker home: jobs assigned to me, in three tabs, plus the "waiting to send" bar.
class JobsScreen extends StatefulWidget {
  const JobsScreen({super.key});
  @override
  State<JobsScreen> createState() => _JobsScreenState();
}

class _JobsScreenState extends State<JobsScreen> with WidgetsBindingObserver {
  static const tabs = ['assigned', 'in_progress', 'resolved'];
  final Map<String, List<dynamic>> _lists = {};
  bool _cached = false;
  String? _error;
  StreamSubscription? _net;
  late final OfflineQueue _queue = NagarSevaApp.services(context).queue;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    WidgetsBinding.instance.addPostFrameCallback((_) {
      _queue.addListener(_onQueue);
      _syncThenLoad();
    });
    // Back online: send what is waiting, then refresh.
    _net = Connectivity().onConnectivityChanged.listen((r) {
      if (!r.contains(ConnectivityResult.none)) _syncThenLoad();
    });
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState s) {
    if (s == AppLifecycleState.resumed) _syncThenLoad();
  }

  void _onQueue() => mounted ? setState(() {}) : null;

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _queue.removeListener(_onQueue);
    _net?.cancel();
    super.dispose();
  }

  Future<void> _syncThenLoad() async {
    final sent = await _queue.sync();
    if (sent > 0 && mounted) toast(context, tr(context).sent);
    await _load();
  }

  Future<void> _load() async {
    final api = NagarSevaApp.services(context).api;
    try {
      final results = await Future.wait(tabs.map((t) => api.get('/api/staff/complaints?tab=$t')));
      for (var i = 0; i < tabs.length; i++) {
        _lists[tabs[i]] = results[i] as List;
        JsonCache.save('jobs_${tabs[i]}', results[i]);
      }
      if (mounted) setState(() { _cached = false; _error = null; });
      _prefetch(api);
    } on ApiException catch (e) {
      if (e.offline) {
        for (final t in tabs) {
          _lists[t] = (await JsonCache.load('jobs_$t') as List?) ?? [];
        }
        if (mounted) setState(() => _cached = true);
      } else if (mounted) {
        setState(() => _error = e.message);
      }
    }
  }

  /// Save each open job's details so they can be read on site without signal.
  Future<void> _prefetch(Api api) async {
    for (final r in [...?_lists['assigned'], ...?_lists['in_progress']]) {
      try {
        JsonCache.save('job_${r['complaint_id']}', await api.get('/api/staff/complaints/${r['complaint_id']}'));
      } catch (_) {
        return;
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final l = tr(context);
    final pending = _queue.items.length;
    return DefaultTabController(
      length: 3,
      child: Scaffold(
        appBar: AppBar(
          title: Text(l.myJobs),
          actions: [
            IconButton(
              tooltip: l.settings,
              icon: const Icon(Icons.settings_outlined),
              onPressed: () => Navigator.push(context, MaterialPageRoute(builder: (_) => const SettingsScreen())),
            ),
          ],
          bottom: TabBar(
            labelColor: Colors.white,
            unselectedLabelColor: Colors.white70,
            indicatorColor: NS.mustard,
            tabs: [
              Tab(text: '${l.tabToDo} (${_lists['assigned']?.length ?? 0})'),
              Tab(text: l.tabInProgress),
              Tab(text: l.tabDone),
            ],
          ),
        ),
        body: Column(children: [
          if (pending > 0) _QueueBar(queue: _queue, onSync: _syncThenLoad),
          if (_cached) Container(width: double.infinity, color: NS.clay, padding: const EdgeInsets.all(10),
              child: Text(l.cachedNote, style: const TextStyle(color: NS.forest))),
          if (_error != null) Padding(padding: const EdgeInsets.all(12), child: Note(_error!, color: NS.red)),
          Expanded(
            child: TabBarView(children: [
              for (final t in tabs) _JobList(rows: _lists[t], queue: _queue, onRefresh: _syncThenLoad),
            ]),
          ),
        ]),
      ),
    );
  }
}

class _QueueBar extends StatelessWidget {
  const _QueueBar({required this.queue, required this.onSync});
  final OfflineQueue queue;
  final Future<void> Function() onSync;

  @override
  Widget build(BuildContext context) {
    final l = tr(context);
    return Material(
      color: const Color(0xFFF6E9CC),
      child: Column(children: [
        ListTile(
          leading: queue.syncing
              ? const SizedBox(width: 22, height: 22, child: CircularProgressIndicator(strokeWidth: 2))
              : const Icon(Icons.cloud_upload_outlined, color: Color(0xFF7A5A12)),
          title: Text(l.waitingUpload('${queue.items.length}'), style: const TextStyle(color: Color(0xFF7A5A12))),
          trailing: TextButton(onPressed: queue.syncing ? null : onSync, child: Text(l.syncNow)),
        ),
        for (final a in queue.failed)
          ListTile(
            dense: true,
            leading: const Icon(Icons.error_outline, color: NS.red),
            title: Text('${a.complaintId} · ${a.action == 'start' ? l.startWork : l.markResolved}'),
            subtitle: Text(l.needsAttention(a.error ?? '')),
            trailing: Wrap(children: [
              IconButton(tooltip: l.retry, icon: const Icon(Icons.refresh), onPressed: () => queue.retry(a)),
              IconButton(tooltip: l.deleteItem, icon: const Icon(Icons.delete_outline), onPressed: () => queue.remove(a)),
            ]),
          ),
      ]),
    );
  }
}

class _JobList extends StatelessWidget {
  const _JobList({required this.rows, required this.queue, required this.onRefresh});
  final List<dynamic>? rows;
  final OfflineQueue queue;
  final Future<void> Function() onRefresh;

  @override
  Widget build(BuildContext context) {
    final l = tr(context);
    if (rows == null) return const Center(child: CircularProgressIndicator());
    return RefreshIndicator(
      onRefresh: onRefresh,
      child: ListView(padding: const EdgeInsets.all(12), children: [
        if (rows!.isEmpty) Padding(padding: const EdgeInsets.all(40), child: Center(child: Text(l.noJobs))),
        for (final r in rows!) _JobCard(row: r, pending: queue.pendingFor(r['complaint_id']), onBack: onRefresh),
      ]),
    );
  }
}

class _JobCard extends StatelessWidget {
  const _JobCard({required this.row, required this.pending, required this.onBack});
  final Map<String, dynamic> row;
  final int pending;
  final Future<void> Function() onBack;

  @override
  Widget build(BuildContext context) {
    final l = tr(context);
    final deadline = DateTime.tryParse(row['sla_deadline'] ?? '');
    final open = !['RESOLVED', 'CLOSED', 'REJECTED'].contains(row['status']);
    String? sla;
    var late = false;
    if (deadline != null && open) {
      final left = deadline.difference(DateTime.now());
      late = left.isNegative;
      sla = late ? l.overdueBy(span(left)) : l.timeLeft(span(left));
    }
    return Card(
      child: InkWell(
        borderRadius: BorderRadius.circular(14),
        onTap: () async {
          await Navigator.push(context, MaterialPageRoute(builder: (_) => JobDetailScreen(row: row)));
          onBack();
        },
        child: Padding(
          padding: const EdgeInsets.all(14),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Row(children: [
              Expanded(child: Text(categoryLabel(l, row['category']),
                  style: const TextStyle(fontSize: 16.5, fontWeight: FontWeight.w700, color: NS.forest))),
              SeverityPill(row['severity']),
            ]),
            if ((row['ai_summary'] ?? '').toString().isNotEmpty)
              Padding(padding: const EdgeInsets.only(top: 4), child: Text(row['ai_summary'], style: const TextStyle(color: NS.ink))),
            const SizedBox(height: 8),
            Wrap(spacing: 10, runSpacing: 6, crossAxisAlignment: WrapCrossAlignment.center, children: [
              Text(row['complaint_id'], style: const TextStyle(fontSize: 12.5, color: NS.muted, fontFamily: 'monospace')),
              if (sla != null) Text(sla, style: TextStyle(color: late ? NS.red : NS.muted, fontWeight: late ? FontWeight.w700 : null)),
              if ((row['reporter_count'] ?? 1) > 1) Pill(l.reporters('${row['reporter_count']}'), NS.mustard, light: true),
              if (pending > 0) const Icon(Icons.cloud_upload_outlined, size: 18, color: Color(0xFF7A5A12)),
            ]),
          ]),
        ),
      ),
    );
  }
}
