class SensorData {
  const SensorData({
    required this.temperature,
    required this.humidity,
    required this.light,
    required this.waterLevel,
    required this.measuredAt,
    this.soilMoisture,
    this.fanRunning = false,
    this.watering = false,
  });

  final double? temperature;
  final double? humidity;
  final double? light;
  final double? waterLevel;
  final double? soilMoisture;
  final bool fanRunning;
  final bool watering;
  final DateTime measuredAt;

  factory SensorData.fromJson(Map<String, dynamic> json) {
    return SensorData(
      temperature: (json['temperature'] as num?)?.toDouble(),
      humidity: (json['humidity'] as num?)?.toDouble(),
      light: (json['light'] as num?)?.toDouble(),
      waterLevel: (json['water_level'] as num?)?.toDouble(),
      measuredAt: DateTime.parse(json['updated_at']).toLocal(),
    );
  }

  bool get isComfortable =>
      temperature != null &&
      humidity != null &&
      waterLevel != null &&
      temperature! >= 18 &&
      temperature! <= 28 &&
      humidity! >= 35 &&
      waterLevel! >= 20;
}
