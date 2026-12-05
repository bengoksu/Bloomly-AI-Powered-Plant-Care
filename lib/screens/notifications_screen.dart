import 'package:flutter/material.dart';
import 'package:intl/intl.dart';
import 'package:provider/provider.dart';

import '../models/app_notification.dart';
import '../providers/app_provider.dart';
import '../theme/app_theme.dart';

class NotificationsScreen extends StatelessWidget {
  const NotificationsScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final provider = context.watch<AppProvider>();
    return Scaffold(
      appBar: AppBar(
        title: const Text('Bildirimler'),
        actions: [
          TextButton(
            onPressed: provider.unreadCount == 0 ? null : provider.markAllRead,
            child: const Text('Tümünü okundu yap'),
          ),
        ],
      ),
      body: provider.notifications.isEmpty
          ? const Center(child: Text('Henüz bildirim yok.'))
          : ListView.separated(
              padding: const EdgeInsets.all(20),
              itemCount: provider.notifications.length,
              separatorBuilder: (_, index) => const SizedBox(height: 10),
              itemBuilder: (context, index) {
                final item = provider.notifications[index];
                final color = switch (item.kind) {
                  NotificationKind.warning => const Color(0xFFD17E67),
                  NotificationKind.info => AppColors.blue,
                  NotificationKind.success => AppColors.green,
                };
                return Card(
                  color: item.isRead ? null : color.withValues(alpha: .12),
                  child: ListTile(
                    contentPadding: const EdgeInsets.all(14),
                    onTap: () => provider.markRead(item.id),
                    leading: CircleAvatar(
                      backgroundColor: color.withValues(alpha: .18),
                      child: Icon(Icons.notifications_outlined, color: color),
                    ),
                    title: Text(
                      item.title,
                      style: TextStyle(
                        fontWeight: item.isRead
                            ? FontWeight.w600
                            : FontWeight.w900,
                      ),
                    ),
                    subtitle: Padding(
                      padding: const EdgeInsets.only(top: 5),
                      child: Text(
                        '${item.message}\n${DateFormat('d MMM, HH:mm', 'tr').format(item.createdAt)}',
                      ),
                    ),
                    trailing: item.isRead
                        ? null
                        : const Icon(
                            Icons.circle,
                            size: 10,
                            color: AppColors.green,
                          ),
                  ),
                );
              },
            ),
    );
  }
}
