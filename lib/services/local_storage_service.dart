import 'dart:convert';

import 'package:shared_preferences/shared_preferences.dart';

import '../models/plant.dart';

class LocalStorageService {
  static const _plantsKey = 'plants_v1';
  static const _darkModeKey = 'dark_mode';
  static const _notificationsKey = 'notifications_enabled';
  static const _autoCareKey = 'auto_care';

  Future<List<Plant>> loadPlants() async {
    final prefs = await SharedPreferences.getInstance();
    final raw = prefs.getString(_plantsKey);
    if (raw == null) return [];
    try {
      final list = jsonDecode(raw) as List<dynamic>;
      return list
          .map((item) => Plant.fromJson(item as Map<String, dynamic>))
          .toList();
    } on FormatException {
      return [];
    }
  }

  Future<void> savePlants(List<Plant> plants) async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(
      _plantsKey,
      jsonEncode(plants.map((plant) => plant.toJson()).toList()),
    );
  }

  Future<Map<String, bool>> loadPreferences() async {
    final prefs = await SharedPreferences.getInstance();
    return {
      'darkMode': prefs.getBool(_darkModeKey) ?? false,
      'notifications': prefs.getBool(_notificationsKey) ?? true,
      'autoCare': prefs.getBool(_autoCareKey) ?? false,
    };
  }

  Future<void> savePreference(String key, bool value) async {
    final prefs = await SharedPreferences.getInstance();
    final storageKey = switch (key) {
      'darkMode' => _darkModeKey,
      'notifications' => _notificationsKey,
      _ => _autoCareKey,
    };
    await prefs.setBool(storageKey, value);
  }
}
