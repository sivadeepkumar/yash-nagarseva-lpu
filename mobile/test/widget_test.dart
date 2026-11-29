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

  testWidgets('citizen verify screen opens and checks the mobile number', (tester) async {
    SharedPreferences.setMockInitialValues({});
    FlutterSecureStorage.setMockInitialValues({});
    await tester.pumpWidget(NagarSevaApp(state: await AppState.load()));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Report a problem'));
    await tester.pumpAndSettle();
    expect(find.text('Sign in'), findsOneWidget);
    // no server in tests, so no Google Client ID: the Google button stays hidden
    expect(find.text('Continue with Google'), findsNothing);
    await tester.enterText(find.byType(TextField).first, '12345');
    await tester.tap(find.text('Send OTP'));
    await tester.pumpAndSettle();
    expect(find.text('Enter a valid 10-digit mobile number.'), findsOneWidget);
  });
}
