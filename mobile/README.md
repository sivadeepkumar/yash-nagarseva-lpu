# NagarSeva mobile app (Flutter, Android + iOS)

One app, two modes:

| Mode | Who | What they can do |
|---|---|---|
| **Citizen** | Public | Sign in with Google (+ Aadhaar with consent, first time only) → report a problem (description, 1–3 photos, location) → *My complaints*: timeline, after photo, reopen within 7 days |
| **Field worker** | Municipal staff (`FIELD_WORKER` accounts) | Log in → *My jobs* → start work on site → mark resolved with an "after" photo. Works **offline**: actions wait on the phone and are sent when the signal is back |

Department admins, the triage desk and the central dashboard stay on the web portal.

Languages: English, हिन्दी, తెలుగు (switch on the first screen or in Settings).
**The Hindi and Telugu texts were machine-written: have a native speaker review `lib/l10n/app_hi.arb` and `app_te.arb`.**

## Build in Docker (nothing to install)

All Flutter commands run through `./flutter.sh`, which uses the `ghcr.io/cirruslabs/flutter` image
(Flutter + Android SDK). The first run downloads packages and Gradle; later runs are faster.

```bash
cd mobile
./flutter.sh pub get
./flutter.sh test                       # unit + widget tests
./flutter.sh analyze
# Android test build pointing at your server (use your computer's Wi-Fi IP):
./flutter.sh build apk --release --dart-define=API_BASE=http://192.168.29.2:8000
# -> build/app/outputs/flutter-apk/app-release.apk
```

Install on a phone: copy the APK to the phone (or `adb install`) and allow "install unknown apps".
The phone must be on the same Wi-Fi as the server. The server address can also be changed in the app
(**Settings → Server address**), so one APK works for any server.

### Signing key (needed for Google sign-in and for updates)

APKs are signed with a fixed internal key: `android/app/nagarseva-internal.jks` + `android/key.properties`
(both git-ignored; **back them up**, e.g. in a password manager). If they are missing, Gradle falls back to a
throwaway debug key: the app still builds, but Google sign-in will not work and phones will refuse to update over
an older install. Phones that have an APK from before 2026-11-29 (random key) must uninstall it once.

Current key fingerprints (add both to the Firebase Android app `com.nagarseva.app` → **Add fingerprint**):

```
SHA-1:   40:97:34:FC:9F:54:5F:F6:2A:AE:7A:54:3D:D3:63:8C:78:50:9E:A3
SHA-256: A9:3B:79:08:94:29:69:29:0A:81:EB:28:35:86:97:D3:49:43:26:CB:25:36:4A:40:63:45:D9:CA:B4:FD:B6:C5
```

Someone building on another computer needs a copy of these two files (or their own key, whose SHA-1 must then be
added too). "Continue with Google" appears in the app only when the server has `GOOGLE_CLIENT_ID` set (see the
main README, section 6b).

> The test APK allows plain `http://` so it can talk to a computer on the local Wi-Fi. For a store release: use a
> Play upload key, serve the API over HTTPS, and remove `android:usesCleartextTraffic` from
> `android/app/src/main/AndroidManifest.xml`.

## iOS (needs a Mac with Xcode; Apple does not allow iOS builds in Docker)

1. Install Xcode from the App Store, then Flutter (https://docs.flutter.dev/get-started/install/macos) and CocoaPods.
2. `cd mobile && flutter pub get && cd ios && pod install && cd ..`
3. Open `ios/Runner.xcworkspace`, choose your Apple Developer team, bundle id `com.nagarseva.app`.
4. `flutter build ipa --dart-define=API_BASE=https://your-server` → upload to TestFlight.
   iOS blocks plain `http://`; use HTTPS (or a Cloudflare Tunnel) for iPhone testing.

## Push notifications (set up: Firebase project `nagarseva-5952b`)

Done on 2026-11-28 with the owner's personal Google account: project **NagarSeva** (`nagarseva-5952b`, free Spark
plan, Analytics and Gemini off), Android app `com.nagarseva.app` registered, FCM HTTP v1 API enabled.
- App settings: `mobile/push.json` (git-ignored). `./start_project.sh --apk` uses it automatically.
- Server key: `secrets/firebase-service-account.json` (git-ignored, never share), `PUSH_ENABLED=true` and
  `FCM_PROJECT_ID=nagarseva-5952b` in `.env`.
- To revoke the server key: Google Cloud console → IAM → Service accounts → firebase-adminsdk → Keys.
- iOS later: add an iOS app (bundle id `com.nagarseva.app`) in the same project and upload an APNs key.

### How to set it up again (another project)

1. Create a free project at https://console.firebase.google.com and add an **Android app** with package
   `com.nagarseva.app` (and an iOS app with bundle id `com.nagarseva.app` when you do iOS).
2. App side: copy `push.example.json` to `push.json`, fill the 4 values from the Firebase console
   (Project settings → Your apps), and build with `--dart-define-from-file=push.json`.
3. Server side: Project settings → Service accounts → *Generate new private key*. Save it as
   `../secrets/firebase-service-account.json`, then set `PUSH_ENABLED=true` and `FCM_PROJECT_ID=...` in `../.env`
   and run `docker compose up -d api`.
4. iOS also needs an APNs key uploaded in Firebase (Project settings → Cloud Messaging).

Citizens get a push when their complaint changes status (registered, checked, worker assigned, work started,
fixed, not accepted, reopened, closed); field workers get one for each new job. Texts follow the app language.

## How it fits the backend

| App feature | API |
|---|---|
| Citizen sign-in | `GET /api/auth/config`, `POST /api/auth/google` (then again with aadhaar + consent if `needs_aadhaar`) → bearer token |
| Report | `POST /api/complaints` (multipart) + `capture_info` (GPS and time stamped by the app camera) |
| My complaints / reopen | `GET /api/complaints`, `POST /api/complaints/{id}/reopen` |
| Worker login | `POST /api/staff/token-login` (field workers only) → bearer token |
| Jobs / start / resolve | `GET /api/staff/complaints?tab=…`, `POST …/start`, `POST …/resolve` (+ `capture_info`) |
| Push | `POST /api/devices`, `POST /api/staff/devices` |

The server keeps every rule (roles, statuses, version check). The app never decides on its own:
an offline action that no longer fits (e.g. the job was reassigned) is shown to the worker as "Not sent".

## Code map

```
lib/
├── main.dart                 # app, languages, push wiring, home by mode
├── start_screen.dart         # citizen or field worker
├── settings_screen.dart      # language, server address, log out
├── theme.dart                # NagarSeva colours
├── core/                     # app_state (token in secure storage), api, capture (camera + GPS),
│                             # offline_queue, json_cache, push
├── citizen/                  # verify, report, my complaints + detail
├── worker/                   # login, jobs, job detail (start / resolve)
├── widgets/                  # pills, timeline, private images, map tiles
└── l10n/                     # app_en.arb, app_hi.arb, app_te.arb
```
