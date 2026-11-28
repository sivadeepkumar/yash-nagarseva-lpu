import 'package:flutter/material.dart';
import 'package:intl/intl.dart';

import '../core/api.dart';
import '../core/app_state.dart';
import '../l10n/gen/app_localizations.dart';
import '../theme.dart';

AppLocalizations tr(BuildContext context) => AppLocalizations.of(context);

String statusLabel(AppLocalizations l, String s) => switch (s) {
      'REGISTERED' => l.status_REGISTERED,
      'UNDER_REVIEW' => l.status_UNDER_REVIEW,
      'ASSIGNED' => l.status_ASSIGNED,
      'IN_PROGRESS' => l.status_IN_PROGRESS,
      'RESOLVED' => l.status_RESOLVED,
      'REJECTED' => l.status_REJECTED,
      'REOPENED' => l.status_REOPENED,
      'CLOSED' => l.status_CLOSED,
      _ => s,
    };

String severityLabel(AppLocalizations l, String s) => switch (s) {
      'LOW' => l.sev_LOW,
      'MEDIUM' => l.sev_MEDIUM,
      'HIGH' => l.sev_HIGH,
      'CRITICAL' => l.sev_CRITICAL,
      _ => s,
    };

String categoryLabel(AppLocalizations l, String c) => switch (c) {
      'pothole_road_damage' => l.cat_pothole_road_damage,
      'garbage_pile' => l.cat_garbage_pile,
      'dead_animal' => l.cat_dead_animal,
      'blocked_drain' => l.cat_blocked_drain,
      'sewage_overflow' => l.cat_sewage_overflow,
      'waterlogging' => l.cat_waterlogging,
      'streetlight_fault' => l.cat_streetlight_fault,
      'open_wire' => l.cat_open_wire,
      'no_water' => l.cat_no_water,
      'pipe_leak' => l.cat_pipe_leak,
      'dirty_water' => l.cat_dirty_water,
      _ => l.cat_unclear,
    };

/// A user-facing message for any error.
String errorText(BuildContext context, Object e) {
  if (e is ApiException) return e.offline ? tr(context).offlineError : e.message;
  return e.toString();
}

String formatWhen(BuildContext context, String? iso) {
  if (iso == null) return '—';
  final d = DateTime.tryParse(iso)?.toLocal();
  if (d == null) return iso;
  return DateFormat.yMMMd(Localizations.localeOf(context).languageCode).add_jm().format(d);
}

String formatDate(BuildContext context, String? iso) {
  final d = iso == null ? null : DateTime.tryParse(iso)?.toLocal();
  return d == null ? '—' : DateFormat.yMMMd(Localizations.localeOf(context).languageCode).format(d);
}

/// "5 h" / "2 d" / "40 min"
String span(Duration d) {
  final h = d.inMinutes.abs() / 60;
  if (h < 1) return '${d.inMinutes.abs()} min';
  if (h < 48) return '${h.round()} h';
  return '${(h / 24).round()} d';
}

void toast(BuildContext context, String msg, {bool error = false}) {
  ScaffoldMessenger.of(context)
    ..hideCurrentSnackBar()
    ..showSnackBar(SnackBar(content: Text(msg), backgroundColor: error ? NS.red : NS.forest));
}

class Pill extends StatelessWidget {
  const Pill(this.text, this.color, {super.key, this.light = false});
  final String text;
  final Color color;
  final bool light;

  @override
  Widget build(BuildContext context) => Container(
        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 3),
        decoration: BoxDecoration(color: light ? color.withValues(alpha: .14) : color, borderRadius: BorderRadius.circular(999)),
        child: Text(text,
            style: TextStyle(color: light ? color : Colors.white, fontSize: 12.5, fontWeight: FontWeight.w700)),
      );
}

class SeverityPill extends StatelessWidget {
  const SeverityPill(this.severity, {super.key});
  final String severity;
  @override
  Widget build(BuildContext context) => Pill(severityLabel(tr(context), severity), NS.severity(severity));
}

class StatusPill extends StatelessWidget {
  const StatusPill(this.status, {super.key});
  final String status;
  @override
  Widget build(BuildContext context) => Pill(statusLabel(tr(context), status), NS.status(status), light: true);
}

/// Numbered step heading, like the web form (1 terra, 2 mustard, 3 sage).
class StepLabel extends StatelessWidget {
  const StepLabel(this.number, this.text, {super.key});
  final int number;
  final String text;
  @override
  Widget build(BuildContext context) {
    final color = [NS.terra, NS.mustard, NS.sage][(number - 1) % 3];
    return Padding(
      padding: const EdgeInsets.only(bottom: 10),
      child: Row(children: [
        CircleAvatar(radius: 14, backgroundColor: color,
            child: Text('$number', style: const TextStyle(color: Colors.white, fontSize: 14, fontWeight: FontWeight.w700))),
        const SizedBox(width: 10),
        Expanded(child: Text(text, style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 17, color: NS.forest))),
      ]),
    );
  }
}

class SectionTitle extends StatelessWidget {
  const SectionTitle(this.text, {super.key});
  final String text;
  @override
  Widget build(BuildContext context) => Padding(
        padding: const EdgeInsets.only(top: 18, bottom: 8),
        child: Text(text.toUpperCase(),
            style: const TextStyle(fontSize: 12.5, letterSpacing: .6, fontWeight: FontWeight.w700, color: NS.muted)),
      );
}

class Note extends StatelessWidget {
  const Note(this.text, {super.key, this.color = NS.sage, this.icon});
  final String text;
  final Color color;
  final IconData? icon;
  @override
  Widget build(BuildContext context) => Container(
        width: double.infinity,
        margin: const EdgeInsets.symmetric(vertical: 8),
        padding: const EdgeInsets.all(12),
        decoration: BoxDecoration(color: color.withValues(alpha: .12), borderRadius: BorderRadius.circular(10)),
        child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
          if (icon != null) ...[Icon(icon, color: color, size: 20), const SizedBox(width: 8)],
          Expanded(child: Text(text, style: TextStyle(color: Color.lerp(color, Colors.black, .35)))),
        ]),
      );
}

/// A private photo from the API (needs the login token).
class AuthImage extends StatelessWidget {
  const AuthImage(this.path, {super.key, this.size = 104, this.border});
  final String path;
  final double size;
  final Color? border;

  @override
  Widget build(BuildContext context) {
    final state = AppScope.of(context);
    final url = '${state.server}$path';
    final headers = {if (state.token != null) 'Authorization': 'Bearer ${state.token}'};
    return GestureDetector(
      onTap: () => Navigator.of(context).push(MaterialPageRoute(
        builder: (_) => Scaffold(
          backgroundColor: Colors.black,
          appBar: AppBar(backgroundColor: Colors.black),
          body: Center(child: InteractiveViewer(child: Image.network(url, headers: headers))),
        ),
      )),
      child: Container(
        decoration: BoxDecoration(
          borderRadius: BorderRadius.circular(10),
          border: Border.all(color: border ?? NS.line, width: border == null ? 1 : 3),
        ),
        clipBehavior: Clip.antiAlias,
        child: Image.network(url, headers: headers, width: size, height: size, fit: BoxFit.cover,
            errorBuilder: (_, _, _) => SizedBox(
                width: size, height: size, child: const Icon(Icons.image_not_supported_outlined, color: NS.muted))),
      ),
    );
  }
}

/// Status timeline (citizen-facing notes).
class Timeline extends StatelessWidget {
  const Timeline(this.items, {super.key});
  final List<dynamic> items;
  @override
  Widget build(BuildContext context) {
    final l = tr(context);
    return Column(children: [
      for (var i = 0; i < items.length; i++)
        IntrinsicHeight(
          child: Row(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
            SizedBox(
              width: 22,
              child: Column(children: [
                Container(width: 11, height: 11, margin: const EdgeInsets.only(top: 5),
                    decoration: BoxDecoration(shape: BoxShape.circle,
                        color: i == items.length - 1 ? NS.terra : NS.mustard)),
                if (i < items.length - 1) Expanded(child: Container(width: 2, color: NS.line)),
              ]),
            ),
            Expanded(
              child: Padding(
                padding: const EdgeInsets.only(bottom: 14),
                child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                  Text(statusLabel(l, items[i]['status']), style: const TextStyle(fontWeight: FontWeight.w700)),
                  Text(formatWhen(context, items[i]['at']), style: const TextStyle(color: NS.muted, fontSize: 12.5)),
                  if ((items[i]['note'] ?? '').toString().isNotEmpty) Text(items[i]['note']),
                ]),
              ),
            ),
          ]),
        ),
    ]);
  }
}
