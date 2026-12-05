class Plant {
  const Plant({
    required this.id,
    required this.name,
    required this.species,
    required this.careNote,
    required this.temperatureMin,
    required this.temperatureMax,
    required this.humidityTarget,
    required this.lightTarget,
    this.lastWatered,
    this.photoBase64,
    this.isConnected = false,
  });

  final String id;
  final String name;
  final String species;
  final String careNote;
  final double temperatureMin;
  final double temperatureMax;
  final double humidityTarget;
  final double lightTarget;
  final DateTime? lastWatered;
  final String? photoBase64;
  final bool isConnected;

  Plant copyWith({
    String? name,
    String? species,
    String? careNote,
    double? temperatureMin,
    double? temperatureMax,
    double? humidityTarget,
    double? lightTarget,
    DateTime? lastWatered,
    String? photoBase64,
    bool? isConnected,
  }) => Plant(
    id: id,
    name: name ?? this.name,
    species: species ?? this.species,
    careNote: careNote ?? this.careNote,
    temperatureMin: temperatureMin ?? this.temperatureMin,
    temperatureMax: temperatureMax ?? this.temperatureMax,
    humidityTarget: humidityTarget ?? this.humidityTarget,
    lightTarget: lightTarget ?? this.lightTarget,
    lastWatered: lastWatered ?? this.lastWatered,
    photoBase64: photoBase64 ?? this.photoBase64,
    isConnected: isConnected ?? this.isConnected,
  );

  Map<String, dynamic> toJson() => {
    'id': id,
    'name': name,
    'species': species,
    'careNote': careNote,
    'temperatureMin': temperatureMin,
    'temperatureMax': temperatureMax,
    'humidityTarget': humidityTarget,
    'lightTarget': lightTarget,
    'lastWatered': lastWatered?.toIso8601String(),
    'photoBase64': photoBase64,
    'isConnected': isConnected,
  };

  factory Plant.fromJson(Map<String, dynamic> json) => Plant(
    id: json['id'] as String,
    name: json['name'] as String,
    species: json['species'] as String,
    careNote: json['careNote'] as String? ?? '',
    temperatureMin: (json['temperatureMin'] as num).toDouble(),
    temperatureMax: (json['temperatureMax'] as num).toDouble(),
    humidityTarget: (json['humidityTarget'] as num).toDouble(),
    lightTarget: (json['lightTarget'] as num).toDouble(),
    lastWatered: json['lastWatered'] == null
        ? null
        : DateTime.parse(json['lastWatered'] as String),
    photoBase64: json['photoBase64'] as String?,
    isConnected: json['isConnected'] as bool? ?? false,
  );
}
