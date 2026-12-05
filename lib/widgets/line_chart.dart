import 'dart:math' as math;

import 'package:flutter/material.dart';

class BloomlyLineChart extends StatelessWidget {
  const BloomlyLineChart({
    super.key,
    required this.values,
    required this.color,
    this.times,
    this.height = 190,
  });

  final List<double?> values;
  final List<DateTime>? times;
  final Color color;
  final double height;

  @override
  Widget build(BuildContext context) {
    final validValues = values.whereType<double>();

    if (validValues.isEmpty) {
      return SizedBox(
        height: height,
        child: const Center(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Icon(Icons.show_chart_rounded, size: 40, color: Colors.grey),
              SizedBox(height: 10),
              Text('Henüz ölçüm bulunmuyor.'),
              SizedBox(height: 4),
              Text(
                'Yeni sensör verileri bekleniyor.',
                style: TextStyle(color: Colors.grey, fontSize: 12),
              ),
            ],
          ),
        ),
      );
    }

    return SizedBox(
      height: height,
      width: double.infinity,
      child: CustomPaint(
        painter: _ChartPainter(
          values: values,
          times: times,
          color: color,
          gridColor: Theme.of(context).dividerColor,
        ),
      ),
    );
  }
}

class _ChartPainter extends CustomPainter {
  const _ChartPainter({
    required this.values,
    required this.times,
    required this.color,
    required this.gridColor,
  });

  final List<double?> values;
  final List<DateTime>? times;
  final Color color;
  final Color gridColor;

  @override
  void paint(Canvas canvas, Size size) {
    const padding = 10.0;

    if (size.width <= 20 || size.height <= 20) {
      return;
    }

    final area = Rect.fromLTWH(
      padding,
      padding,
      size.width - padding * 2,
      size.height - padding * 2,
    );

    final grid = Paint()
      ..color = gridColor.withValues(alpha: .4)
      ..strokeWidth = 1;

    for (var i = 0; i < 4; i++) {
      final y = area.top + area.height / 3 * i;

      canvas.drawLine(Offset(area.left, y), Offset(area.right, y), grid);
    }

    final validValues = values.whereType<double>().toList();

    if (validValues.isEmpty) return;

    final minValue = validValues.reduce(math.min);
    final maxValue = validValues.reduce(math.max);

    final margin = math.max(0.5, (maxValue - minValue) * 0.1);

    final lower = minValue - margin;
    final upper = maxValue + margin;
    final range = upper - lower;

    final chartTimes = times;

    final useTimes =
        chartTimes != null &&
        chartTimes.length == values.length &&
        chartTimes.length > 1;

    final segments = <List<Offset>>[];
    var currentSegment = <Offset>[];

    for (var i = 0; i < values.length; i++) {
      final value = values[i];

      if (value == null) {
        if (currentSegment.isNotEmpty) {
          segments.add(currentSegment);
          currentSegment = <Offset>[];
        }
        continue;
      }

      double x;

      if (useTimes) {
        final total = chartTimes.last
            .difference(chartTimes.first)
            .inMilliseconds;

        final elapsed = chartTimes[i]
            .difference(chartTimes.first)
            .inMilliseconds;

        x = total > 0
            ? area.left + area.width * elapsed / total
            : area.center.dx;

        if (i > 0 &&
            chartTimes[i].difference(chartTimes[i - 1]).inMinutes > 10 &&
            currentSegment.isNotEmpty) {
          segments.add(currentSegment);
          currentSegment = <Offset>[];
        }
      } else {
        x = values.length == 1
            ? area.center.dx
            : area.left + area.width * i / (values.length - 1);
      }

      final y = area.bottom - ((value - lower) / range) * area.height;

      currentSegment.add(Offset(x, y));
    }

    if (currentSegment.isNotEmpty) {
      segments.add(currentSegment);
    }

    for (final points in segments) {
      if (points.length == 1) {
        canvas.drawCircle(points.first, 4.5, Paint()..color = color);
        continue;
      }

      final path = Path()..moveTo(points.first.dx, points.first.dy);

      final fill = Path()
        ..moveTo(points.first.dx, area.bottom)
        ..lineTo(points.first.dx, points.first.dy);

      for (final point in points.skip(1)) {
        path.lineTo(point.dx, point.dy);
        fill.lineTo(point.dx, point.dy);
      }

      fill.lineTo(points.last.dx, area.bottom);
      fill.close();

      canvas.drawPath(
        fill,
        Paint()
          ..shader = LinearGradient(
            colors: [color.withValues(alpha: .3), color.withValues(alpha: .02)],
            begin: Alignment.topCenter,
            end: Alignment.bottomCenter,
          ).createShader(area),
      );

      canvas.drawPath(
        path,
        Paint()
          ..color = color
          ..style = PaintingStyle.stroke
          ..strokeWidth = 3
          ..strokeCap = StrokeCap.round
          ..strokeJoin = StrokeJoin.round,
      );
    }
  }

  @override
  bool shouldRepaint(covariant _ChartPainter oldDelegate) =>
      oldDelegate.values != values ||
      oldDelegate.times != times ||
      oldDelegate.color != color ||
      oldDelegate.gridColor != gridColor;
}
