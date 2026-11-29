import 'dart:async';

import 'package:flutter/foundation.dart';
import 'package:flutter/widgets.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:intl/intl.dart' as intl;

import 'app_localizations_en.dart';
import 'app_localizations_hi.dart';
import 'app_localizations_te.dart';

// ignore_for_file: type=lint

/// Callers can lookup localized strings with an instance of AppLocalizations
/// returned by `AppLocalizations.of(context)`.
///
/// Applications need to include `AppLocalizations.delegate()` in their app's
/// `localizationDelegates` list, and the locales they support in the app's
/// `supportedLocales` list. For example:
///
/// ```dart
/// import 'gen/app_localizations.dart';
///
/// return MaterialApp(
///   localizationsDelegates: AppLocalizations.localizationsDelegates,
///   supportedLocales: AppLocalizations.supportedLocales,
///   home: MyApplicationHome(),
/// );
/// ```
///
/// ## Update pubspec.yaml
///
/// Please make sure to update your pubspec.yaml to include the following
/// packages:
///
/// ```yaml
/// dependencies:
///   # Internationalization support.
///   flutter_localizations:
///     sdk: flutter
///   intl: any # Use the pinned version from flutter_localizations
///
///   # Rest of dependencies
/// ```
///
/// ## iOS Applications
///
/// iOS applications define key application metadata, including supported
/// locales, in an Info.plist file that is built into the application bundle.
/// To configure the locales supported by your app, you’ll need to edit this
/// file.
///
/// First, open your project’s ios/Runner.xcworkspace Xcode workspace file.
/// Then, in the Project Navigator, open the Info.plist file under the Runner
/// project’s Runner folder.
///
/// Next, select the Information Property List item, select Add Item from the
/// Editor menu, then select Localizations from the pop-up menu.
///
/// Select and expand the newly-created Localizations item then, for each
/// locale your application supports, add a new item and select the locale
/// you wish to add from the pop-up menu in the Value field. This list should
/// be consistent with the languages listed in the AppLocalizations.supportedLocales
/// property.
abstract class AppLocalizations {
  AppLocalizations(String locale)
    : localeName = intl.Intl.canonicalizedLocale(locale.toString());

  final String localeName;

  static AppLocalizations of(BuildContext context) {
    return Localizations.of<AppLocalizations>(context, AppLocalizations)!;
  }

  static const LocalizationsDelegate<AppLocalizations> delegate =
      _AppLocalizationsDelegate();

  /// A list of this localizations delegate along with the default localizations
  /// delegates.
  ///
  /// Returns a list of localizations delegates containing this delegate along with
  /// GlobalMaterialLocalizations.delegate, GlobalCupertinoLocalizations.delegate,
  /// and GlobalWidgetsLocalizations.delegate.
  ///
  /// Additional delegates can be added by appending to this list in
  /// MaterialApp. This list does not have to be used at all if a custom list
  /// of delegates is preferred or required.
  static const List<LocalizationsDelegate<dynamic>> localizationsDelegates =
      <LocalizationsDelegate<dynamic>>[
        delegate,
        GlobalMaterialLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
      ];

  /// A list of this localizations delegate's supported locales.
  static const List<Locale> supportedLocales = <Locale>[
    Locale('en'),
    Locale('hi'),
    Locale('te'),
  ];

  /// No description provided for @appTitle.
  ///
  /// In en, this message translates to:
  /// **'NagarSeva'**
  String get appTitle;

  /// No description provided for @tagline.
  ///
  /// In en, this message translates to:
  /// **'Report a problem once. We send it to the right team.'**
  String get tagline;

  /// No description provided for @iAmCitizen.
  ///
  /// In en, this message translates to:
  /// **'Report a problem'**
  String get iAmCitizen;

  /// No description provided for @iAmCitizenSub.
  ///
  /// In en, this message translates to:
  /// **'For citizens. Verify once with your mobile number.'**
  String get iAmCitizenSub;

  /// No description provided for @iAmWorker.
  ///
  /// In en, this message translates to:
  /// **'I am a field worker'**
  String get iAmWorker;

  /// No description provided for @iAmWorkerSub.
  ///
  /// In en, this message translates to:
  /// **'Municipal staff. Log in with your username.'**
  String get iAmWorkerSub;

  /// No description provided for @settings.
  ///
  /// In en, this message translates to:
  /// **'Settings'**
  String get settings;

  /// No description provided for @language.
  ///
  /// In en, this message translates to:
  /// **'Language'**
  String get language;

  /// No description provided for @serverAddress.
  ///
  /// In en, this message translates to:
  /// **'Server address'**
  String get serverAddress;

  /// No description provided for @serverHint.
  ///
  /// In en, this message translates to:
  /// **'Ask your administrator. Example: http://192.168.1.20:8000'**
  String get serverHint;

  /// No description provided for @testConnection.
  ///
  /// In en, this message translates to:
  /// **'Test connection'**
  String get testConnection;

  /// No description provided for @connectionOk.
  ///
  /// In en, this message translates to:
  /// **'Connected to the server.'**
  String get connectionOk;

  /// No description provided for @save.
  ///
  /// In en, this message translates to:
  /// **'Save'**
  String get save;

  /// No description provided for @saved.
  ///
  /// In en, this message translates to:
  /// **'Saved'**
  String get saved;

  /// No description provided for @logout.
  ///
  /// In en, this message translates to:
  /// **'Log out'**
  String get logout;

  /// No description provided for @cancel.
  ///
  /// In en, this message translates to:
  /// **'Cancel'**
  String get cancel;

  /// No description provided for @retry.
  ///
  /// In en, this message translates to:
  /// **'Try again'**
  String get retry;

  /// No description provided for @offlineError.
  ///
  /// In en, this message translates to:
  /// **'No connection. Check your internet and try again.'**
  String get offlineError;

  /// No description provided for @verifyTitle.
  ///
  /// In en, this message translates to:
  /// **'Sign in'**
  String get verifyTitle;

  /// No description provided for @verifyLead.
  ///
  /// In en, this message translates to:
  /// **'Use your Google account or your mobile number. It takes one minute, once.'**
  String get verifyLead;

  /// No description provided for @mobileNumber.
  ///
  /// In en, this message translates to:
  /// **'Mobile number'**
  String get mobileNumber;

  /// No description provided for @mobileInvalid.
  ///
  /// In en, this message translates to:
  /// **'Enter a valid 10-digit mobile number.'**
  String get mobileInvalid;

  /// No description provided for @sendOtp.
  ///
  /// In en, this message translates to:
  /// **'Send OTP'**
  String get sendOtp;

  /// No description provided for @resendOtp.
  ///
  /// In en, this message translates to:
  /// **'Resend'**
  String get resendOtp;

  /// No description provided for @enterOtp.
  ///
  /// In en, this message translates to:
  /// **'Enter OTP'**
  String get enterOtp;

  /// No description provided for @demoOtp.
  ///
  /// In en, this message translates to:
  /// **'Demo mode: your OTP is {otp}'**
  String demoOtp(String otp);

  /// No description provided for @aadhaarNumber.
  ///
  /// In en, this message translates to:
  /// **'Aadhaar number'**
  String get aadhaarNumber;

  /// No description provided for @aadhaarHint.
  ///
  /// In en, this message translates to:
  /// **'Used only to confirm you are a real person. We never show or store your full Aadhaar number.'**
  String get aadhaarHint;

  /// No description provided for @aadhaarInvalid.
  ///
  /// In en, this message translates to:
  /// **'Aadhaar number must be 12 digits.'**
  String get aadhaarInvalid;

  /// No description provided for @consent.
  ///
  /// In en, this message translates to:
  /// **'I agree to verify my Aadhaar for this grievance service.'**
  String get consent;

  /// No description provided for @consentNeeded.
  ///
  /// In en, this message translates to:
  /// **'Please tick the consent box.'**
  String get consentNeeded;

  /// No description provided for @verifyContinue.
  ///
  /// In en, this message translates to:
  /// **'Sign in & continue'**
  String get verifyContinue;

  /// No description provided for @reportTitle.
  ///
  /// In en, this message translates to:
  /// **'Report a problem'**
  String get reportTitle;

  /// No description provided for @reportLead.
  ///
  /// In en, this message translates to:
  /// **'Three things. Our AI works out which department should fix it.'**
  String get reportLead;

  /// No description provided for @stepProblem.
  ///
  /// In en, this message translates to:
  /// **'What\'s the problem?'**
  String get stepProblem;

  /// No description provided for @problemHint.
  ///
  /// In en, this message translates to:
  /// **'Example: Garbage has been piling up near the bus stop for 4 days.'**
  String get problemHint;

  /// No description provided for @anyLanguage.
  ///
  /// In en, this message translates to:
  /// **'Type in any language.'**
  String get anyLanguage;

  /// No description provided for @stepPhoto.
  ///
  /// In en, this message translates to:
  /// **'Add photo'**
  String get stepPhoto;

  /// No description provided for @photoCount.
  ///
  /// In en, this message translates to:
  /// **'{n} of 3 photos'**
  String photoCount(String n);

  /// No description provided for @takePhoto.
  ///
  /// In en, this message translates to:
  /// **'Take photo'**
  String get takePhoto;

  /// No description provided for @fromGallery.
  ///
  /// In en, this message translates to:
  /// **'Gallery'**
  String get fromGallery;

  /// No description provided for @stepLocation.
  ///
  /// In en, this message translates to:
  /// **'Where is it?'**
  String get stepLocation;

  /// No description provided for @useMyLocation.
  ///
  /// In en, this message translates to:
  /// **'Use my location'**
  String get useMyLocation;

  /// No description provided for @locationNotSet.
  ///
  /// In en, this message translates to:
  /// **'No location yet. Tap the button, or tap the map.'**
  String get locationNotSet;

  /// No description provided for @landmark.
  ///
  /// In en, this message translates to:
  /// **'Landmark (optional)'**
  String get landmark;

  /// No description provided for @landmarkHint.
  ///
  /// In en, this message translates to:
  /// **'e.g. Near the bus stop'**
  String get landmarkHint;

  /// No description provided for @submit.
  ///
  /// In en, this message translates to:
  /// **'Submit complaint'**
  String get submit;

  /// No description provided for @submitting.
  ///
  /// In en, this message translates to:
  /// **'AI is reading your complaint…'**
  String get submitting;

  /// No description provided for @needDescription.
  ///
  /// In en, this message translates to:
  /// **'Please describe the problem in a few words.'**
  String get needDescription;

  /// No description provided for @needPhoto.
  ///
  /// In en, this message translates to:
  /// **'Please add at least one photo.'**
  String get needPhoto;

  /// No description provided for @needLocation.
  ///
  /// In en, this message translates to:
  /// **'Please share the location.'**
  String get needLocation;

  /// No description provided for @locationOff.
  ///
  /// In en, this message translates to:
  /// **'Location is turned off. Turn it on in phone settings.'**
  String get locationOff;

  /// No description provided for @locationDenied.
  ///
  /// In en, this message translates to:
  /// **'Allow location so we can find the problem.'**
  String get locationDenied;

  /// No description provided for @registered.
  ///
  /// In en, this message translates to:
  /// **'Complaint registered'**
  String get registered;

  /// No description provided for @weThink.
  ///
  /// In en, this message translates to:
  /// **'We think this is'**
  String get weThink;

  /// No description provided for @sentTo.
  ///
  /// In en, this message translates to:
  /// **'Sent to'**
  String get sentTo;

  /// No description provided for @severity.
  ///
  /// In en, this message translates to:
  /// **'Severity'**
  String get severity;

  /// No description provided for @linkedTo.
  ///
  /// In en, this message translates to:
  /// **'Already reported nearby as {id}. You will get the same updates.'**
  String linkedTo(String id);

  /// No description provided for @triageNote.
  ///
  /// In en, this message translates to:
  /// **'An officer will check it and send it to the right department.'**
  String get triageNote;

  /// No description provided for @reportAnother.
  ///
  /// In en, this message translates to:
  /// **'Report another'**
  String get reportAnother;

  /// No description provided for @myComplaints.
  ///
  /// In en, this message translates to:
  /// **'My complaints'**
  String get myComplaints;

  /// No description provided for @noComplaints.
  ///
  /// In en, this message translates to:
  /// **'No complaints yet.'**
  String get noComplaints;

  /// No description provided for @whatHappened.
  ///
  /// In en, this message translates to:
  /// **'What has happened'**
  String get whatHappened;

  /// No description provided for @afterFix.
  ///
  /// In en, this message translates to:
  /// **'After the fix'**
  String get afterFix;

  /// No description provided for @fixedNote.
  ///
  /// In en, this message translates to:
  /// **'Fixed: {note}'**
  String fixedNote(String note);

  /// No description provided for @rejectedNote.
  ///
  /// In en, this message translates to:
  /// **'Not accepted. Reason: {reason}'**
  String rejectedNote(String reason);

  /// No description provided for @reopenTitle.
  ///
  /// In en, this message translates to:
  /// **'Not fixed?'**
  String get reopenTitle;

  /// No description provided for @reopenUntil.
  ///
  /// In en, this message translates to:
  /// **'You can reopen this until {date}.'**
  String reopenUntil(String date);

  /// No description provided for @reopenHint.
  ///
  /// In en, this message translates to:
  /// **'What is still wrong?'**
  String get reopenHint;

  /// No description provided for @reopen.
  ///
  /// In en, this message translates to:
  /// **'Reopen complaint'**
  String get reopen;

  /// No description provided for @reopened.
  ///
  /// In en, this message translates to:
  /// **'Reopened. The department has been told.'**
  String get reopened;

  /// No description provided for @reasonTooShort.
  ///
  /// In en, this message translates to:
  /// **'Please write a few words.'**
  String get reasonTooShort;

  /// No description provided for @workerLogin.
  ///
  /// In en, this message translates to:
  /// **'Field worker login'**
  String get workerLogin;

  /// No description provided for @username.
  ///
  /// In en, this message translates to:
  /// **'Username'**
  String get username;

  /// No description provided for @password.
  ///
  /// In en, this message translates to:
  /// **'Password'**
  String get password;

  /// No description provided for @login.
  ///
  /// In en, this message translates to:
  /// **'Log in'**
  String get login;

  /// No description provided for @myJobs.
  ///
  /// In en, this message translates to:
  /// **'My jobs'**
  String get myJobs;

  /// No description provided for @tabToDo.
  ///
  /// In en, this message translates to:
  /// **'To do'**
  String get tabToDo;

  /// No description provided for @tabInProgress.
  ///
  /// In en, this message translates to:
  /// **'In progress'**
  String get tabInProgress;

  /// No description provided for @tabDone.
  ///
  /// In en, this message translates to:
  /// **'Done'**
  String get tabDone;

  /// No description provided for @noJobs.
  ///
  /// In en, this message translates to:
  /// **'No jobs here.'**
  String get noJobs;

  /// No description provided for @timeLeft.
  ///
  /// In en, this message translates to:
  /// **'{t} left'**
  String timeLeft(String t);

  /// No description provided for @overdueBy.
  ///
  /// In en, this message translates to:
  /// **'Overdue by {t}'**
  String overdueBy(String t);

  /// No description provided for @startWork.
  ///
  /// In en, this message translates to:
  /// **'Start work on site'**
  String get startWork;

  /// No description provided for @markResolved.
  ///
  /// In en, this message translates to:
  /// **'Mark resolved'**
  String get markResolved;

  /// No description provided for @afterPhoto.
  ///
  /// In en, this message translates to:
  /// **'\'After\' photo from the site'**
  String get afterPhoto;

  /// No description provided for @whatDone.
  ///
  /// In en, this message translates to:
  /// **'What was done?'**
  String get whatDone;

  /// No description provided for @whatDoneHint.
  ///
  /// In en, this message translates to:
  /// **'e.g. Pothole filled and levelled'**
  String get whatDoneHint;

  /// No description provided for @needAfterPhoto.
  ///
  /// In en, this message translates to:
  /// **'Add the \'after\' photo first.'**
  String get needAfterPhoto;

  /// No description provided for @needNote.
  ///
  /// In en, this message translates to:
  /// **'Please write what was done.'**
  String get needNote;

  /// No description provided for @savedOffline.
  ///
  /// In en, this message translates to:
  /// **'No signal. Saved on the phone; it will be sent automatically.'**
  String get savedOffline;

  /// No description provided for @sent.
  ///
  /// In en, this message translates to:
  /// **'Sent.'**
  String get sent;

  /// No description provided for @waitingUpload.
  ///
  /// In en, this message translates to:
  /// **'{n} waiting to send'**
  String waitingUpload(String n);

  /// No description provided for @syncNow.
  ///
  /// In en, this message translates to:
  /// **'Send now'**
  String get syncNow;

  /// No description provided for @needsAttention.
  ///
  /// In en, this message translates to:
  /// **'Not sent: {message}'**
  String needsAttention(String message);

  /// No description provided for @deleteItem.
  ///
  /// In en, this message translates to:
  /// **'Delete'**
  String get deleteItem;

  /// No description provided for @openMap.
  ///
  /// In en, this message translates to:
  /// **'Open in maps'**
  String get openMap;

  /// No description provided for @citizenWrote.
  ///
  /// In en, this message translates to:
  /// **'What the citizen wrote'**
  String get citizenWrote;

  /// No description provided for @photos.
  ///
  /// In en, this message translates to:
  /// **'Photos'**
  String get photos;

  /// No description provided for @cachedNote.
  ///
  /// In en, this message translates to:
  /// **'Offline: showing saved jobs.'**
  String get cachedNote;

  /// No description provided for @reporters.
  ///
  /// In en, this message translates to:
  /// **'{n} people reported this'**
  String reporters(String n);

  /// No description provided for @workStarted.
  ///
  /// In en, this message translates to:
  /// **'Work started.'**
  String get workStarted;

  /// No description provided for @resolvedDone.
  ///
  /// In en, this message translates to:
  /// **'Marked resolved. The citizen has been told.'**
  String get resolvedDone;

  /// No description provided for @status_REGISTERED.
  ///
  /// In en, this message translates to:
  /// **'Registered'**
  String get status_REGISTERED;

  /// No description provided for @status_UNDER_REVIEW.
  ///
  /// In en, this message translates to:
  /// **'Being checked'**
  String get status_UNDER_REVIEW;

  /// No description provided for @status_ASSIGNED.
  ///
  /// In en, this message translates to:
  /// **'Worker assigned'**
  String get status_ASSIGNED;

  /// No description provided for @status_IN_PROGRESS.
  ///
  /// In en, this message translates to:
  /// **'Work started'**
  String get status_IN_PROGRESS;

  /// No description provided for @status_RESOLVED.
  ///
  /// In en, this message translates to:
  /// **'Fixed'**
  String get status_RESOLVED;

  /// No description provided for @status_REJECTED.
  ///
  /// In en, this message translates to:
  /// **'Not accepted'**
  String get status_REJECTED;

  /// No description provided for @status_REOPENED.
  ///
  /// In en, this message translates to:
  /// **'Reopened'**
  String get status_REOPENED;

  /// No description provided for @status_CLOSED.
  ///
  /// In en, this message translates to:
  /// **'Closed'**
  String get status_CLOSED;

  /// No description provided for @sev_LOW.
  ///
  /// In en, this message translates to:
  /// **'Low'**
  String get sev_LOW;

  /// No description provided for @sev_MEDIUM.
  ///
  /// In en, this message translates to:
  /// **'Medium'**
  String get sev_MEDIUM;

  /// No description provided for @sev_HIGH.
  ///
  /// In en, this message translates to:
  /// **'High'**
  String get sev_HIGH;

  /// No description provided for @sev_CRITICAL.
  ///
  /// In en, this message translates to:
  /// **'Critical'**
  String get sev_CRITICAL;

  /// No description provided for @cat_pothole_road_damage.
  ///
  /// In en, this message translates to:
  /// **'Pothole / road damage'**
  String get cat_pothole_road_damage;

  /// No description provided for @cat_garbage_pile.
  ///
  /// In en, this message translates to:
  /// **'Garbage pile'**
  String get cat_garbage_pile;

  /// No description provided for @cat_dead_animal.
  ///
  /// In en, this message translates to:
  /// **'Dead animal'**
  String get cat_dead_animal;

  /// No description provided for @cat_blocked_drain.
  ///
  /// In en, this message translates to:
  /// **'Blocked drain'**
  String get cat_blocked_drain;

  /// No description provided for @cat_sewage_overflow.
  ///
  /// In en, this message translates to:
  /// **'Sewage overflow'**
  String get cat_sewage_overflow;

  /// No description provided for @cat_waterlogging.
  ///
  /// In en, this message translates to:
  /// **'Waterlogging'**
  String get cat_waterlogging;

  /// No description provided for @cat_streetlight_fault.
  ///
  /// In en, this message translates to:
  /// **'Streetlight not working'**
  String get cat_streetlight_fault;

  /// No description provided for @cat_open_wire.
  ///
  /// In en, this message translates to:
  /// **'Open electric wire'**
  String get cat_open_wire;

  /// No description provided for @cat_no_water.
  ///
  /// In en, this message translates to:
  /// **'No water supply'**
  String get cat_no_water;

  /// No description provided for @cat_pipe_leak.
  ///
  /// In en, this message translates to:
  /// **'Water pipe leak'**
  String get cat_pipe_leak;

  /// No description provided for @cat_dirty_water.
  ///
  /// In en, this message translates to:
  /// **'Dirty water'**
  String get cat_dirty_water;

  /// No description provided for @cat_unclear.
  ///
  /// In en, this message translates to:
  /// **'Needs human review'**
  String get cat_unclear;

  /// No description provided for @pushNew.
  ///
  /// In en, this message translates to:
  /// **'Update on {id}'**
  String pushNew(String id);

  /// No description provided for @view.
  ///
  /// In en, this message translates to:
  /// **'View'**
  String get view;

  /// No description provided for @googleContinue.
  ///
  /// In en, this message translates to:
  /// **'Continue with Google'**
  String get googleContinue;

  /// No description provided for @googleHint.
  ///
  /// In en, this message translates to:
  /// **'We only use your Google account to sign you in.'**
  String get googleHint;

  /// No description provided for @orUseMobile.
  ///
  /// In en, this message translates to:
  /// **'or use your mobile number'**
  String get orUseMobile;

  /// No description provided for @googleFailed.
  ///
  /// In en, this message translates to:
  /// **'Google sign-in did not work. Try again or use your mobile number.'**
  String get googleFailed;
}

class _AppLocalizationsDelegate
    extends LocalizationsDelegate<AppLocalizations> {
  const _AppLocalizationsDelegate();

  @override
  Future<AppLocalizations> load(Locale locale) {
    return SynchronousFuture<AppLocalizations>(lookupAppLocalizations(locale));
  }

  @override
  bool isSupported(Locale locale) =>
      <String>['en', 'hi', 'te'].contains(locale.languageCode);

  @override
  bool shouldReload(_AppLocalizationsDelegate old) => false;
}

AppLocalizations lookupAppLocalizations(Locale locale) {
  // Lookup logic when only language code is specified.
  switch (locale.languageCode) {
    case 'en':
      return AppLocalizationsEn();
    case 'hi':
      return AppLocalizationsHi();
    case 'te':
      return AppLocalizationsTe();
  }

  throw FlutterError(
    'AppLocalizations.delegate failed to load unsupported locale "$locale". This is likely '
    'an issue with the localizations generation tool. Please file an issue '
    'on GitHub with a reproducible sample app and the gen-l10n configuration '
    'that was used.',
  );
}
