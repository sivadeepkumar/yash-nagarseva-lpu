// ignore: unused_import
import 'package:intl/intl.dart' as intl;
import 'app_localizations.dart';

// ignore_for_file: type=lint

/// The translations for Telugu (`te`).
class AppLocalizationsTe extends AppLocalizations {
  AppLocalizationsTe([String locale = 'te']) : super(locale);

  @override
  String get appTitle => 'నగరసేవ';

  @override
  String get tagline =>
      'సమస్యను ఒక్కసారి చెప్పండి. మేము సరైన బృందానికి పంపుతాము.';

  @override
  String get iAmCitizen => 'సమస్యను నమోదు చేయండి';

  @override
  String get iAmCitizenSub =>
      'పౌరుల కోసం. మొబైల్ నంబర్‌తో ఒక్కసారి ధృవీకరించండి.';

  @override
  String get iAmWorker => 'నేను ఫీల్డ్ సిబ్బందిని';

  @override
  String get iAmWorkerSub =>
      'మున్సిపల్ సిబ్బంది. మీ యూజర్‌నేమ్‌తో లాగిన్ అవ్వండి.';

  @override
  String get settings => 'సెట్టింగ్‌లు';

  @override
  String get language => 'భాష';

  @override
  String get serverAddress => 'సర్వర్ చిరునామా';

  @override
  String get serverHint =>
      'మీ నిర్వాహకుడిని అడగండి. ఉదాహరణ: http://192.168.1.20:8000';

  @override
  String get testConnection => 'కనెక్షన్ పరీక్షించండి';

  @override
  String get connectionOk => 'సర్వర్‌కు కనెక్ట్ అయింది.';

  @override
  String get save => 'సేవ్ చేయండి';

  @override
  String get saved => 'సేవ్ అయింది';

  @override
  String get logout => 'లాగ్ అవుట్';

  @override
  String get cancel => 'రద్దు చేయండి';

  @override
  String get retry => 'మళ్లీ ప్రయత్నించండి';

  @override
  String get offlineError =>
      'కనెక్షన్ లేదు. ఇంటర్నెట్ చూసి మళ్లీ ప్రయత్నించండి.';

  @override
  String get verifyTitle => 'సైన్ ఇన్ చేయండి';

  @override
  String get verifyLead =>
      'మీ Google ఖాతాతో సైన్ ఇన్ చేయండి. మొదటిసారి మీ ఆధార్‌ను కూడా ధృవీకరిస్తాము. ఇది ఒక్కసారి, ఒక నిమిషం పడుతుంది.';

  @override
  String get aadhaarNumber => 'ఆధార్ నంబర్';

  @override
  String get aadhaarHint =>
      'మీరు నిజమైన వ్యక్తి అని నిర్ధారించడానికి మాత్రమే. మీ పూర్తి ఆధార్ నంబర్‌ను మేము చూపించము, దాచుకోము.';

  @override
  String get aadhaarInvalid => 'ఆధార్ నంబర్ 12 అంకెలు ఉండాలి.';

  @override
  String get consent =>
      'ఈ ఫిర్యాదు సేవ కోసం నా ఆధార్ ధృవీకరణకు నేను అంగీకరిస్తున్నాను.';

  @override
  String get consentNeeded => 'దయచేసి అంగీకార పెట్టెను టిక్ చేయండి.';

  @override
  String get verifyContinue => 'నిర్ధారించి కొనసాగండి';

  @override
  String get reportTitle => 'సమస్యను నమోదు చేయండి';

  @override
  String get reportLead =>
      'మూడు విషయాలు మాత్రమే. ఏ విభాగం సరిచేయాలో మా AI నిర్ణయిస్తుంది.';

  @override
  String get stepProblem => 'సమస్య ఏమిటి?';

  @override
  String get problemHint =>
      'ఉదాహరణ: బస్ స్టాప్ దగ్గర 4 రోజులుగా చెత్త పేరుకుపోయింది.';

  @override
  String get anyLanguage => 'ఏ భాషలోనైనా రాయండి.';

  @override
  String get stepPhoto => 'ఫోటో జోడించండి';

  @override
  String photoCount(String n) {
    return '3 లో $n ఫోటోలు';
  }

  @override
  String get takePhoto => 'ఫోటో తీయండి';

  @override
  String get fromGallery => 'గ్యాలరీ';

  @override
  String get stepLocation => 'ఇది ఎక్కడ ఉంది?';

  @override
  String get useMyLocation => 'నా స్థానం తీసుకోండి';

  @override
  String get locationNotSet =>
      'ఇంకా స్థానం లేదు. బటన్ నొక్కండి లేదా మ్యాప్‌పై తాకండి.';

  @override
  String get landmark => 'గుర్తు ప్రదేశం (ఐచ్ఛికం)';

  @override
  String get landmarkHint => 'ఉదా: బస్ స్టాప్ దగ్గర';

  @override
  String get submit => 'ఫిర్యాదు పంపండి';

  @override
  String get submitting => 'AI మీ ఫిర్యాదును చదువుతోంది…';

  @override
  String get needDescription => 'దయచేసి సమస్యను కొన్ని మాటల్లో చెప్పండి.';

  @override
  String get needPhoto => 'దయచేసి కనీసం ఒక ఫోటో జోడించండి.';

  @override
  String get needLocation => 'దయచేసి స్థానాన్ని తెలపండి.';

  @override
  String get locationOff =>
      'లొకేషన్ ఆఫ్‌లో ఉంది. ఫోన్ సెట్టింగ్‌లలో ఆన్ చేయండి.';

  @override
  String get locationDenied => 'సమస్యను కనుగొనడానికి లొకేషన్ అనుమతి ఇవ్వండి.';

  @override
  String get registered => 'ఫిర్యాదు నమోదైంది';

  @override
  String get weThink => 'మా అంచనా ప్రకారం ఇది';

  @override
  String get sentTo => 'పంపినది';

  @override
  String get severity => 'తీవ్రత';

  @override
  String linkedTo(String id) {
    return 'ఇది దగ్గరలో ఇప్పటికే $id గా నమోదైంది. మీకు అవే అప్‌డేట్‌లు వస్తాయి.';
  }

  @override
  String get triageNote => 'ఒక అధికారి పరిశీలించి సరైన విభాగానికి పంపుతారు.';

  @override
  String get reportAnother => 'మరొకటి నమోదు చేయండి';

  @override
  String get myComplaints => 'నా ఫిర్యాదులు';

  @override
  String get noComplaints => 'ఇంకా ఫిర్యాదులు లేవు.';

  @override
  String get whatHappened => 'ఇప్పటివరకు ఏమైంది';

  @override
  String get afterFix => 'సరిచేసిన తర్వాత';

  @override
  String fixedNote(String note) {
    return 'సరిచేశారు: $note';
  }

  @override
  String rejectedNote(String reason) {
    return 'అంగీకరించలేదు. కారణం: $reason';
  }

  @override
  String get reopenTitle => 'సరిచేయలేదా?';

  @override
  String reopenUntil(String date) {
    return 'మీరు దీన్ని $date వరకు మళ్లీ తెరవవచ్చు.';
  }

  @override
  String get reopenHint => 'ఇంకా ఏమి తప్పుగా ఉంది?';

  @override
  String get reopen => 'ఫిర్యాదును మళ్లీ తెరవండి';

  @override
  String get reopened => 'మళ్లీ తెరిచారు. విభాగానికి తెలియజేశాము.';

  @override
  String get reasonTooShort => 'దయచేసి కొన్ని మాటలు రాయండి.';

  @override
  String get workerLogin => 'ఫీల్డ్ సిబ్బంది లాగిన్';

  @override
  String get username => 'యూజర్‌నేమ్';

  @override
  String get password => 'పాస్‌వర్డ్';

  @override
  String get login => 'లాగిన్';

  @override
  String get myJobs => 'నా పనులు';

  @override
  String get tabToDo => 'చేయాల్సినవి';

  @override
  String get tabInProgress => 'జరుగుతున్నవి';

  @override
  String get tabDone => 'పూర్తైనవి';

  @override
  String get noJobs => 'ఇక్కడ పనులు లేవు.';

  @override
  String timeLeft(String t) {
    return '$t మిగిలింది';
  }

  @override
  String overdueBy(String t) {
    return '$t ఆలస్యం';
  }

  @override
  String get startWork => 'పని మొదలుపెట్టండి';

  @override
  String get markResolved => 'పరిష్కారమైందని గుర్తించండి';

  @override
  String get afterPhoto => 'స్థలం \'తర్వాతి\' ఫోటో';

  @override
  String get whatDone => 'ఏమి చేశారు?';

  @override
  String get whatDoneHint => 'ఉదా: గుంతను పూడ్చి సమం చేశాం';

  @override
  String get needAfterPhoto => 'ముందు \'తర్వాతి\' ఫోటో జోడించండి.';

  @override
  String get needNote => 'దయచేసి ఏమి చేశారో రాయండి.';

  @override
  String get savedOffline =>
      'సిగ్నల్ లేదు. ఫోన్‌లో సేవ్ అయింది; ఆటోమేటిక్‌గా పంపబడుతుంది.';

  @override
  String get sent => 'పంపించాం.';

  @override
  String waitingUpload(String n) {
    return '$n పంపాల్సి ఉంది';
  }

  @override
  String get syncNow => 'ఇప్పుడు పంపండి';

  @override
  String needsAttention(String message) {
    return 'పంపలేదు: $message';
  }

  @override
  String get deleteItem => 'తొలగించండి';

  @override
  String get openMap => 'మ్యాప్‌లో తెరవండి';

  @override
  String get citizenWrote => 'పౌరుడు రాసింది';

  @override
  String get photos => 'ఫోటోలు';

  @override
  String get cachedNote => 'ఆఫ్‌లైన్: సేవ్ చేసిన పనులు చూపిస్తున్నాం.';

  @override
  String reporters(String n) {
    return '$n మంది దీన్ని తెలిపారు';
  }

  @override
  String get workStarted => 'పని మొదలైంది.';

  @override
  String get resolvedDone => 'పరిష్కారమైందని నమోదైంది. పౌరుడికి తెలియజేశాం.';

  @override
  String get status_REGISTERED => 'నమోదైంది';

  @override
  String get status_UNDER_REVIEW => 'పరిశీలనలో ఉంది';

  @override
  String get status_ASSIGNED => 'సిబ్బందిని నియమించారు';

  @override
  String get status_IN_PROGRESS => 'పని మొదలైంది';

  @override
  String get status_RESOLVED => 'సరిచేశారు';

  @override
  String get status_REJECTED => 'అంగీకరించలేదు';

  @override
  String get status_REOPENED => 'మళ్లీ తెరిచారు';

  @override
  String get status_CLOSED => 'ముగిసింది';

  @override
  String get sev_LOW => 'తక్కువ';

  @override
  String get sev_MEDIUM => 'మధ్యస్థం';

  @override
  String get sev_HIGH => 'ఎక్కువ';

  @override
  String get sev_CRITICAL => 'అత్యవసరం';

  @override
  String get cat_pothole_road_damage => 'గుంత / రోడ్డు పాడైంది';

  @override
  String get cat_garbage_pile => 'చెత్త కుప్ప';

  @override
  String get cat_dead_animal => 'చనిపోయిన జంతువు';

  @override
  String get cat_blocked_drain => 'మురుగు కాలువ మూసుకుపోయింది';

  @override
  String get cat_sewage_overflow => 'మురుగు నీరు పొంగుతోంది';

  @override
  String get cat_waterlogging => 'నీరు నిలిచిపోయింది';

  @override
  String get cat_streetlight_fault => 'వీధి దీపం పనిచేయడం లేదు';

  @override
  String get cat_open_wire => 'తెగిన విద్యుత్ తీగ';

  @override
  String get cat_no_water => 'నీటి సరఫరా లేదు';

  @override
  String get cat_pipe_leak => 'నీటి పైపు లీక్';

  @override
  String get cat_dirty_water => 'మురికి నీరు';

  @override
  String get cat_unclear => 'అధికారి పరిశీలిస్తారు';

  @override
  String pushNew(String id) {
    return '$id పై అప్‌డేట్';
  }

  @override
  String get view => 'చూడండి';

  @override
  String get googleContinue => 'Googleతో కొనసాగండి';

  @override
  String get googleHint =>
      'మీ Google ఖాతాను సైన్ ఇన్ కోసం మాత్రమే ఉపయోగిస్తాము.';

  @override
  String get googleFailed =>
      'Google సైన్-ఇన్ పని చేయలేదు. దయచేసి మళ్ళీ ప్రయత్నించండి.';

  @override
  String get googleStep => 'మీ Google ఖాతా';

  @override
  String get aadhaarStep => 'ఆధార్ నంబర్ (మొదటిసారి మాత్రమే)';

  @override
  String get googleThenAadhaar =>
      'Google ఖాతా ✓  ఇప్పుడు మీ ఆధార్‌ను నిర్ధారించండి (ఈ ఒక్కసారి మాత్రమే).';

  @override
  String get signInNotReady =>
      'సైన్-ఇన్ ఇంకా సిద్ధంగా లేదు, లేదా సర్వర్ అందుబాటులో లేదు. సెట్టింగ్స్ → సర్వర్ చిరునామా చూడండి.';

  @override
  String get aadhaarDemoNote =>
      'డెమో బిల్డ్: ఆధార్ ఫార్మాట్ మాత్రమే తనిఖీ చేయబడుతుంది.';
}
