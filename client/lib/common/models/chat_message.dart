class ChatMessage {
  final int id;
  final int senderId;
  final String content;
  final DateTime sentAt;

  const ChatMessage({
    required this.id,
    required this.senderId,
    required this.content,
    required this.sentAt,
  });

  factory ChatMessage.fromJson(Map<String, dynamic> json) {
    return ChatMessage(
      id: json['id'] as int,
      senderId: json['senderId'] as int,
      content: json['content'] as String,
      sentAt: DateTime.parse(json['sentAt'] as String),
    );
  }
}

class LastMessageSeen {
  final int messageId;
  final DateTime sentAt;

  const LastMessageSeen({required this.messageId, required this.sentAt});

  factory LastMessageSeen.fromJson(Map<String, dynamic> json) {
    return LastMessageSeen(
      messageId: json['messageId'] as int,
      sentAt: DateTime.parse(json['sentAt'] as String),
    );
  }
}