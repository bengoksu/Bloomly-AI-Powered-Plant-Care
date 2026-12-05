import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../providers/app_provider.dart';
import '../theme/app_theme.dart';
import '../widgets/common.dart';

class CareScreen extends StatelessWidget {
  const CareScreen({super.key});

  void _notAvailable(BuildContext context, String hardware) =>
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            '$hardware henüz sisteme bağlı değil. Bu işlem gönderilmedi.',
          ),
        ),
      );

  @override
  Widget build(BuildContext context) {
    final provider = context.watch<AppProvider>();
    return ResponsivePage(
      child: ListView(
        padding: const EdgeInsets.fromLTRB(20, 22, 20, 30),
        children: [
          const PageHeader(
            title: 'Bakım ve kontrol',
            subtitle: 'Günlük bakımını kolayca planla.',
          ),
          const SizedBox(height: 18),
          SoftCard(
            color: AppColors.pink.withValues(
              alpha: Theme.of(context).brightness == Brightness.dark
                  ? .12
                  : .65,
            ),
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Container(
                  padding: const EdgeInsets.all(10),
                  decoration: BoxDecoration(
                    color: Colors.white.withValues(alpha: .6),
                    shape: BoxShape.circle,
                  ),
                  child: const Icon(
                    Icons.lightbulb_outline,
                    color: AppColors.green,
                  ),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        'Bugünün bakım önerisi',
                        style: Theme.of(context).textTheme.titleMedium
                            ?.copyWith(fontWeight: FontWeight.w900),
                      ),
                      const SizedBox(height: 5),
                      const Text(
                        'Yaprakların üzerindeki tozu yumuşak, nemli bir bezle al. Böylece ışığı daha iyi kullanabilir.',
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: 18),
          Text(
            'Kontroller',
            style: Theme.of(
              context,
            ).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.w900),
          ),
          const SizedBox(height: 10),
          _ControlTile(
            icon: Icons.autorenew_rounded,
            title: 'Otomatik sulama',
            subtitle: 'Toprak nemi sensörü ve pompa bekleniyor',
            enabled: false,
            value: false,
            onChanged: null,
          ),
          _ControlTile(
            icon: Icons.air_rounded,
            title: 'Otomatik havalandırma',
            subtitle: 'Bağlantı kurulduğunda fanı sıcaklığa göre yönetir',
            enabled: false,
            value: provider.automaticVentilation,
            onChanged: null,
          ),
          _ControlTile(
            icon: Icons.beach_access_outlined,
            title: 'Tatil modu',
            subtitle: 'Donanım bağlantısından sonra kullanılabilir',
            enabled: false,
            value: provider.vacationMode,
            onChanged: null,
          ),
          const SizedBox(height: 14),
          Row(
            children: [
              Expanded(
                child: FilledButton.tonalIcon(
                  onPressed: () => _notAvailable(context, 'Su pompası'),
                  icon: const Icon(Icons.water_drop_outlined),
                  label: const Text('Manuel sula'),
                ),
              ),
              const SizedBox(width: 10),
              Expanded(
                child: FilledButton.tonalIcon(
                  onPressed: () =>
                      _notAvailable(context, 'Kablosuz fan kontrolü'),
                  icon: const Icon(Icons.air),
                  label: const Text('Fanı aç'),
                ),
              ),
            ],
          ),
          const SizedBox(height: 22),
          Text(
            'Sulama geçmişi',
            style: Theme.of(
              context,
            ).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.w900),
          ),
          const SizedBox(height: 10),
          const SoftCard(
            child: Row(
              children: [
                CircleAvatar(
                  backgroundColor: AppColors.sage,
                  child: Icon(Icons.history, color: AppColors.green),
                ),
                SizedBox(width: 12),
                Expanded(
                  child: Text(
                    'Henüz gerçek sulama kaydı yok. Pompa bağlandığında işlemler burada listelenecek.',
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: 14),
          const DemoBanner(),
        ],
      ),
    );
  }
}

class _ControlTile extends StatelessWidget {
  const _ControlTile({
    required this.icon,
    required this.title,
    required this.subtitle,
    required this.enabled,
    required this.value,
    required this.onChanged,
  });
  final IconData icon;
  final String title;
  final String subtitle;
  final bool enabled;
  final bool value;
  final ValueChanged<bool>? onChanged;
  @override
  Widget build(BuildContext context) => Card(
    margin: const EdgeInsets.only(bottom: 10),
    child: ListTile(
      enabled: enabled,
      contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 7),
      leading: CircleAvatar(
        backgroundColor: AppColors.sage.withValues(alpha: .7),
        child: Icon(icon, color: AppColors.green),
      ),
      title: Text(title, style: const TextStyle(fontWeight: FontWeight.w800)),
      subtitle: Text(subtitle),
      trailing: Switch(value: value, onChanged: enabled ? onChanged : null),
    ),
  );
}
