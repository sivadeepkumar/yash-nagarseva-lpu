import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';

import 'citizen/citizen_home.dart';
import 'core/api.dart';
import 'core/app_state.dart';
import 'core/offline_queue.dart';
import 'core/push.dart';
import 'l10n/gen/app_localizations.dart';
import 'start_screen.dart';
import 'theme.dart';
import 'worker/jobs_screen.dart';

final navigatorKey = GlobalKey<NavigatorState>();
final messengerKey = GlobalKey<ScaffoldMessengerState>();

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  final state = await AppState.load();
  await Push.init();
  runApp(NagarSevaApp(state: state));
}

/// Services shared by all screens.
class Services {
  Services(AppState state)
      : api = Api(state),
        queue = OfflineQueue(Api(state));
  final Api api;
  final OfflineQueue queue;
}

class NagarSevaApp extends StatefulWidget {
  const NagarSevaApp({super.key, required this.state});
  final AppState state;

  static Services services(BuildContext context) => context.findAncestorStateOfType<_NagarSevaAppState>()!.services;

  @override
  State<NagarSevaApp> createState() => _NagarSevaAppState();
}

class _NagarSevaAppState extends State<NagarSevaApp> {
  late final Services services = Services(widget.state);
  final _subs = <StreamSubscription>[];

  @override
  void initState() {
    super.initState();
    services.queue.load();
    if (widget.state.loggedIn) Push.register(services.api, widget.state);
    _subs.add(Push.foreground.stream.listen((m) {
      final (title, id) = m;
      messengerKey.currentState?.showSnackBar(SnackBar(content: Text(title.isEmpty ? id : '$title · $id')));
    }));
    _subs.add(Push.opened.stream.listen(_openFromPush));
  }

  void _openFromPush(String complaintId) {
    final nav = navigatorKey.currentState;
    if (nav == null || !widget.state.loggedIn) return;
    if (widget.state.mode == AppMode.worker) {
      nav.push(MaterialPageRoute(builder: (_) => JobDetailRoute(complaintId: complaintId)));
    } else {
      nav.push(MaterialPageRoute(builder: (_) => CitizenComplaintRoute(complaintId: complaintId)));
    }
  }

  @override
  void dispose() {
    for (final s in _subs) {
      s.cancel();
    }
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return AppScope(
      state: widget.state,
      child: ListenableBuilder(
        listenable: widget.state,
        builder: (context, _) => MaterialApp(
          navigatorKey: navigatorKey,
          scaffoldMessengerKey: messengerKey,
          onGenerateTitle: (c) => AppLocalizations.of(c).appTitle,
          debugShowCheckedModeBanner: false,
          theme: buildTheme(),
          locale: Locale(widget.state.lang),
          supportedLocales: AppLocalizations.supportedLocales,
          localizationsDelegates: const [
            AppLocalizations.delegate,
            GlobalMaterialLocalizations.delegate,
            GlobalWidgetsLocalizations.delegate,
            GlobalCupertinoLocalizations.delegate,
          ],
          home: switch (widget.state.loggedIn ? widget.state.mode : AppMode.none) {
            AppMode.citizen => const CitizenHome(),
            AppMode.worker => const JobsScreen(),
            AppMode.none => const StartScreen(),
          },
        ),
      ),
    );
  }
}
