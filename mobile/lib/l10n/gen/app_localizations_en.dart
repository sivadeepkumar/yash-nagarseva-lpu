// ignore: unused_import
import 'package:intl/intl.dart' as intl;
import 'app_localizations.dart';

// ignore_for_file: type=lint

/// The translations for English (`en`).
class AppLocalizationsEn extends AppLocalizations {
  AppLocalizationsEn([String locale = 'en']) : super(locale);

  @override
  String get appTitle => 'NagarSeva';

  @override
  String get tagline => 'Report a problem once. We send it to the right team.';

  @override
  String get iAmCitizen => 'Report a problem';

  @override
  String get iAmCitizenSub =>
      'For citizens. Verify once with your mobile number.';

  @override
  String get iAmWorker => 'I am a field worker';

  @override
  String get iAmWorkerSub => 'Municipal staff. Log in with your username.';

  @override
  String get settings => 'Settings';

  @override
  String get language => 'Language';

  @override
  String get serverAddress => 'Server address';

  @override
  String get serverHint =>
      'Ask your administrator. Example: http://192.168.1.20:8000';

  @override
  String get testConnection => 'Test connection';

  @override
  String get connectionOk => 'Connected to the server.';

  @override
  String get save => 'Save';

  @override
  String get saved => 'Saved';

  @override
  String get logout => 'Log out';

  @override
  String get cancel => 'Cancel';

  @override
  String get retry => 'Try again';

  @override
  String get offlineError =>
      'No connection. Check your internet and try again.';

  @override
  String get verifyTitle => 'Sign in';

  @override
  String get verifyLead =>
      'Sign in with your Google account. The first time, we also confirm your Aadhaar. It takes one minute, once.';

  @override
  String get aadhaarNumber => 'Aadhaar number';

  @override
  String get aadhaarHint =>
      'Used only to confirm you are a real person. We never show or store your full Aadhaar number.';

  @override
  String get aadhaarInvalid => 'Aadhaar number must be 12 digits.';

  @override
  String get consent =>
      'I agree to verify my Aadhaar for this grievance service.';

  @override
  String get consentNeeded => 'Please tick the consent box.';

  @override
  String get verifyContinue => 'Confirm & continue';

  @override
  String get reportTitle => 'Report a problem';

  @override
  String get reportLead =>
      'Three things. Our AI works out which department should fix it.';

  @override
  String get stepProblem => 'What\'s the problem?';

  @override
  String get problemHint =>
      'Example: Garbage has been piling up near the bus stop for 4 days.';

  @override
  String get anyLanguage => 'Type in any language.';

  @override
  String get stepPhoto => 'Add photo';

  @override
  String photoCount(String n) {
    return '$n of 3 photos';
  }

  @override
  String get takePhoto => 'Take photo';

  @override
  String get fromGallery => 'Gallery';

  @override
  String get stepLocation => 'Where is it?';

  @override
  String get useMyLocation => 'Use my location';

  @override
  String get locationNotSet =>
      'No location yet. Tap the button, or tap the map.';

  @override
  String get landmark => 'Landmark (optional)';

  @override
  String get landmarkHint => 'e.g. Near the bus stop';

  @override
  String get submit => 'Submit complaint';

  @override
  String get submitting => 'AI is reading your complaint…';

  @override
  String get needDescription => 'Please describe the problem in a few words.';

  @override
  String get needPhoto => 'Please add at least one photo.';

  @override
  String get needLocation => 'Please share the location.';

  @override
  String get locationOff =>
      'Location is turned off. Turn it on in phone settings.';

  @override
  String get locationDenied => 'Allow location so we can find the problem.';

  @override
  String get registered => 'Complaint registered';

  @override
  String get weThink => 'We think this is';

  @override
  String get sentTo => 'Sent to';

  @override
  String get severity => 'Severity';

  @override
  String linkedTo(String id) {
    return 'Already reported nearby as $id. You will get the same updates.';
  }

  @override
  String get triageNote =>
      'An officer will check it and send it to the right department.';

  @override
  String get reportAnother => 'Report another';

  @override
  String get myComplaints => 'My complaints';

  @override
  String get noComplaints => 'No complaints yet.';

  @override
  String get whatHappened => 'What has happened';

  @override
  String get afterFix => 'After the fix';

  @override
  String fixedNote(String note) {
    return 'Fixed: $note';
  }

  @override
  String rejectedNote(String reason) {
    return 'Not accepted. Reason: $reason';
  }

  @override
  String get reopenTitle => 'Not fixed?';

  @override
  String reopenUntil(String date) {
    return 'You can reopen this until $date.';
  }

  @override
  String get reopenHint => 'What is still wrong?';

  @override
  String get reopen => 'Reopen complaint';

  @override
  String get reopened => 'Reopened. The department has been told.';

  @override
  String get reasonTooShort => 'Please write a few words.';

  @override
  String get workerLogin => 'Field worker login';

  @override
  String get username => 'Username';

  @override
  String get password => 'Password';

  @override
  String get login => 'Log in';

  @override
  String get myJobs => 'My jobs';

  @override
  String get tabToDo => 'To do';

  @override
  String get tabInProgress => 'In progress';

  @override
  String get tabDone => 'Done';

  @override
  String get noJobs => 'No jobs here.';

  @override
  String timeLeft(String t) {
    return '$t left';
  }

  @override
  String overdueBy(String t) {
    return 'Overdue by $t';
  }

  @override
  String get startWork => 'Start work on site';

  @override
  String get markResolved => 'Mark resolved';

  @override
  String get afterPhoto => '\'After\' photo from the site';

  @override
  String get whatDone => 'What was done?';

  @override
  String get whatDoneHint => 'e.g. Pothole filled and levelled';

  @override
  String get needAfterPhoto => 'Add the \'after\' photo first.';

  @override
  String get needNote => 'Please write what was done.';

  @override
  String get savedOffline =>
      'No signal. Saved on the phone; it will be sent automatically.';

  @override
  String get sent => 'Sent.';

  @override
  String waitingUpload(String n) {
    return '$n waiting to send';
  }

  @override
  String get syncNow => 'Send now';

  @override
  String needsAttention(String message) {
    return 'Not sent: $message';
  }

  @override
  String get deleteItem => 'Delete';

  @override
  String get openMap => 'Open in maps';

  @override
  String get citizenWrote => 'What the citizen wrote';

  @override
  String get photos => 'Photos';

  @override
  String get cachedNote => 'Offline: showing saved jobs.';

  @override
  String reporters(String n) {
    return '$n people reported this';
  }

  @override
  String get workStarted => 'Work started.';

  @override
  String get resolvedDone => 'Marked resolved. The citizen has been told.';

  @override
  String get status_REGISTERED => 'Registered';

  @override
  String get status_UNDER_REVIEW => 'Being checked';

  @override
  String get status_ASSIGNED => 'Worker assigned';

  @override
  String get status_IN_PROGRESS => 'Work started';

  @override
  String get status_RESOLVED => 'Fixed';

  @override
  String get status_REJECTED => 'Not accepted';

  @override
  String get status_REOPENED => 'Reopened';

  @override
  String get status_CLOSED => 'Closed';

  @override
  String get sev_LOW => 'Low';

  @override
  String get sev_MEDIUM => 'Medium';

  @override
  String get sev_HIGH => 'High';

  @override
  String get sev_CRITICAL => 'Critical';

  @override
  String get cat_pothole_road_damage => 'Pothole / road damage';

  @override
  String get cat_garbage_pile => 'Garbage pile';

  @override
  String get cat_dead_animal => 'Dead animal';

  @override
  String get cat_blocked_drain => 'Blocked drain';

  @override
  String get cat_sewage_overflow => 'Sewage overflow';

  @override
  String get cat_waterlogging => 'Waterlogging';

  @override
  String get cat_streetlight_fault => 'Streetlight not working';

  @override
  String get cat_open_wire => 'Open electric wire';

  @override
  String get cat_no_water => 'No water supply';

  @override
  String get cat_pipe_leak => 'Water pipe leak';

  @override
  String get cat_dirty_water => 'Dirty water';

  @override
  String get cat_unclear => 'Needs human review';

  @override
  String pushNew(String id) {
    return 'Update on $id';
  }

  @override
  String get view => 'View';

  @override
  String get googleContinue => 'Continue with Google';

  @override
  String get googleHint => 'We only use your Google account to sign you in.';

  @override
  String get googleFailed => 'Google sign-in did not work. Please try again.';

  @override
  String get googleStep => 'Your Google account';

  @override
  String get aadhaarStep => 'Aadhaar number (first time only)';

  @override
  String get googleThenAadhaar =>
      'Google account ✓  Now confirm your Aadhaar (only this once).';

  @override
  String get signInNotReady =>
      'Sign-in is not set up yet, or the server cannot be reached. Check Settings → Server address.';

  @override
  String get aadhaarDemoNote =>
      'Demo build: Aadhaar is checked for format only.';
}
