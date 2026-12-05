import 'package:flutter/material.dart';
import 'package:intl/date_symbol_data_local.dart';
import 'package:provider/provider.dart';

import 'providers/app_provider.dart';
import 'screens/app_shell.dart';
import 'screens/splash_screen.dart';
import 'theme/app_theme.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  await initializeDateFormatting('tr');
  final provider = AppProvider();
  await provider.initialize();
  runApp(
    ChangeNotifierProvider.value(value: provider, child: const BloomlyApp()),
  );
}

class BloomlyApp extends StatelessWidget {
  const BloomlyApp({super.key, this.skipSplash = false});
  final bool skipSplash;

  @override
  Widget build(BuildContext context) {
    final darkMode = context.watch<AppProvider>().darkMode;
    return MaterialApp(
      debugShowCheckedModeBanner: false,
      title: 'Bloomly',
      theme: AppTheme.light(),
      darkTheme: AppTheme.dark(),
      themeMode: darkMode ? ThemeMode.dark : ThemeMode.light,
      home: skipSplash ? const AppShell() : const SplashScreen(),
    );
  }
}
