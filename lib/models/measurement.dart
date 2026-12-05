class Measurement {
  const Measurement({
    required this.time,
    required this.temperature,
    required this.humidity,
    required this.light,
    required this.waterLevel,
  });

  final DateTime time;
  final double? temperature;
  final double? humidity;
  final double? light;
  final double? waterLevel;

  factory Measurement.fromJson(Map<String, dynamic> json) {
    return Measurement(
      time: DateTime.parse(json['updated_at']).toLocal(),
      temperature: (json['temperature'] as num?)?.toDouble(),
      humidity: (json['humidity'] as num?)?.toDouble(),
      light: (json['light'] as num?)?.toDouble(),
      waterLevel: (json['water_level'] as num?)?.toDouble(),
    );
  }
}
