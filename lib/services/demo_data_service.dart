import 'dart:math';

import '../models/app_notification.dart';
import '../models/measurement.dart';
import '../models/sensor_data.dart';

class DemoDataService {
  const DemoDataService();

  SensorData current() => SensorData(
    temperature: 24.5,
    humidity: 55,
    light: 72,
    waterLevel: 64,
    measuredAt: DateTime.now().subtract(const Duration(minutes: 2)),
  );

  List<Measurement> history({bool weekly = false}) {
    final random = Random(42);
    final count = weekly ? 14 : 12;
    final step = weekly ? const Duration(hours: 12) : const Duration(hours: 2);
    return List.generate(count, (index) {
      final time = DateTime.now().subtract(step * (count - index - 1));
      return Measurement(
        time: time,
        temperature: 22 + sin(index / 2) * 3 + random.nextDouble(),
        humidity: 51 + cos(index / 2) * 8 + random.nextDouble() * 2,
        light: (42 + sin(index / 1.7) * 33).clamp(8, 92),
        waterLevel: 78 - index * 1.3,
      );
    });
  }

  List<AppNotification> notifications() => [
    AppNotification(
      id: 'n1',
      title: 'Günlük ışık hedefi',
      message: 'Bitkin bugün ışık hedefinin %72’sine ulaştı.',
      createdAt: DateTime.now().subtract(const Duration(hours: 1)),
      kind: NotificationKind.info,
    ),
    AppNotification(
      id: 'n2',
      title: 'Su deposunu kontrol et',
      message:
          'Depo seviyesi iyi durumda. Birkaç gün içinde kontrol edebilirsin.',
      createdAt: DateTime.now().subtract(const Duration(days: 1)),
      kind: NotificationKind.success,
      isRead: true,
    ),
  ];
}
