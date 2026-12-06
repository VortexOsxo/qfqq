import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:qfqq/common/models/chat.dart';
import 'package:qfqq/common/providers/chats_provider.dart';
import 'package:qfqq/common/providers/router_provider.dart';
import 'package:qfqq/common/utils/platform.dart';
import 'package:qfqq/common/widgets/chat_page/chat_display_name.dart';
import 'package:qfqq/generated/l10n.dart';

class ChatSidebar extends ConsumerWidget {
  final List<Chat> chats;

  const ChatSidebar({super.key, required this.chats});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final loc = S.of(context);
    final colorScheme = Theme.of(context).colorScheme;

    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.all(16),
          child: Align(
            alignment: Alignment.centerLeft,
            child: Text(
              loc.chatListTitle,
              style: Theme.of(context).textTheme.titleSmall,
            ),
          ),
        ),
        Expanded(
          child:
              chats.isEmpty
                  ? Center(child: Text(loc.chatListEmpty))
                  : ListView.builder(
                    itemCount: chats.length,
                    itemBuilder: (context, index) {
                      final chat = chats[index];
                      final isSelected = ref.watch(chatUiProvider.select((s) => s.chatId == chat.id));
                      return Padding(
                        padding: const EdgeInsets.symmetric(
                          horizontal: 8,
                          vertical: 4,
                        ),
                        child: Material(
                          color: Colors.transparent,
                          child: ListTile(
                            title: Row(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Flexible(child: ChatDisplayName(chat: chat)),
                                if (!chat.isUpToDate)
                                  Padding(
                                    padding: const EdgeInsets.only(
                                      left: 6,
                                      top: 5,
                                    ),
                                    child: Icon(
                                      Icons.circle,
                                      size: 8,
                                      color: colorScheme.primary,
                                    ),
                                  ),
                              ],
                            ),
                            selected: isSelected,
                            selectedTileColor: colorScheme.primary.withValues(
                              alpha: 0.16,
                            ),
                            shape: RoundedRectangleBorder(
                              borderRadius: BorderRadius.circular(8),
                            ),
                            onTap: () {
                              ref
                                  .read(chatUiProvider.notifier)
                                  .selectChat(chat.id);
                              if (isMobile) {
                                ref.read(routerProvider).push('/chat/view');
                              }
                            },
                          ),
                        ),
                      );
                    },
                  ),
        ),
      ],
    );
  }
}
