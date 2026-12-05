import 'dart:math' as math;

import 'package:flutter/material.dart';

import '../theme/app_theme.dart';

class PlantCharacter extends StatefulWidget {
  const PlantCharacter({super.key, this.size = 150, this.happy = true});

  final double size;
  final bool happy;

  @override
  State<PlantCharacter> createState() => _PlantCharacterState();
}

class _PlantCharacterState extends State<PlantCharacter>
    with SingleTickerProviderStateMixin {
  late final AnimationController _controller = AnimationController(
    vsync: this,
    duration: const Duration(seconds: 3),
  )..repeat(reverse: true);

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => AnimatedBuilder(
    animation: _controller,
    builder: (context, child) => Transform.rotate(
      angle: math.sin(_controller.value * math.pi * 2) * .025,
      alignment: Alignment.bottomCenter,
      child: Transform.translate(
        offset: Offset(0, -math.sin(_controller.value * math.pi) * 3),
        child: CustomPaint(
          size: Size.square(widget.size),
          painter: _PlantPainter(happy: widget.happy),
        ),
      ),
    ),
  );
}

class _PlantPainter extends CustomPainter {
  const _PlantPainter({required this.happy});

  final bool happy;

  @override
  void paint(Canvas canvas, Size size) {
    final scale = size.width / 160;
    canvas.scale(scale);
    final leaf = Paint()..color = AppColors.green;
    final lightLeaf = Paint()..color = const Color(0xFF7FAA75);
    final pot = Paint()..color = const Color(0xFFE3A99F);
    final potDark = Paint()..color = const Color(0xFFCA8E86);
    final ink = Paint()
      ..color = AppColors.ink
      ..strokeWidth = 3
      ..strokeCap = StrokeCap.round
      ..style = PaintingStyle.stroke;

    canvas.drawRRect(
      RRect.fromRectAndRadius(
        const Rect.fromLTWH(47, 102, 66, 45),
        const Radius.circular(18),
      ),
      pot,
    );
    canvas.drawRRect(
      RRect.fromRectAndRadius(
        const Rect.fromLTWH(40, 96, 80, 18),
        const Radius.circular(9),
      ),
      potDark,
    );
    canvas.drawLine(
      const Offset(80, 98),
      const Offset(80, 48),
      ink..color = AppColors.green,
    );
    canvas.drawOval(const Rect.fromLTWH(39, 36, 43, 30), leaf);
    canvas.drawOval(const Rect.fromLTWH(79, 29, 45, 32), lightLeaf);
    canvas.drawOval(const Rect.fromLTWH(51, 61, 33, 25), lightLeaf);
    canvas.drawOval(const Rect.fromLTWH(79, 58, 38, 27), leaf);

    final face = Paint()
      ..color = AppColors.ink
      ..style = PaintingStyle.fill;
    canvas.drawCircle(const Offset(68, 122), 2.6, face);
    canvas.drawCircle(const Offset(92, 122), 2.6, face);
    final smile = Path()..moveTo(72, happy ? 130 : 136);
    if (happy) {
      smile.quadraticBezierTo(80, 139, 89, 130);
    } else {
      smile.quadraticBezierTo(80, 127, 89, 136);
    }
    canvas.drawPath(smile, ink..color = AppColors.ink);
    canvas.drawCircle(
      const Offset(61, 130),
      4,
      Paint()..color = AppColors.pink.withValues(alpha: .8),
    );
    canvas.drawCircle(
      const Offset(99, 130),
      4,
      Paint()..color = AppColors.pink.withValues(alpha: .8),
    );
  }

  @override
  bool shouldRepaint(covariant _PlantPainter oldDelegate) =>
      oldDelegate.happy != happy;
}
