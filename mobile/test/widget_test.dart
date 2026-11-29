import 'package:flutter/material.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:nagarseva/core/app_state.dart';
import 'package:nagarseva/main.dart';
import 'package:shared_preferences/shared_preferences.dart';

void main() {
  testWidgets('start screen offers citizen and field worker, and switches language', (tester) async {
    SharedPreferences.setMockInitialValues({});
    FlutterSecureStorage.setMockInitialValues({});
    final state = await AppState.load();
    await tester.pumpWidget(NagarSevaApp(state: state));
    await tester.pumpAndSettle();

    expect(find.text('Report a problem'), findsOneWidget);
    expect(find.text('I am a field worker'), findsOneWidget);

    await tester.tap(find.text('తెలుగు'));
    await tester.pumpAndSettle();
    expect(find.text('నేను ఫీల్డ్ సిబ్బందిని'), findsOneWidget);
    expect(state.lang, 'te');

    await tester.tap(find.text('हिन्दी'));
    await tester.pumpAndSettle();
    expect(find.text('मैं फ़ील्ड कर्मचारी हूँ'), findsOneWidget);
  });

  testWidgets('citizen sign-in is Google only, no phone number', (tester) async {
    SharedPreferences.setMockInitialValues({});
    FlutterSecureStorage.setMockInitialValues({});
    await tester.pumpWidget(NagarSevaApp(state: await AppState.load()));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Report a problem'));
    await tester.pumpAndSettle();
    expect(find.text('Sign in'), findsOneWidget);
    expect(find.text('Your Google account'), findsOneWidget);
    // no server in tests, so no Google Client ID: no Google button, a clear message instead
    expect(find.text('Continue with Google'), findsNothing);
    expect(find.textContaining('Sign-in is not set up yet'), findsOneWidget);
    // the phone number / OTP step is gone
    expect(find.text('Send OTP'), findsNothing);
    expect(find.byType(TextField), findsNothing);
  });
}
