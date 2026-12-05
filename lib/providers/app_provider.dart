import 'package:flutter/material.dart';

import '../models/app_notification.dart';
import '../models/measurement.dart';
import '../models/plant.dart';
import '../models/sensor_data.dart';
import '../services/demo_data_service.dart';
import '../services/local_storage_service.dart';
import 'dart:async';
import '../services/arduino_api_service.dart';

class AppProvider extends ChangeNotifier {
  AppProvider({LocalStorageService? storage, DemoDataService? demoService})
    : _storage = storage ?? LocalStorageService(),
      _demo = demoService ?? const DemoDataService();

  final LocalStorageService _storage;
  final DemoDataService _demo;
  final ArduinoApiService _api = ArduinoApiService();

  Timer? _sensorTimer;

  bool isDeviceConnected = false;
  bool isDemoMode = true;
  String deviceStatus = 'Bağlantı bekleniyor';

  bool isReady = false;
  bool darkMode = false;
  bool notificationsEnabled = true;
  bool automaticCare = false;
  bool automaticVentilation = false;
  bool vacationMode = false;
  int currentTab = 0;
  late SensorData sensorData;
  List<Measurement> _measurements = [];
  bool historyLoading = true;
  String? historyError;
  List<Plant> plants = [];
  List<AppNotification> notifications = [];

  int get unreadCount => notifications.where((item) => !item.isRead).length;
  Plant? get connectedPlant {
    for (final plant in plants) {
      if (plant.isConnected) return plant;
    }
    return plants.isEmpty ? null : plants.first;
  }

  Future<void> initialize() async {
    sensorData = _demo.current();
    notifications = _demo.notifications();
    plants = await _storage.loadPlants();
    if (plants.isEmpty) {
      plants = [
        Plant(
          id: 'demo-monstera',
          name: 'Mina',
          species: 'Monstera',
          careNote: 'Aydınlık, doğrudan güneş almayan bir yerde mutlu olur.',
          temperatureMin: 18,
          temperatureMax: 28,
          humidityTarget: 55,
          lightTarget: 70,
          lastWatered: DateTime.now().subtract(const Duration(days: 3)),
          isConnected: true,
        ),
      ];
      await _storage.savePlants(plants);
    }
    final prefs = await _storage.loadPreferences();
    darkMode = prefs['darkMode']!;
    notificationsEnabled = prefs['notifications']!;
    automaticCare = prefs['autoCare']!;
    isReady = true;
    notifyListeners();

    await fetchLiveData();
    await fetchHistory();

    _sensorTimer?.cancel();

    _sensorTimer = Timer.periodic(const Duration(minutes: 5), (_) async {
      await fetchLiveData();
      await fetchHistory();
    });
  }

  List<Measurement> history({required bool weekly, DateTimeRange? dateRange}) {
    final now = DateTime.now();

    final start = dateRange == null
        ? now.subtract(Duration(days: weekly ? 7 : 1))
        : DateTime(
            dateRange.start.year,
            dateRange.start.month,
            dateRange.start.day,
          );

    final end = dateRange == null
        ? now
        : DateTime(
            dateRange.end.year,
            dateRange.end.month,
            dateRange.end.day + 1,
          );

    return _measurements.where((item) {
      return !item.time.isBefore(start) &&
          item.time.isBefore(end) &&
          !item.time.isAfter(now);
    }).toList();
  }

  Future<void> fetchHistory() async {
    try {
      final data = await _api.fetchHistory();

      _measurements = data.map((item) => Measurement.fromJson(item)).toList();

      _measurements.sort((a, b) => a.time.compareTo(b.time));

      historyError = null;
    } catch (e) {
      historyError = 'Geçmiş ölçümler alınamadı.';
      debugPrint('Geçmiş veri hatası: $e');
    } finally {
      historyLoading = false;
      notifyListeners();
    }
  }

  Future<void> fetchLiveData() async {
    try {
      final data = await _api.fetchSensorData();

      isDeviceConnected = data['connected'] == true;

      if (isDeviceConnected && data['updated_at'] != null) {
        sensorData = SensorData.fromJson(data);
        isDemoMode = false;
        deviceStatus = data['status'] ?? 'Durum bilinmiyor';
      } else {
        isDeviceConnected = false;
        deviceStatus = 'Cihaz bağlı değil';
      }
    } catch (e) {
      isDeviceConnected = false;
      deviceStatus = 'Bağlantı hatası';
      debugPrint('Arduino API hatası: $e');
    }

    notifyListeners();
  }

  @override
  void dispose() {
    _sensorTimer?.cancel();
    super.dispose();
  }

  void setTab(int value) {
    currentTab = value;
    notifyListeners();
  }

  Future<void> addPlant(Plant plant) async {
    plants = [...plants, plant];
    await _storage.savePlants(plants);
    notifyListeners();
  }

  Future<void> updatePlant(Plant plant) async {
    plants = plants.map((item) => item.id == plant.id ? plant : item).toList();
    await _storage.savePlants(plants);
    notifyListeners();
  }

  Future<void> deletePlant(String id) async {
    plants = plants.where((item) => item.id != id).toList();
    if (plants.isNotEmpty && !plants.any((item) => item.isConnected)) {
      plants[0] = plants[0].copyWith(isConnected: true);
    }
    await _storage.savePlants(plants);
    notifyListeners();
  }

  Future<void> connectPlant(String id) async {
    plants = plants
        .map((plant) => plant.copyWith(isConnected: plant.id == id))
        .toList();
    await _storage.savePlants(plants);
    notifyListeners();
  }

  Future<void> setDarkMode(bool value) async {
    darkMode = value;
    notifyListeners();
    await _storage.savePreference('darkMode', value);
  }

  Future<void> setNotifications(bool value) async {
    notificationsEnabled = value;
    notifyListeners();
    await _storage.savePreference('notifications', value);
  }

  Future<void> setAutomaticCare(bool value) async {
    automaticCare = value;
    notifyListeners();
    await _storage.savePreference('autoCare', value);
  }

  void setAutomaticVentilation(bool value) {
    automaticVentilation = value;
    notifyListeners();
  }

  void setVacationMode(bool value) {
    vacationMode = value;
    notifyListeners();
  }

  void markRead(String id) {
    notifications = notifications
        .map((item) => item.id == id ? item.copyWith(isRead: true) : item)
        .toList();
    notifyListeners();
  }

  void markAllRead() {
    notifications = notifications
        .map((item) => item.copyWith(isRead: true))
        .toList();
    notifyListeners();
  }
}
