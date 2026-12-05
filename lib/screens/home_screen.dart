import 'package:flutter/material.dart';
import 'package:intl/intl.dart';
import 'package:provider/provider.dart';

import '../providers/app_provider.dart';
import '../theme/app_theme.dart';
import '../widgets/common.dart';
import '../widgets/plant_character.dart';
import '../widgets/sensor_card.dart';
import '../widgets/water_tank.dart';
import 'notifications_screen.dart';

class HomeScreen extends StatelessWidget {
  const HomeScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final provider = context.watch<AppProvider>();
    final data = provider.sensorData;
    final plant = provider.connectedPlant;

    final demo = provider.isDemoMode;
    final connected = provider.isDeviceConnected;
    final showData = demo || connected;

    final temperature = showData ? data.temperature : null;
    final humidity = showData ? data.humidity : null;
    final light = showData ? data.light : null;
    final waterLevel = showData ? data.waterLevel : null;

    final time = DateFormat('HH:mm', 'tr').format(data.measuredAt);

    final happy = demo
        ? data.isComfortable
        : connected && provider.deviceStatus == 'Her sey yolunda!';

    final statusMessages = {
      'Her sey yolunda!': 'Bugün keyfim yerinde!',
      'Cok sicak!': 'Çok sıcak!',
      'Cok soguk!': 'Çok üşüyorum!',
      'Hava cok kuru!': 'Hava çok kuru!',
      'Isigim az!': 'Işığım biraz az!',
      'Sensor hatasi!': 'Sensör hatası!',
    };

    final plantMessage = demo
        ? (happy ? 'Bugün keyfim yerinde!' : 'Biraz ilgiye ihtiyacım var')
        : !connected
        ? 'Bağlantı bekleniyor'
        : statusMessages[provider.deviceStatus] ?? 'Durum bilinmiyor';

    return ResponsivePage(
      child: CustomScrollView(
        slivers: [
          SliverPadding(
            padding: const EdgeInsets.fromLTRB(20, 18, 20, 28),
            sliver: SliverList.list(
              children: [
                Row(
                  children: [
                    const Icon(
                      Icons.eco_rounded,
                      color: AppColors.green,
                      size: 32,
                    ),
                    const SizedBox(width: 8),
                    Text(
                      'Bloomly',
                      style: Theme.of(context).textTheme.headlineSmall
                          ?.copyWith(
                            fontWeight: FontWeight.w900,
                            color: AppColors.green,
                          ),
                    ),
                    const Spacer(),
                    Badge(
                      isLabelVisible: provider.unreadCount > 0,
                      label: Text('${provider.unreadCount}'),
                      child: IconButton.filledTonal(
                        tooltip: 'Bildirimler',
                        onPressed: () => Navigator.of(context).push(
                          MaterialPageRoute<void>(
                            builder: (_) => const NotificationsScreen(),
                          ),
                        ),
                        icon: const Icon(Icons.notifications_none_rounded),
                      ),
                    ),
                  ],
                ),

                const SizedBox(height: 24),

                Text(
                  'Merhaba anne!',
                  style: Theme.of(context).textTheme.headlineMedium?.copyWith(
                    fontWeight: FontWeight.w900,
                  ),
                ),

                const SizedBox(height: 5),

                Text(
                  '${plant?.name ?? 'Bitkin'} bugün nasıl hissediyor, birlikte bakalım.',
                  style: Theme.of(context).textTheme.bodyLarge?.copyWith(
                    color: Theme.of(context).colorScheme.onSurfaceVariant,
                  ),
                ),

                const SizedBox(height: 18),

                if (demo) const DemoBanner(),

                const SizedBox(height: 16),

                Container(
                  width: double.infinity,
                  padding: const EdgeInsets.fromLTRB(18, 12, 18, 18),
                  decoration: BoxDecoration(
                    gradient: LinearGradient(
                      colors: [
                        AppColors.sage,
                        AppColors.sage.withValues(alpha: .55),
                      ],
                    ),
                    borderRadius: BorderRadius.circular(30),
                  ),
                  child: LayoutBuilder(
                    builder: (context, constraints) {
                      final compact = constraints.maxWidth < 430;

                      final character = PlantCharacter(
                        size: compact ? 140 : 175,
                        happy: happy,
                      );

                      final message = Column(
                        mainAxisSize: MainAxisSize.min,
                        crossAxisAlignment: compact
                            ? CrossAxisAlignment.center
                            : CrossAxisAlignment.start,
                        children: [
                          Text(
                            plantMessage,
                            textAlign: compact
                                ? TextAlign.center
                                : TextAlign.start,
                            style: Theme.of(context).textTheme.titleLarge
                                ?.copyWith(
                                  fontWeight: FontWeight.w900,
                                  color: AppColors.green,
                                ),
                          ),
                          const SizedBox(height: 5),
                          Text(
                            !showData
                                ? 'Cihaz bağlantısını kontrol et.'
                                : happy
                                ? 'Ortam koşullarım gayet güzel.'
                                : 'Sensör kartlarımı kontrol eder misin?',
                            textAlign: compact
                                ? TextAlign.center
                                : TextAlign.start,
                            style: const TextStyle(color: AppColors.ink),
                          ),
                        ],
                      );

                      return compact
                          ? Column(children: [character, message])
                          : Row(
                              children: [
                                character,
                                const SizedBox(width: 20),
                                Expanded(child: message),
                              ],
                            );
                    },
                  ),
                ),

                const SizedBox(height: 14),

                Row(
                  children: [
                    Icon(
                      Icons.circle,
                      size: 10,
                      color: connected ? Colors.green : Colors.orange,
                    ),
                    const SizedBox(width: 7),
                    Expanded(
                      child: Text(
                        connected
                            ? 'Arduino bağlı · Gerçek veriler'
                            : demo
                            ? 'Cihaz bağlı değil · Demo modu'
                            : 'Cihaz bağlantısı kesildi',
                      ),
                    ),
                    Text(
                      connected
                          ? 'Son ölçüm $time'
                          : demo
                          ? 'Örnek veri'
                          : 'Çevrimdışı',
                      style: Theme.of(context).textTheme.labelMedium,
                    ),
                  ],
                ),

                const SizedBox(height: 12),

                if (connected)
                  const Text(
                    'Ölçümler 5 dakikada bir güncellenir.',
                    style: TextStyle(fontSize: 12, color: Colors.grey),
                  ),

                const SizedBox(height: 26),

                Text(
                  'Bitkimin durumu',
                  style: Theme.of(
                    context,
                  ).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.w800),
                ),

                const SizedBox(height: 13),

                LayoutBuilder(
                  builder: (context, constraints) {
                    final columns = constraints.maxWidth >= 700 ? 4 : 2;

                    return GridView.count(
                      crossAxisCount: columns,
                      shrinkWrap: true,
                      physics: const NeverScrollableScrollPhysics(),
                      crossAxisSpacing: 12,
                      mainAxisSpacing: 12,
                      childAspectRatio: constraints.maxWidth < 360 ? .85 : 1.15,
                      children: [
                        SensorCard(
                          icon: Icons.thermostat_rounded,
                          title: 'Sıcaklık',
                          value: temperature == null
                              ? '--'
                              : '${temperature.toStringAsFixed(1)} °C',
                          subtitle: temperature == null
                              ? 'Ölçüm bekleniyor'
                              : 'Ortam sıcaklığı',
                          color: const Color(0xFFD17E67),
                        ),

                        SensorCard(
                          icon: Icons.water_drop_outlined,
                          title: 'Hava nemi',
                          value: humidity == null
                              ? '--'
                              : '%${humidity.toStringAsFixed(1)}',
                          subtitle: humidity == null
                              ? 'Ölçüm bekleniyor'
                              : humidity < 35
                              ? 'Hava kuru'
                              : 'Ortam nemi',
                          color: AppColors.blue,
                        ),

                        SensorCard(
                          icon: Icons.light_mode_outlined,
                          title: 'Işık seviyesi',
                          value: light == null
                              ? '--'
                              : '%${light.toStringAsFixed(0)}',
                          subtitle: light == null
                              ? 'Ölçüm bekleniyor'
                              : 'Göreceli ışık seviyesi',
                          color: const Color(0xFFD8A841),
                        ),

                        SensorCard(
                          icon: Icons.grass_rounded,
                          title: 'Toprak nemi',
                          value: 'Sensör bekleniyor',
                          subtitle: 'Henüz bağlı değil',
                          isWaiting: true,
                        ),

                        SensorCard(
                          icon: Icons.air_rounded,
                          title: 'Fan',
                          value: 'Hazır değil',
                          subtitle: 'Bağlantı bekleniyor',
                          color: AppColors.blue,
                          isWaiting: true,
                        ),

                        SensorCard(
                          icon: Icons.water_rounded,
                          title: 'Sulama',
                          value: 'Hazır değil',
                          subtitle: 'Pompa bekleniyor',
                          color: AppColors.pink,
                          isWaiting: true,
                        ),
                      ],
                    );
                  },
                ),

                const SizedBox(height: 16),

                SoftCard(
                  color: Theme.of(context).brightness == Brightness.dark
                      ? null
                      : const Color(0xFFE9F2F3),
                  child: Row(
                    children: [
                      if (waterLevel != null)
                        WaterTank(level: waterLevel)
                      else
                        const Icon(
                          Icons.water_drop_outlined,
                          size: 55,
                          color: AppColors.blue,
                        ),

                      const SizedBox(width: 20),

                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              'Su deposu',
                              style: Theme.of(context).textTheme.titleMedium
                                  ?.copyWith(fontWeight: FontWeight.w800),
                            ),

                            const SizedBox(height: 5),

                            Text(
                              waterLevel == null
                                  ? '--'
                                  : 'Yaklaşık %${waterLevel.toStringAsFixed(0)} dolu',
                              style: Theme.of(context).textTheme.headlineSmall
                                  ?.copyWith(
                                    color: AppColors.green,
                                    fontWeight: FontWeight.w900,
                                  ),
                            ),

                            const SizedBox(height: 5),

                            Text(
                              waterLevel == null
                                  ? connected
                                        ? 'Kalibrasyon gerekli.'
                                        : 'Ölçüm bekleniyor.'
                                  : waterLevel < 20
                                  ? 'Su deposunu kontrol et.'
                                  : 'Su mevcut görünüyor.',
                            ),
                          ],
                        ),
                      ),
                    ],
                  ),
                ),

                const SizedBox(height: 24),

                const Center(
                  child: Text(
                    'Grow with love.',
                    style: TextStyle(
                      color: AppColors.green,
                      fontStyle: FontStyle.italic,
                    ),
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
