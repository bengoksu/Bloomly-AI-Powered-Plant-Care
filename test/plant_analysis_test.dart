import 'package:flutter_test/flutter_test.dart';
import '../lib/models/plant_analysis.dart';

void main() {
  final sampleJson = <String, dynamic>{
    'analysis_status': 'identified',
    'is_plant': true,
    'plant_name': 'Kaktüs',
    'scientific_name': 'Echinocactus grusonii',
    'watering_level': 'low',
    'soil_moisture_level': 'dry',
    'temperature_min': 10,
    'temperature_max': 35.0,
    'care_tips': ['Seyrek sulayın.'],
    'requires_user_confirmation': true,
  };

  // JSON'dan Dart nesnesine donusum testi
  test('fromJson testi', () {
    final plant = PlantAnalysis.fromJson(sampleJson);

    expect(plant.plantName, 'Kaktüs');
    expect(plant.isPlant, true);
    expect(plant.wateringLevel, 'low');
    expect(plant.temperatureMin, 10.0);
    expect(plant.temperatureMax, 35.0);
    expect(plant.careTips, ['Seyrek sulayın.']);
  });

  // Dart nesnesinden JSON'a donusum testi
  test('toJson testi', () {
    final plant = PlantAnalysis.fromJson(sampleJson);
    final json = plant.toJson();

    expect(json['plant_name'], 'Kaktüs');
    expect(json['watering_level'], 'low');
    expect(json['temperature_min'], 10.0);
    expect(json['is_plant'], true);
  });

  // Bitki kaydetme verisi testi
  test('toSaveJson testi', () {
    final plant = PlantAnalysis.fromJson(sampleJson);

    final json = plant.toSaveJson(nickname: 'Minnoş', isConfirmed: true);

    expect(json['nickname'], 'Minnoş');
    expect(json['is_confirmed'], true);
    expect(json['plant_name'], 'Kaktüs');
  });

  // Bitki olmayan fotograf testi
  test('Bitki olmayan goruntu testi', () {
    final plant = PlantAnalysis.fromJson({
      'analysis_status': 'not_plant',
      'is_plant': false,
      'requires_user_confirmation': false,
    });

    expect(plant.isPlant, false);
    expect(plant.plantName, isNull);
    expect(plant.wateringLevel, isNull);
    expect(plant.temperatureMin, isNull);
  });
}
