import 'dart:convert';
import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';
import 'package:intl/intl.dart';
import 'package:provider/provider.dart';

import '../models/plant.dart';
import '../providers/app_provider.dart';
import '../theme/app_theme.dart';
import '../widgets/common.dart';
import '../widgets/plant_character.dart';

class PlantsScreen extends StatelessWidget {
  const PlantsScreen({super.key});

  Future<void> _openEditor(BuildContext context, [Plant? plant]) async {
    final result = await showModalBottomSheet<Plant>(
      context: context,
      isScrollControlled: true,
      useSafeArea: true,
      builder: (_) => PlantEditor(plant: plant),
    );
    if (result == null || !context.mounted) return;
    final provider = context.read<AppProvider>();
    if (plant == null) {
      await provider.addPlant(result);
    } else {
      await provider.updatePlant(result);
    }
  }

  @override
  Widget build(BuildContext context) {
    final provider = context.watch<AppProvider>();
    return ResponsivePage(
      child: ListView(
        padding: const EdgeInsets.fromLTRB(20, 22, 20, 28),
        children: [
          PageHeader(
            title: 'Bitkilerim',
            subtitle: 'Her bitkinin bakım bilgisi bir arada.',
            action: IconButton.filled(
              onPressed: () => _openEditor(context),
              tooltip: 'Yeni bitki ekle',
              icon: const Icon(Icons.add),
            ),
          ),
          const SizedBox(height: 18),
          SoftCard(
            color: AppColors.sage.withValues(
              alpha: Theme.of(context).brightness == Brightness.dark ? .12 : .7,
            ),
            child: const Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Icon(Icons.sensors_rounded, color: AppColors.green),
                SizedBox(width: 12),
                Expanded(
                  child: Text(
                    'Tek sensör istasyonu yalnızca “ölçülen bitki” olarak seçilen profili izler. Diğer profiller bakım rehberi olarak saklanır.',
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: 18),
          if (provider.plants.isEmpty)
            Padding(
              padding: const EdgeInsets.symmetric(vertical: 60),
              child: Column(
                children: [
                  const PlantCharacter(size: 150),
                  Text(
                    'İlk bitkini ekleyelim',
                    style: Theme.of(context).textTheme.titleLarge?.copyWith(
                      fontWeight: FontWeight.w800,
                    ),
                  ),
                  const SizedBox(height: 12),
                  FilledButton.icon(
                    onPressed: () => _openEditor(context),
                    icon: const Icon(Icons.add),
                    label: const Text('Yeni bitki ekle'),
                  ),
                ],
              ),
            )
          else
            ...provider.plants.map(
              (plant) => Padding(
                padding: const EdgeInsets.only(bottom: 14),
                child: _PlantCard(
                  plant: plant,
                  onEdit: () => _openEditor(context, plant),
                ),
              ),
            ),
        ],
      ),
    );
  }
}

class _PlantCard extends StatelessWidget {
  const _PlantCard({required this.plant, required this.onEdit});
  final Plant plant;
  final VoidCallback onEdit;

  @override
  Widget build(BuildContext context) {
    final image = plant.photoBase64 == null
        ? null
        : base64Decode(plant.photoBase64!);
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(15),
        child: Column(
          children: [
            Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                ClipRRect(
                  borderRadius: BorderRadius.circular(20),
                  child: SizedBox(
                    width: 88,
                    height: 100,
                    child: image == null
                        ? Container(
                            color: AppColors.sage,
                            child: const PlantCharacter(size: 86),
                          )
                        : Image.memory(
                            image,
                            fit: BoxFit.cover,
                            errorBuilder: (_, error, stackTrace) =>
                                const ColoredBox(
                                  color: AppColors.sage,
                                  child: Icon(Icons.local_florist, size: 40),
                                ),
                          ),
                  ),
                ),
                const SizedBox(width: 15),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Wrap(
                        spacing: 8,
                        runSpacing: 5,
                        children: [
                          Text(
                            plant.name,
                            style: Theme.of(context).textTheme.titleLarge
                                ?.copyWith(fontWeight: FontWeight.w900),
                          ),
                          if (plant.isConnected)
                            const Chip(
                              avatar: Icon(Icons.sensors, size: 16),
                              label: Text('Ölçülen bitki'),
                              visualDensity: VisualDensity.compact,
                            ),
                        ],
                      ),
                      Text(
                        plant.species,
                        style: const TextStyle(
                          color: AppColors.green,
                          fontWeight: FontWeight.w700,
                        ),
                      ),
                      const SizedBox(height: 8),
                      Text(
                        plant.careNote,
                        maxLines: 2,
                        overflow: TextOverflow.ellipsis,
                      ),
                    ],
                  ),
                ),
                PopupMenuButton<String>(
                  onSelected: (value) async {
                    final provider = context.read<AppProvider>();
                    if (value == 'edit') onEdit();
                    if (value == 'connect') {
                      await provider.connectPlant(plant.id);
                    }
                    if (value == 'delete' && context.mounted) {
                      final approved = await showDialog<bool>(
                        context: context,
                        builder: (context) => AlertDialog(
                          title: Text('${plant.name} silinsin mi?'),
                          content: const Text(
                            'Bu bitkinin profil bilgileri silinecek.',
                          ),
                          actions: [
                            TextButton(
                              onPressed: () => Navigator.pop(context, false),
                              child: const Text('Vazgeç'),
                            ),
                            FilledButton(
                              onPressed: () => Navigator.pop(context, true),
                              child: const Text('Sil'),
                            ),
                          ],
                        ),
                      );
                      if (approved == true) {
                        await provider.deletePlant(plant.id);
                      }
                    }
                  },
                  itemBuilder: (_) => [
                    const PopupMenuItem(value: 'edit', child: Text('Düzenle')),
                    if (!plant.isConnected)
                      const PopupMenuItem(
                        value: 'connect',
                        child: Text('Ölçülen bitki yap'),
                      ),
                    const PopupMenuItem(value: 'delete', child: Text('Sil')),
                  ],
                ),
              ],
            ),
            const SizedBox(height: 14),
            const Divider(height: 1),
            const SizedBox(height: 13),
            Wrap(
              spacing: 14,
              runSpacing: 8,
              children: [
                _Target(
                  icon: Icons.thermostat,
                  text:
                      '${plant.temperatureMin.toStringAsFixed(0)}–${plant.temperatureMax.toStringAsFixed(0)} °C',
                ),
                _Target(
                  icon: Icons.water_drop_outlined,
                  text: 'Nem %${plant.humidityTarget.toStringAsFixed(0)}',
                ),
                _Target(
                  icon: Icons.light_mode_outlined,
                  text: 'Işık %${plant.lightTarget.toStringAsFixed(0)}',
                ),
                _Target(
                  icon: Icons.history,
                  text: plant.lastWatered == null
                      ? 'Sulama kaydı yok'
                      : 'Son sulama ${DateFormat('d MMM', 'tr').format(plant.lastWatered!)}',
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}

class _Target extends StatelessWidget {
  const _Target({required this.icon, required this.text});
  final IconData icon;
  final String text;
  @override
  Widget build(BuildContext context) => Row(
    mainAxisSize: MainAxisSize.min,
    children: [
      Icon(icon, size: 17, color: AppColors.green),
      const SizedBox(width: 5),
      Text(text, style: Theme.of(context).textTheme.labelMedium),
    ],
  );
}

class PlantEditor extends StatefulWidget {
  const PlantEditor({super.key, this.plant});
  final Plant? plant;

  @override
  State<PlantEditor> createState() => _PlantEditorState();
}

class _PlantEditorState extends State<PlantEditor> {
  final _formKey = GlobalKey<FormState>();
  late final TextEditingController _name;
  late final TextEditingController _note;
  late String _species;
  late double _tempMin;
  late double _tempMax;
  late double _humidity;
  late double _light;
  String? _photo;
  static const species = [
    'Monstera',
    'Orkide',
    'Sukulent',
    'Barış çiçeği',
    'Paşa kılıcı',
    'Diğer',
  ];

  @override
  void initState() {
    super.initState();
    final plant = widget.plant;
    _name = TextEditingController(text: plant?.name);
    _note = TextEditingController(
      text: plant?.careNote ?? 'Aydınlık ve sakin bir yerde bakımını takip et.',
    );
    _species = species.contains(plant?.species) ? plant!.species : 'Diğer';
    _tempMin = plant?.temperatureMin ?? 18;
    _tempMax = plant?.temperatureMax ?? 28;
    _humidity = plant?.humidityTarget ?? 55;
    _light = plant?.lightTarget ?? 70;
    _photo = plant?.photoBase64;
  }

  @override
  void dispose() {
    _name.dispose();
    _note.dispose();
    super.dispose();
  }

  Future<void> _pickImage() async {
    final file = await ImagePicker().pickImage(
      source: ImageSource.gallery,
      maxWidth: 900,
      imageQuality: 75,
    );
    if (file == null) return;
    final bytes = await file.readAsBytes();
    if (mounted) setState(() => _photo = base64Encode(bytes));
  }

  void _save() {
    if (!_formKey.currentState!.validate()) return;
    Navigator.pop(
      context,
      Plant(
        id:
            widget.plant?.id ??
            DateTime.now().microsecondsSinceEpoch.toString(),
        name: _name.text.trim(),
        species: _species,
        careNote: _note.text.trim(),
        temperatureMin: _tempMin,
        temperatureMax: _tempMax,
        humidityTarget: _humidity,
        lightTarget: _light,
        lastWatered: widget.plant?.lastWatered,
        photoBase64: _photo,
        isConnected: widget.plant?.isConnected ?? false,
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final bottom = MediaQuery.viewInsetsOf(context).bottom;
    final image = _photo == null
        ? null
        : Uint8List.fromList(base64Decode(_photo!));
    return Padding(
      padding: EdgeInsets.only(bottom: bottom),
      child: DraggableScrollableSheet(
        initialChildSize: .92,
        minChildSize: .65,
        maxChildSize: .98,
        expand: false,
        builder: (context, controller) => Material(
          color: Theme.of(context).scaffoldBackgroundColor,
          borderRadius: const BorderRadius.vertical(top: Radius.circular(28)),
          child: Form(
            key: _formKey,
            child: ListView(
              controller: controller,
              padding: const EdgeInsets.all(22),
              children: [
                Row(
                  children: [
                    Expanded(
                      child: Text(
                        widget.plant == null ? 'Yeni bitki' : 'Bitkiyi düzenle',
                        style: Theme.of(context).textTheme.headlineSmall
                            ?.copyWith(fontWeight: FontWeight.w900),
                      ),
                    ),
                    IconButton(
                      onPressed: () => Navigator.pop(context),
                      icon: const Icon(Icons.close),
                    ),
                  ],
                ),
                const SizedBox(height: 16),
                Center(
                  child: InkWell(
                    onTap: _pickImage,
                    borderRadius: BorderRadius.circular(24),
                    child: ClipRRect(
                      borderRadius: BorderRadius.circular(24),
                      child: SizedBox(
                        width: 145,
                        height: 130,
                        child: image == null
                            ? Container(
                                color: AppColors.sage,
                                child: const Column(
                                  mainAxisAlignment: MainAxisAlignment.center,
                                  children: [
                                    Icon(
                                      Icons.add_a_photo_outlined,
                                      color: AppColors.green,
                                      size: 34,
                                    ),
                                    SizedBox(height: 7),
                                    Text('Fotoğraf ekle'),
                                  ],
                                ),
                              )
                            : Image.memory(image, fit: BoxFit.cover),
                      ),
                    ),
                  ),
                ),
                const SizedBox(height: 18),
                TextFormField(
                  controller: _name,
                  textInputAction: TextInputAction.next,
                  decoration: const InputDecoration(labelText: 'Bitkinin adı'),
                  validator: (value) => value == null || value.trim().isEmpty
                      ? 'Bir isim yazmalısın.'
                      : null,
                ),
                const SizedBox(height: 12),
                DropdownButtonFormField<String>(
                  initialValue: _species,
                  decoration: const InputDecoration(labelText: 'Bitki türü'),
                  items: species
                      .map(
                        (item) =>
                            DropdownMenuItem(value: item, child: Text(item)),
                      )
                      .toList(),
                  onChanged: (value) => setState(() => _species = value!),
                ),
                const SizedBox(height: 12),
                TextFormField(
                  controller: _note,
                  maxLines: 3,
                  decoration: const InputDecoration(labelText: 'Bakım notu'),
                ),
                const SizedBox(height: 20),
                _SliderField(
                  label: 'En düşük sıcaklık',
                  value: _tempMin,
                  min: 5,
                  max: 30,
                  suffix: '°C',
                  onChanged: (value) =>
                      setState(() => _tempMin = value.clamp(5, _tempMax - 1)),
                ),
                _SliderField(
                  label: 'En yüksek sıcaklık',
                  value: _tempMax,
                  min: 10,
                  max: 40,
                  suffix: '°C',
                  onChanged: (value) =>
                      setState(() => _tempMax = value.clamp(_tempMin + 1, 40)),
                ),
                _SliderField(
                  label: 'Hedef hava nemi',
                  value: _humidity,
                  min: 20,
                  max: 90,
                  suffix: '%',
                  onChanged: (value) => setState(() => _humidity = value),
                ),
                _SliderField(
                  label: 'Hedef ışık',
                  value: _light,
                  min: 10,
                  max: 100,
                  suffix: '%',
                  onChanged: (value) => setState(() => _light = value),
                ),
                const SizedBox(height: 10),
                FilledButton.icon(
                  onPressed: _save,
                  icon: const Icon(Icons.check),
                  label: const Text('Kaydet'),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class _SliderField extends StatelessWidget {
  const _SliderField({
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
