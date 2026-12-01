import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:http/http.dart' as http;
import 'package:qfqq/common/services/auth_service.dart';
import 'package:qfqq/generated/l10n.dart';

class AccountDeletionDialog extends ConsumerStatefulWidget {
  final String email;

  const AccountDeletionDialog({super.key, required this.email});

  @override
  ConsumerState<AccountDeletionDialog> createState() =>
      _AccountDeletionDialogState();
}

class _AccountDeletionDialogState extends ConsumerState<AccountDeletionDialog> {
  final _passwordController = TextEditingController();
  String? _errorMessage;
  var _isDeleting = false;

  @override
  void dispose() {
    _passwordController.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    if (_isDeleting || _passwordController.text.isEmpty) return;
    setState(() => _isDeleting = true);

    try {
      final result = await ref
          .read(authStateProvider.notifier)
          .deleteAccount(widget.email, _passwordController.text);
      if (!mounted) return;

      switch (result) {
        case AccountDeletionResult.deleted:
          Navigator.of(context).pop(true);
          return;
        case AccountDeletionResult.invalidCredentials:
          _showError(S.of(context).profilePageDeleteAccountInvalidCredentials);
          return;
        case AccountDeletionResult.failed:
          _showError(S.of(context).profilePageDeleteAccountFailed);
          return;
      }
    } on http.ClientException {
      if (mounted) _showError(S.of(context).commonNetworkConnectionError);
    }
  }

  void _showError(String message) {
    setState(() {
      _errorMessage = message;
      _isDeleting = false;
    });
  }

  @override
  Widget build(BuildContext context) {
    final loc = S.of(context);

    return AlertDialog(
      scrollable: true,
      title: Text(loc.profilePageDeleteAccountTitle),
      content: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(loc.profilePageDeleteAccountMessage),
          const SizedBox(height: 16),
          TextField(
            controller: _passwordController,
            autofocus: true,
            obscureText: true,
            enabled: !_isDeleting,
            decoration: InputDecoration(
              labelText: loc.profilePageDeleteAccountPassword,
            ),
            onChanged: (_) => setState(() {}),
            onSubmitted: (_) => _submit(),
          ),
          if (_errorMessage != null) ...[
            const SizedBox(height: 12),
            Text(
              _errorMessage!,
              style: TextStyle(color: Theme.of(context).colorScheme.error),
            ),
          ],
        ],
      ),
      actions: [
        TextButton(
          onPressed:
              _isDeleting ? null : () => Navigator.of(context).pop(false),
          child: Text(loc.commonCancel),
        ),
        FilledButton(
          onPressed:
              _isDeleting || _passwordController.text.isEmpty ? null : _submit,
          style: FilledButton.styleFrom(
            backgroundColor: Theme.of(context).colorScheme.error,
          ),
          child:
              _isDeleting
                  ? const SizedBox(
                    width: 18,
                    height: 18,
                    child: CircularProgressIndicator(strokeWidth: 2),
                  )
                  : Text(loc.profilePageDeleteAccount),
        ),
      ],
    );
  }
}
