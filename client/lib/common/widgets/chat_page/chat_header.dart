import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:qfqq/common/providers/chats_provider.dart';
import 'package:qfqq/common/utils/platform.dart';
import 'package:qfqq/common/widgets/chat_page/chat_display_name.dart';
import 'package:qfqq/generated/l10n.dart';

class ChatHeader extends ConsumerWidget {
  const ChatHeader({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final loc = S.of(context);

    return SizedBox(
      height: 56,
      child: Padding(
        padding: EdgeInsets.symmetric(horizontal: isMobile ? 0 : 12),
        child: Row(
          children: [
            if (isMobile)
              IconButton(
                tooltip: loc.commonBack,
                onPressed: () => context.pop(),
                icon: const Icon(Icons.arrow_back),
              ),
            Expanded(
              child: ChatDisplayName(chat: ref.watch(selectedChatProvider)!),
            ),
            if (!isMobile)
              IconButton(
                tooltip: loc.chatCreateNew,
                onPressed:
                    ref.watch(chatUiProvider).showCreation
                        ? null
                        : () {
                          FocusScope.of(context).unfocus();
                          ref
                              .read(chatUiProvider.notifier)
                              .setShowCreation(true);
                        },
                icon: const Icon(Icons.add_comment_outlined),
              ),
          ],
        ),
      ),
    );
  }
}
