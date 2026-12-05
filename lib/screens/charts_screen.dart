import 'dart:math' as math;

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:intl/intl.dart';

import '../models/measurement.dart';
import '../providers/app_provider.dart';
import '../theme/app_theme.dart';
import '../widgets/common.dart';
import '../widgets/line_chart.dart';

enum ChartMetric { temperature, humidity, light, water }

class ChartsScreen extends StatefulWidget {
  const ChartsScreen({super.key});

  @override
  State<ChartsScreen> createState() => _ChartsScreenState();
}

class _ChartsScreenState extends State<ChartsScreen> {
  bool weekly = false;
  ChartMetric metric = ChartMetric.temperature;
  DateTimeRange? selectedRange;

  @override
  Widget build(BuildContext context) {
    final provider = context.watch<AppProvider>();

    final values = provider.history(weekly: weekly, dateRange: selectedRange);

    final config = _config(metric, values);

    final validValues = config.values.whereType<double>().toList();

    final hasData = validValues.isNotEmpty;

    final times = values.map((e) => e.time).toList();

    final minimum = hasData ? validValues.reduce(math.min) : null;

    final maximum = hasData ? validValues.reduce(math.max) : null;

    final average = hasData
        ? validValues.reduce((a, b) => a + b) / validValues.length
        : null;

    final validTimes = <DateTime>[
      for (var i = 0; i < config.values.length; i++)
        if (config.values[i] != null) times[i],
    ];

    return ResponsivePage(
      child: ListView(
        padding: const EdgeInsets.fromLTRB(20, 22, 20, 30),
        children: [
          const PageHeader(
            title: 'Grafikler',
            subtitle: 'Bitkinin değişimini zaman içinde izle.',
          ),

          const SizedBox(height: 18),

          SoftCard(
            color: AppColors.sage.withValues(alpha: .35),
            child: Row(
              children: [
                const Icon(Icons.analytics_outlined, color: AppColors.green),
                const SizedBox(width: 12),
                Expanded(
                  child: Text(
                    provider.historyLoading
                        ? 'Geçmiş ölçümler yükleniyor...'
                        : provider.historyError != null
                        ? 'Veriler güncellenemedi.'
                        : 'Gerçek sensör ölçümleri',
                  ),
                ),
                IconButton(
                  tooltip: 'Ölçümleri yenile',
                  icon: const Icon(Icons.refresh_rounded),
                  onPressed: () => provider.fetchHistory(),
                ),
              ],
            ),
          ),

          if (provider.historyError != null)
            Padding(
              padding: const EdgeInsets.only(top: 8),
              child: Text(
                '${provider.historyError!} Varsa son alınan kayıtlar gösteriliyor.',
                style: const TextStyle(color: Colors.orange, fontSize: 12),
              ),
            ),

          const SizedBox(height: 16),

          Row(
            children: [
              Expanded(
                child: SegmentedButton<bool>(
                  segments: const [
                    ButtonSegment(value: false, label: Text('Günlük')),
                    ButtonSegment(value: true, label: Text('Haftalık')),
                  ],
                  emptySelectionAllowed: true,
                  selected: selectedRange == null ? {weekly} : <bool>{},
                  onSelectionChanged: (value) {
                    if (value.isEmpty) return;

                    setState(() {
                      weekly = value.first;
                      selectedRange = null;
                    });
                  },
                ),
              ),

              const SizedBox(width: 10),

              IconButton.filledTonal(
                tooltip: 'Tarih aralığı seç',
                icon: const Icon(Icons.date_range_outlined),
                onPressed: () async {
                  final now = DateTime.now();

                  final range = await showDateRangePicker(
                    context: context,
                    firstDate: now.subtract(const Duration(days: 90)),
                    lastDate: now,
                    initialDateRange:
                        selectedRange ??
                        DateTimeRange(
                          start: now.subtract(Duration(days: weekly ? 6 : 0)),
                          end: now,
                        ),
                  );

                  if (range != null && mounted) {
                    setState(() {
                      selectedRange = range;
                    });
                  }
                },
              ),
            ],
          ),

          if (selectedRange != null)
            Padding(
              padding: const EdgeInsets.only(top: 12),
              child: Text(
                '${DateFormat('dd.MM.yyyy').format(selectedRange!.start)}'
                ' - '
                '${DateFormat('dd.MM.yyyy').format(selectedRange!.end)}',
                style: const TextStyle(fontWeight: FontWeight.w600),
              ),
            ),

          const SizedBox(height: 16),

          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: ChartMetric.values.map((item) {
              final itemConfig = _config(item, values);

              return ChoiceChip(
                avatar: Icon(itemConfig.icon, size: 18),
                label: Text(itemConfig.title),
                selected: metric == item,
                onSelected: (_) {
                  setState(() => metric = item);
                },
              );
            }).toList(),
          ),

          const SizedBox(height: 14),

          SoftCard(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    Icon(config.icon, color: config.color),

                    const SizedBox(width: 8),

                    Expanded(
                      child: Text(
                        config.title,
                        style: Theme.of(context).textTheme.titleLarge?.copyWith(
                          fontWeight: FontWeight.w900,
                        ),
                      ),
                    ),

                    Text(
                      selectedRange != null
                          ? 'Özel aralık'
                          : weekly
                          ? 'Son 7 gün'
                          : 'Son 24 saat',
                      style: Theme.of(context).textTheme.labelMedium,
                    ),
                  ],
                ),

                const SizedBox(height: 8),

                Text(
                  '${validValues.length} geçerli ölçüm',
                  style: Theme.of(context).textTheme.bodySmall,
                ),

                const SizedBox(height: 20),

                if (provider.historyLoading)
                  const SizedBox(
                    height: 190,
                    child: Center(child: CircularProgressIndicator()),
                  )
                else
                  BloomlyLineChart(
                    values: config.values,
                    times: times,
                    color: config.color,
                  ),

                if (hasData)
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      Text(
                        DateFormat('dd.MM HH:mm').format(validTimes.first),
                        style: Theme.of(context).textTheme.labelSmall,
                      ),
                      if (validTimes.length > 1)
                        Text(
                          DateFormat('dd.MM HH:mm').format(validTimes.last),
                          style: Theme.of(context).textTheme.labelSmall,
                        ),
                    ],
                  ),

                if (!hasData &&
                    metric == ChartMetric.water &&
                    !provider.historyLoading)
                  const Center(
                    child: Text(
                      'Geçerli su seviyesi ölçümü bulunmuyor.',
                      textAlign: TextAlign.center,
                      style: TextStyle(color: Colors.grey, fontSize: 12),
                    ),
                  ),

                const SizedBox(height: 16),

                Row(
                  children: [
                    Expanded(
                      child: _Stat(
                        label: 'En düşük',
                        value: minimum == null
                            ? '--'
                            : '${minimum.toStringAsFixed(1)}${config.unit}',
                      ),
                    ),

                    Expanded(
                      child: _Stat(
                        label: 'Ortalama',
                        value: average == null
                            ? '--'
                            : '${average.toStringAsFixed(1)}${config.unit}',
                      ),
                    ),

                    Expanded(
                      child: _Stat(
                        label: 'En yüksek',
                        value: maximum == null
                            ? '--'
                            : '${maximum.toStringAsFixed(1)}${config.unit}',
                      ),
                    ),
                  ],
                ),
              ],
            ),
          ),

          const SizedBox(height: 14),

          SoftCard(
            child: Row(
              children: [
                const Icon(Icons.schedule_rounded, color: AppColors.green),
                const SizedBox(width: 12),
                Expanded(
                  child: Text(
                    values.isEmpty
                        ? 'Seçilen tarih aralığında kayıt bulunamadı.'
                        : 'Cihaz çalışırken ölçümler yaklaşık 5 dakikada bir kaydedilir.',
                  ),
                ),
              ],
            ),
          ),

          const SizedBox(height: 14),

          SoftCard(
            color: AppColors.sage.withValues(
              alpha: Theme.of(context).brightness == Brightness.dark
                  ? .12
                  : .55,
            ),
            child: const Row(
              children: [
                Icon(Icons.grass_rounded, color: AppColors.green),
                SizedBox(width: 12),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        'Toprak nemi',
                        style: TextStyle(fontWeight: FontWeight.w800),
                      ),
                      SizedBox(height: 3),
                      Text(
                        'Geçmiş veriler sensör bağlandıktan sonra burada görünecek.',
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  _ChartConfig _config(ChartMetric item, List<Measurement> values) =>
      switch (item) {
        ChartMetric.temperature => _ChartConfig(
          'Sıcaklık',
          Icons.thermostat,
          const Color(0xFFD17E67),
          ' °C',
          values.map((e) => e.temperature).toList(),
        ),

        ChartMetric.humidity => _ChartConfig(
          'Hava nemi',
          Icons.water_drop_outlined,
          AppColors.blue,
          '%',
          values.map((e) => e.humidity).toList(),
        ),

        ChartMetric.light => _ChartConfig(
          'Işık seviyesi',
          Icons.light_mode_outlined,
          const Color(0xFFD8A841),
          '%',
          values.map((e) => e.light).toList(),
        ),

        ChartMetric.water => _ChartConfig(
          'Su deposu',
          Icons.water_rounded,
          AppColors.green,
          '%',
          values.map((e) => e.waterLevel).toList(),
        ),
      };
}

class _ChartConfig {
  const _ChartConfig(this.title, this.icon, this.color, this.unit, this.values);

  final String title;
  final IconData icon;
  final Color color;
  final String unit;
  final List<double?> values;
}

class _Stat extends StatelessWidget {
  const _Stat({required this.label, required this.value});

  final String label;
  final String value;

  @override
  Widget build(BuildContext context) => Column(
    children: [
      Text(label, style: Theme.of(context).textTheme.labelMedium),

      const SizedBox(height: 4),

      Text(
        value,
        style: Theme.of(context).textTheme.titleMedium?.copyWith(
          fontWeight: FontWeight.w900,
          color: AppColors.green,
        ),
      ),
    ],
  );
}
