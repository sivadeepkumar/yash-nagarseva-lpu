import 'package:flutter/material.dart';
import 'package:flutter_map/flutter_map.dart';

/// OpenStreetMap tiles. Fine for testing; a city-wide launch should use its own tile server or a provider,
/// as OSM's public tiles are for light use only.
TileLayer osmTiles() => TileLayer(
      urlTemplate: 'https://tile.openstreetmap.org/{z}/{x}/{y}.png',
      userAgentPackageName: 'com.nagarseva.app',
      maxZoom: 19,
    );

class OsmAttribution extends StatelessWidget {
  const OsmAttribution({super.key});
  @override
  Widget build(BuildContext context) => const SimpleAttributionWidget(source: Text('OpenStreetMap contributors'));
}
