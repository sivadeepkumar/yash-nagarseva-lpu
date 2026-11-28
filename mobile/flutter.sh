#!/bin/sh
# Run any Flutter command inside Docker (nothing to install on the computer).
#   ./mobile/flutter.sh test
#   ./mobile/flutter.sh build apk --release --dart-define=API_BASE=http://192.168.1.20:8000
# Caches (Dart packages, Gradle, Android SDK/NDK) are kept in Docker volumes so later builds are fast.
set -e
cd "$(dirname "$0")"
exec docker run --rm \
  -v "$PWD":/app -w /app \
  -v nagarseva-pub-cache:/root/.pub-cache \
  -v nagarseva-gradle:/root/.gradle \
  -v nagarseva-android-sdk:/opt/android-sdk-linux \
  -e PUB_CACHE=/root/.pub-cache \
  ghcr.io/cirruslabs/flutter:stable flutter "$@"
