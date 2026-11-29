// ignore: unused_import
import 'package:intl/intl.dart' as intl;
import 'app_localizations.dart';

// ignore_for_file: type=lint

/// The translations for Hindi (`hi`).
class AppLocalizationsHi extends AppLocalizations {
  AppLocalizationsHi([String locale = 'hi']) : super(locale);

  @override
  String get appTitle => 'नगरसेवा';

  @override
  String get tagline => 'समस्या एक बार बताइए। हम उसे सही टीम तक पहुँचाएँगे।';

  @override
  String get iAmCitizen => 'समस्या दर्ज करें';

  @override
  String get iAmCitizenSub =>
      'नागरिकों के लिए। मोबाइल नंबर से एक बार सत्यापन करें।';

  @override
  String get iAmWorker => 'मैं फ़ील्ड कर्मचारी हूँ';

  @override
  String get iAmWorkerSub => 'नगर निगम कर्मचारी। अपने यूज़रनेम से लॉग इन करें।';

  @override
  String get settings => 'सेटिंग्स';

  @override
  String get language => 'भाषा';

  @override
  String get serverAddress => 'सर्वर का पता';

  @override
  String get serverHint =>
      'अपने व्यवस्थापक से पूछें। उदाहरण: http://192.168.1.20:8000';

  @override
  String get testConnection => 'कनेक्शन जाँचें';

  @override
  String get connectionOk => 'सर्वर से जुड़ गए।';

  @override
  String get save => 'सहेजें';

  @override
  String get saved => 'सहेजा गया';

  @override
  String get logout => 'लॉग आउट';

  @override
  String get cancel => 'रद्द करें';

  @override
  String get retry => 'फिर से कोशिश करें';

  @override
  String get offlineError => 'कनेक्शन नहीं है। इंटरनेट जाँचकर फिर कोशिश करें।';

  @override
  String get verifyTitle => 'साइन इन करें';

  @override
  String get verifyLead =>
      'अपने Google खाते से साइन इन करें। पहली बार हम आपका आधार भी जाँचते हैं। इसमें एक बार, एक मिनट लगता है।';

  @override
  String get aadhaarNumber => 'आधार नंबर';

  @override
  String get aadhaarHint =>
      'केवल यह पुष्टि करने के लिए कि आप असली व्यक्ति हैं। हम आपका पूरा आधार नंबर न दिखाते हैं, न रखते हैं।';

  @override
  String get aadhaarInvalid => 'आधार नंबर 12 अंकों का होना चाहिए।';

  @override
  String get consent =>
      'मैं इस शिकायत सेवा के लिए अपने आधार सत्यापन की सहमति देता/देती हूँ।';

  @override
  String get consentNeeded => 'कृपया सहमति वाले बॉक्स पर टिक करें।';

  @override
  String get verifyContinue => 'पुष्टि करें और आगे बढ़ें';

  @override
  String get reportTitle => 'समस्या दर्ज करें';

  @override
  String get reportLead =>
      'बस तीन बातें। कौन-सा विभाग ठीक करेगा, यह हमारा AI तय करता है।';

  @override
  String get stepProblem => 'समस्या क्या है?';

  @override
  String get problemHint => 'उदाहरण: बस स्टॉप के पास 4 दिन से कचरा जमा है।';

  @override
  String get anyLanguage => 'किसी भी भाषा में लिखें।';

  @override
  String get stepPhoto => 'फ़ोटो जोड़ें';

  @override
  String photoCount(String n) {
    return '3 में से $n फ़ोटो';
  }

  @override
  String get takePhoto => 'फ़ोटो लें';

  @override
  String get fromGallery => 'गैलरी';

  @override
  String get stepLocation => 'यह कहाँ है?';

  @override
  String get useMyLocation => 'मेरा स्थान लें';

  @override
  String get locationNotSet =>
      'अभी स्थान नहीं है। बटन दबाएँ या नक्शे पर टैप करें।';

  @override
  String get landmark => 'पास की पहचान (वैकल्पिक)';

  @override
  String get landmarkHint => 'जैसे: बस स्टॉप के पास';

  @override
  String get submit => 'शिकायत भेजें';

  @override
  String get submitting => 'AI आपकी शिकायत पढ़ रहा है…';

  @override
  String get needDescription => 'कृपया समस्या कुछ शब्दों में बताएँ।';

  @override
  String get needPhoto => 'कृपया कम से कम एक फ़ोटो जोड़ें।';

  @override
  String get needLocation => 'कृपया स्थान बताएँ।';

  @override
  String get locationOff => 'लोकेशन बंद है। फ़ोन की सेटिंग में चालू करें।';

  @override
  String get locationDenied => 'समस्या ढूँढने के लिए लोकेशन की अनुमति दें।';

  @override
  String get registered => 'शिकायत दर्ज हो गई';

  @override
  String get weThink => 'हमारे अनुसार यह है';

  @override
  String get sentTo => 'भेजा गया';

  @override
  String get severity => 'गंभीरता';

  @override
  String linkedTo(String id) {
    return 'यह पास में पहले ही $id के रूप में दर्ज है। आपको वही अपडेट मिलेंगे।';
  }

  @override
  String get triageNote => 'एक अधिकारी जाँचकर इसे सही विभाग को भेजेगा।';

  @override
  String get reportAnother => 'एक और दर्ज करें';

  @override
  String get myComplaints => 'मेरी शिकायतें';

  @override
  String get noComplaints => 'अभी कोई शिकायत नहीं।';

  @override
  String get whatHappened => 'अब तक क्या हुआ';

  @override
  String get afterFix => 'ठीक होने के बाद';

  @override
  String fixedNote(String note) {
    return 'ठीक किया गया: $note';
  }

  @override
  String rejectedNote(String reason) {
    return 'स्वीकार नहीं हुई। कारण: $reason';
  }

  @override
  String get reopenTitle => 'ठीक नहीं हुआ?';

  @override
  String reopenUntil(String date) {
    return 'आप इसे $date तक फिर से खोल सकते हैं।';
  }

  @override
  String get reopenHint => 'अभी भी क्या गलत है?';

  @override
  String get reopen => 'शिकायत फिर खोलें';

  @override
  String get reopened => 'फिर से खोली गई। विभाग को बता दिया गया है।';

  @override
  String get reasonTooShort => 'कृपया कुछ शब्द लिखें।';

  @override
  String get workerLogin => 'फ़ील्ड कर्मचारी लॉगिन';

  @override
  String get username => 'यूज़रनेम';

  @override
  String get password => 'पासवर्ड';

  @override
  String get login => 'लॉग इन';

  @override
  String get myJobs => 'मेरे काम';

  @override
  String get tabToDo => 'करना है';

  @override
  String get tabInProgress => 'चल रहा है';

  @override
  String get tabDone => 'पूरे';

  @override
  String get noJobs => 'यहाँ कोई काम नहीं।';

  @override
  String timeLeft(String t) {
    return '$t बाकी';
  }

  @override
  String overdueBy(String t) {
    return '$t देर';
  }

  @override
  String get startWork => 'काम शुरू करें';

  @override
  String get markResolved => 'ठीक हुआ दर्ज करें';

  @override
  String get afterPhoto => 'जगह की \'बाद\' वाली फ़ोटो';

  @override
  String get whatDone => 'क्या किया गया?';

  @override
  String get whatDoneHint => 'जैसे: गड्ढा भरकर समतल किया';

  @override
  String get needAfterPhoto => 'पहले \'बाद\' वाली फ़ोटो जोड़ें।';

  @override
  String get needNote => 'कृपया लिखें कि क्या किया गया।';

  @override
  String get savedOffline =>
      'सिग्नल नहीं है। फ़ोन में सहेजा गया; अपने आप भेजा जाएगा।';

  @override
  String get sent => 'भेज दिया।';

  @override
  String waitingUpload(String n) {
    return '$n भेजने बाकी';
  }

  @override
  String get syncNow => 'अभी भेजें';

  @override
  String needsAttention(String message) {
    return 'नहीं भेजा गया: $message';
  }

  @override
  String get deleteItem => 'हटाएँ';

  @override
  String get openMap => 'नक्शे में खोलें';

  @override
  String get citizenWrote => 'नागरिक ने क्या लिखा';

  @override
  String get photos => 'फ़ोटो';

  @override
  String get cachedNote => 'ऑफ़लाइन: सहेजे गए काम दिख रहे हैं।';

  @override
  String reporters(String n) {
    return '$n लोगों ने यह बताया';
  }

  @override
  String get workStarted => 'काम शुरू हो गया।';

  @override
  String get resolvedDone => 'ठीक दर्ज हुआ। नागरिक को बता दिया गया।';

  @override
  String get status_REGISTERED => 'दर्ज';

  @override
  String get status_UNDER_REVIEW => 'जाँच जारी';

  @override
  String get status_ASSIGNED => 'कर्मचारी नियुक्त';

  @override
  String get status_IN_PROGRESS => 'काम शुरू';

  @override
  String get status_RESOLVED => 'ठीक हुआ';

  @override
  String get status_REJECTED => 'स्वीकार नहीं';

  @override
  String get status_REOPENED => 'फिर खोली गई';

  @override
  String get status_CLOSED => 'बंद';

  @override
  String get sev_LOW => 'कम';

  @override
  String get sev_MEDIUM => 'मध्यम';

  @override
  String get sev_HIGH => 'अधिक';

  @override
  String get sev_CRITICAL => 'गंभीर';

  @override
  String get cat_pothole_road_damage => 'गड्ढा / सड़क खराब';

  @override
  String get cat_garbage_pile => 'कचरे का ढेर';

  @override
  String get cat_dead_animal => 'मरा हुआ जानवर';

  @override
  String get cat_blocked_drain => 'नाली जाम';

  @override
  String get cat_sewage_overflow => 'सीवर ओवरफ़्लो';

  @override
  String get cat_waterlogging => 'जलभराव';

  @override
  String get cat_streetlight_fault => 'स्ट्रीटलाइट खराब';

  @override
  String get cat_open_wire => 'खुला बिजली का तार';

  @override
  String get cat_no_water => 'पानी नहीं आ रहा';

  @override
  String get cat_pipe_leak => 'पानी का पाइप लीक';

  @override
  String get cat_dirty_water => 'गंदा पानी';

  @override
  String get cat_unclear => 'अधिकारी जाँच करेंगे';

  @override
  String pushNew(String id) {
    return '$id पर अपडेट';
  }

  @override
  String get view => 'देखें';

  @override
  String get googleContinue => 'Google से जारी रखें';

  @override
  String get googleHint =>
      'हम आपके Google खाते का उपयोग केवल साइन इन के लिए करते हैं।';

  @override
  String get googleFailed =>
      'Google साइन-इन नहीं हुआ। कृपया फिर से कोशिश करें।';

  @override
  String get googleStep => 'आपका Google खाता';

  @override
  String get aadhaarStep => 'आधार नंबर (केवल पहली बार)';

  @override
  String get googleThenAadhaar =>
      'Google खाता ✓  अब अपना आधार पुष्टि करें (केवल इस बार)।';

  @override
  String get signInNotReady =>
      'साइन-इन अभी तैयार नहीं है, या सर्वर से संपर्क नहीं हो पा रहा। सेटिंग्स → सर्वर पता जाँचें।';

  @override
  String get aadhaarDemoNote =>
      'डेमो बिल्ड: आधार केवल फ़ॉर्मेट के लिए जाँचा जाता है।';
}
