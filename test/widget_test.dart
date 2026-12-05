import 'package:bloomly/main.dart';
import 'package:bloomly/providers/app_provider.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:intl/date_symbol_data_local.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';

void main() {
  testWidgets('Bloomly ana ekranı ve navigasyonu açılır', (tester) async {
    SharedPreferences.setMockInitialValues({});
    await initializeDateFormatting('tr');
    final provider = AppProvider();
    await provider.initialize();

    await tester.pumpWidget(
      ChangeNotifierProvider.value(
        value: provider,
        child: const BloomlyApp(skipSplash: true),
      ),
    );
    await tester.pump();

    expect(find.text('Merhaba anne!'), findsOneWidget);
    expect(find.text('Demo modu · Değerler örnektir'), findsOneWidget);
    expect(find.text('Bitkilerim'), findsOneWidget);

    await tester.tap(find.text('Bitkilerim'));
    await tester.pump();
    expect(
      find.textContaining('Tek sensör istasyonu yalnızca'),
      findsOneWidget,
    );
  });
}
