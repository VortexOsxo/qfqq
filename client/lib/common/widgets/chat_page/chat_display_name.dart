import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:qfqq/common/models/chat.dart';
import 'package:qfqq/common/models/user.dart';
import 'package:qfqq/common/providers/users_provider.dart';
import 'package:qfqq/common/services/auth_service.dart';
import 'package:qfqq/generated/l10n.dart';

class ChatDisplayName extends ConsumerWidget {
  final Chat chat;

  const ChatDisplayName({super.key, required this.chat});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final users = ref.watch(usersProvider);
    final currentUserId = ref.watch(authStateProvider.select((state) => state.user?.id));

    final chatName = _chatDisplayName(chat, users, currentUserId, S.of(context));

    return Text(
      chatName,
      maxLines: 1,
      overflow: TextOverflow.ellipsis,
      style: Theme.of(context).textTheme.titleMedium,
    );
  }

  String _chatDisplayName(Chat chat, List<User> users, int? currentUserId, S loc) {
    if (chat.userIds.length != 2) return chat.name;
    if (currentUserId == null || !chat.userIds.contains(currentUserId)) {
      return loc.chatPageTitle;
    }
    final otherId = chat.userIds.firstWhere((id) => id != currentUserId);
    for (final user in users) {
      if (user.id == otherId) return user.displayName;
    }
    return loc.chatMessageUser(otherId);
  }
}
