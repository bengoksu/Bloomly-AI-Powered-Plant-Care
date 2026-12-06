class PlantAnalysis {
  final String analysisStatus;
  final bool isPlant;
  final String? plantName;
  final String? scientificName;
  final String? identificationConfidence;
  final List<String>? alternativeSpecies;
  final String? description;

  final String? wateringPreference;
  final String? wateringLevel;

  final String? soilMoisturePreference;
  final String? soilMoistureLevel;

  final double? temperatureMin;
  final double? temperatureMax;

  final String? humidityPreference;
  final String? humidityLevel;

  final String? lightPreference;
  final String? lightLevel;

  final String? soilType;
  final String? wateringAdvice;
  final List<String>? careTips;
  final List<String>? warnings;

  final bool requiresUserConfirmation;

  const PlantAnalysis({
    required this.analysisStatus,
    required this.isPlant,
    this.plantName,
    this.scientificName,
    this.identificationConfidence,
    this.alternativeSpecies,
    this.description,
    this.wateringPreference,
    this.wateringLevel,
    this.soilMoisturePreference,
    this.soilMoistureLevel,
    this.temperatureMin,
    this.temperatureMax,
    this.humidityPreference,
    this.humidityLevel,
    this.lightPreference,
    this.lightLevel,
    this.soilType,
    this.wateringAdvice,
    this.careTips,
    this.warnings,
    required this.requiresUserConfirmation,
  });
  factory PlantAnalysis.fromJson(Map<String, dynamic> json) {
    return PlantAnalysis(
      analysisStatus: json['analysis_status'] as String,
      isPlant: json['is_plant'] as bool,
      plantName: json['plant_name'] as String?,
      scientificName: json['scientific_name'] as String?,
      identificationConfidence: json['identification_confidence'] as String?,

      alternativeSpecies: (json['alternative_species'] as List?)
          ?.cast<String>(),

      description: json['description'] as String?,

      wateringPreference: json['watering_preference'] as String?,
      wateringLevel: json['watering_level'] as String?,

      soilMoisturePreference: json['soil_moisture_preference'] as String?,
      soilMoistureLevel: json['soil_moisture_level'] as String?,

      temperatureMin: (json['temperature_min'] as num?)?.toDouble(),
      temperatureMax: (json['temperature_max'] as num?)?.toDouble(),

      humidityPreference: json['humidity_preference'] as String?,
      humidityLevel: json['humidity_level'] as String?,

      lightPreference: json['light_preference'] as String?,
      lightLevel: json['light_level'] as String?,

      soilType: json['soil_type'] as String?,
      wateringAdvice: json['watering_advice'] as String?,

      careTips: (json['care_tips'] as List?)?.cast<String>(),
      warnings: (json['warnings'] as List?)?.cast<String>(),

      requiresUserConfirmation: json['requires_user_confirmation'] as bool,
    );
  }
  Map<String, dynamic> toJson() {
    return {
      'analysis_status': analysisStatus,
      'is_plant': isPlant,
      'plant_name': plantName,
      'scientific_name': scientificName,
      'identification_confidence': identificationConfidence,
      'alternative_species': alternativeSpecies,
      'description': description,
      'watering_preference': wateringPreference,
      'watering_level': wateringLevel,
      'soil_moisture_preference': soilMoisturePreference,
      'soil_moisture_level': soilMoistureLevel,
      'temperature_min': temperatureMin,
      'temperature_max': temperatureMax,
      'humidity_preference': humidityPreference,
      'humidity_level': humidityLevel,
      'light_preference': lightPreference,
      'light_level': lightLevel,
      'soil_type': soilType,
      'watering_advice': wateringAdvice,
      'care_tips': careTips,
      'warnings': warnings,
      'requires_user_confirmation': requiresUserConfirmation,
    };
  }

  Map<String, dynamic> toSaveJson({
    String? nickname,
    required bool isConfirmed,
  }) {
    return {...toJson(), 'nickname': nickname, 'is_confirmed': isConfirmed};
  }
}
