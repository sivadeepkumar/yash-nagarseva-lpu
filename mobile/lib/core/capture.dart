import 'dart:io';

import 'package:geolocator/geolocator.dart';
import 'package:image_picker/image_picker.dart';

import 'api.dart';

/// Result of asking for the phone's position.
class Spot {
  Spot(this.latitude, this.longitude, this.accuracy);
  final double latitude;
  final double longitude;
  final double accuracy;
}

enum LocationProblem { serviceOff, denied, deniedForever }

class LocationException implements Exception {
  LocationException(this.problem);
  final LocationProblem problem;
}

/// GPS position, asking for permission if needed.
Future<Spot> currentSpot() async {
  if (!await Geolocator.isLocationServiceEnabled()) throw LocationException(LocationProblem.serviceOff);
  var perm = await Geolocator.checkPermission();
  if (perm == LocationPermission.denied) perm = await Geolocator.requestPermission();
  if (perm == LocationPermission.denied) throw LocationException(LocationProblem.denied);
  if (perm == LocationPermission.deniedForever) throw LocationException(LocationProblem.deniedForever);
  final p = await Geolocator.getCurrentPosition(
    locationSettings: const LocationSettings(accuracy: LocationAccuracy.high, timeLimit: Duration(seconds: 20)),
  );
  return Spot(p.latitude, p.longitude, p.accuracy);
}

/// Take a photo with the camera (or pick one from the gallery) and stamp it with where and when it was taken.
///
/// Many phones strip GPS from photos given to apps, so the app records its own position at the moment of
/// capture and sends it alongside the photo. The server labels this "app-reported" and uses it in its checks.
Future<PhotoUpload?> takePhoto({bool fromGallery = false}) async {
  final picker = ImagePicker();
  final XFile? x = await picker.pickImage(
    source: fromGallery ? ImageSource.gallery : ImageSource.camera,
    maxWidth: 2400,
    maxHeight: 2400,
    imageQuality: 88,
    requestFullMetadata: true,
  );
  if (x == null) return null;
  final capture = <String, dynamic>{
    'source': fromGallery ? 'gallery' : 'camera',
    'taken_at': DateTime.now().toUtc().toIso8601String(),
  };
  if (!fromGallery) {
    try {
      final s = await currentSpot();
      capture['latitude'] = s.latitude;
      capture['longitude'] = s.longitude;
      capture['accuracy_m'] = s.accuracy;
    } catch (_) {
      // No GPS: the photo still counts; the server just can't compare positions.
    }
  }
  return PhotoUpload(File(x.path), capture);
}
