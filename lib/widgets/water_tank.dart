import 'dart:math' as math;

import 'package:flutter/material.dart';

import '../theme/app_theme.dart';

class WaterTank extends StatefulWidget {
  const WaterTank({super.key, required this.level, this.height = 110});

  final double level;
  final double height;

  @override
  State<WaterTank> createState() => _WaterTankState();
}

class _WaterTankState extends State<WaterTank>
    with SingleTickerProviderStateMixin {
  late final AnimationController _controller = AnimationController(
    vsync: this,
    duration: const Duration(seconds: 2),
  )..repeat();

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => AnimatedBuilder(
    animation: _controller,
    builder: (context, child) => CustomPaint(
      size: Size(widget.height * .62, widget.height),
      painter: _TankPainter(level: widget.level, phase: _controller.value),
    ),
  );
}

class _TankPainter extends CustomPainter {
  const _TankPainter({required this.level, required this.phase});
  final double level;
  final double phase;

  @override
  void paint(Canvas canvas, Size size) {
    final rect = Rect.fromLTWH(2, 2, size.width - 4, size.height - 4);
    final tank = RRect.fromRectAndRadius(rect, const Radius.circular(16));
    canvas.save();
    canvas.clipRRect(tank);
    final waterTop = size.height * (1 - level.clamp(0, 100) / 100);
    final water = Path()..moveTo(0, waterTop);
    for (double x = 0; x <= size.width; x += 2) {
      final y =
          waterTop +
          math.sin((x / size.width * 2 * math.pi) + phase * 2 * math.pi) * 3;
      water.lineTo(x, y);
    }
    water
      ..lineTo(size.width, size.height)
      ..lineTo(0, size.height)
      ..close();
    canvas.drawPath(
      water,
      Paint()..color = AppColors.blue.withValues(alpha: .8),
    );
    canvas.restore();
    canvas.drawRRect(
      tank,
      Paint()
        ..color = AppColors.green
        ..style = PaintingStyle.stroke
        ..strokeWidth = 3,
    );
  }

  @override
  bool shouldRepaint(covariant _TankPainter oldDelegate) => true;
}
