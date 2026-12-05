import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../providers/app_provider.dart';
import '../theme/app_theme.dart';
import '../widgets/common.dart';

class SettingsScreen extends StatelessWidget {
  const SettingsScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final provider = context.watch<AppProvider>();
    return ResponsivePage(
      child: ListView(
        padding: const EdgeInsets.fromLTRB(20, 22, 20, 30),
        children: [
          const PageHeader(
            title: 'Ayarlar',
            subtitle: 'Bloomly’yi sana göre düzenle.',
          ),
          const SizedBox(height: 20),
          const _GroupTitle('Cihaz'),
          Card(
            child: Column(
              children: [
                ListTile(
                  leading: const _SettingIcon(Icons.sensors_outlined),
                  title: const Text(
                    'Cihaz bağlantısı',
                    style: TextStyle(fontWeight: FontWeight.w800),
                  ),
                  subtitle: const Text('Şu an bağlı cihaz yok'),
                  trailing: const Icon(Icons.chevron_right),
                  onTap: () => Navigator.push(
                    context,
                    MaterialPageRoute<void>(
                      builder: (_) => const DeviceSettingsScreen(),
                    ),
                  ),
                ),
                const Divider(height: 1, indent: 70),
                ListTile(
                  leading: const _SettingIcon(Icons.tune_rounded),
                  title: const Text(
                    'Bitki sensör sınırları',
                    style: TextStyle(fontWeight: FontWeight.w800),
                  ),
                  subtitle: Text(
                    provider.connectedPlant == null
                        ? 'Önce bir bitki ekle'
                        : '${provider.connectedPlant!.name} için hedefler',
                  ),
                  trailing: const Icon(Icons.chevron_right),
                  onTap: provider.connectedPlant == null
                      ? null
                      : () => _showThresholds(context),
                ),
              ],
            ),
          ),
          const SizedBox(height: 20),
          const _GroupTitle('Tercihler'),
          Card(
            child: Column(
              children: [
                SwitchListTile(
                  secondary: const _SettingIcon(Icons.notifications_outlined),
                  title: const Text(
                    'Bildirimler',
                    style: TextStyle(fontWeight: FontWeight.w800),
                  ),
                  subtitle: const Text('Bakım uyarılarını göster'),
                  value: provider.notificationsEnabled,
                  onChanged: provider.setNotifications,
                ),
                const Divider(height: 1, indent: 70),
                SwitchListTile(
                  secondary: const _SettingIcon(Icons.dark_mode_outlined),
                  title: const Text(
                    'Koyu tema',
                    style: TextStyle(fontWeight: FontWeight.w800),
                  ),
                  subtitle: const Text('Gözleri yormayan koyu görünüm'),
                  value: provider.darkMode,
                  onChanged: provider.setDarkMode,
                ),
                const Divider(height: 1, indent: 70),
                const SwitchListTile(
                  secondary: _SettingIcon(Icons.auto_awesome_outlined),
                  title: Text(
                    'Otomatik bakım',
                    style: TextStyle(fontWeight: FontWeight.w800),
                  ),
                  subtitle: Text('Pompa ve toprak sensörü bekleniyor'),
                  value: false,
                  onChanged: null,
                ),
              ],
            ),
          ),
          const SizedBox(height: 20),
          const _GroupTitle('Bloomly'),
          Card(
            child: ListTile(
              leading: const _SettingIcon(Icons.info_outline),
              title: const Text(
                'Uygulama hakkında',
                style: TextStyle(fontWeight: FontWeight.w800),
              ),
              subtitle: const Text('Sürüm 1.0.0 · Grow with love.'),
              trailing: const Icon(Icons.chevron_right),
              onTap: () => showAboutDialog(
                context: context,
                applicationName: 'Bloomly',
                applicationVersion: '1.0.0',
                applicationIcon: const Icon(
                  Icons.eco,
                  color: AppColors.green,
                  size: 42,
                ),
                children: const [
                  Text(
                    'Arduino tabanlı akıllı bitki bakım sistemi. Sevgiyle geliştirildi.',
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }

  Future<void> _showThresholds(BuildContext context) async {
    final provider = context.read<AppProvider>();
    final plant = provider.connectedPlant!;
    var min = plant.temperatureMin;
    var max = plant.temperatureMax;
    var humidity = plant.humidityTarget;
    var light = plant.lightTarget;
    final save = await showDialog<bool>(
      context: context,
      builder: (context) => StatefulBuilder(
        builder: (context, setState) => AlertDialog(
          title: Text('${plant.name} hedefleri'),
          content: SizedBox(
            width: 430,
            child: SingleChildScrollView(
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  _DialogSlider(
                    label: 'En düşük sıcaklık',
                    value: min,
                    min: 5,
                    max: 29,
                    suffix: '°C',
                    onChanged: (value) =>
                        setState(() => min = value.clamp(5, max - 1)),
                  ),
                  _DialogSlider(
                    label: 'En yüksek sıcaklık',
                    value: max,
                    min: 10,
                    max: 40,
                    suffix: '°C',
                    onChanged: (value) =>
                        setState(() => max = value.clamp(min + 1, 40)),
                  ),
                  _DialogSlider(
                    label: 'Hava nemi hedefi',
                    value: humidity,
                    min: 20,
                    max: 90,
                    suffix: '%',
                    onChanged: (value) => setState(() => humidity = value),
                  ),
                  _DialogSlider(
                    label: 'Işık hedefi',
                    value: light,
                    min: 10,
                    max: 100,
                    suffix: '%',
                    onChanged: (value) => setState(() => light = value),
                  ),
                ],
              ),
            ),
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(context, false),
              child: const Text('Vazgeç'),
            ),
            FilledButton(
              onPressed: () => Navigator.pop(context, true),
              child: const Text('Kaydet'),
            ),
          ],
        ),
      ),
    );
    if (save == true) {
      await provider.updatePlant(
        plant.copyWith(
          temperatureMin: min,
          temperatureMax: max,
          humidityTarget: humidity,
          lightTarget: light,
        ),
      );
    }
  }
}

class DeviceSettingsScreen extends StatelessWidget {
  const DeviceSettingsScreen({super.key});
  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('Cihaz bağlantısı')),
    body: Align(
      alignment: Alignment.topCenter,
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 700),
        child: ListView(
          padding: const EdgeInsets.all(20),
          children: [
            const DemoBanner(),
            const SizedBox(height: 16),
            SoftCard(
              color: AppColors.sage.withValues(
                alpha: Theme.of(context).brightness == Brightness.dark
                    ? .12
                    : .65,
              ),
              child: const Row(
                children: [
                  Icon(
                    Icons.developer_board_outlined,
                    size: 42,
                    color: AppColors.green,
                  ),
                  SizedBox(width: 14),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          'Arduino istasyonu',
                          style: TextStyle(
                            fontSize: 18,
                            fontWeight: FontWeight.w900,
                          ),
                        ),
                        SizedBox(height: 4),
                        Text('Kablosuz iletişim modülü henüz eklenmedi.'),
                      ],
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 18),
            const Card(
              child: Column(
                children: [
                  ListTile(
                    enabled: false,
                    leading: CircleAvatar(child: Icon(Icons.bluetooth)),
                    title: Text('Bluetooth'),
                    subtitle: Text('Gelecekte kullanılacak bağlantı altyapısı'),
                    trailing: Chip(label: Text('Yakında')),
                  ),
                  Divider(height: 1, indent: 70),
                  ListTile(
                    enabled: false,
                    leading: CircleAvatar(child: Icon(Icons.wifi)),
                    title: Text('Wi-Fi'),
                    subtitle: Text('Gelecekte kullanılacak bağlantı altyapısı'),
                    trailing: Chip(label: Text('Yakında')),
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    ),
  );
}

class _GroupTitle extends StatelessWidget {
  const _GroupTitle(this.text);
  final String text;
  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.only(left: 5, bottom: 8),
    child: Text(
      text,
      style: Theme.of(context).textTheme.titleSmall?.copyWith(
        fontWeight: FontWeight.w900,
        color: AppColors.green,
      ),
    ),
  );
}

class _SettingIcon extends StatelessWidget {
  const _SettingIcon(this.icon);
  final IconData icon;
  @override
  Widget build(BuildContext context) => CircleAvatar(
    backgroundColor: AppColors.sage.withValues(alpha: .7),
    child: Icon(icon, color: AppColors.green),
  );
}

class _DialogSlider extends StatelessWidget {
  const _DialogSlider({
    required this.label,
    required this.value,
    required this.min,
    required this.max,
    required this.suffix,
    required this.onChanged,
  });
  final String label;
  final double value;
  final double min;
  final double max;
  final String suffix;
  final ValueChanged<double> onChanged;
  @override
  Widget build(BuildContext context) => Column(
    children: [
      Row(
        children: [
          Expanded(child: Text(label)),
          Text(
            '${value.round()} $suffix',
            style: const TextStyle(
              fontWeight: FontWeight.w800,
              color: AppColors.green,
            ),
          ),
        ],
      ),
      Slider(
        value: value,
        min: min,
        max: max,
        divisions: (max - min).round(),
        onChanged: onChanged,
      ),
    ],
  );
}
