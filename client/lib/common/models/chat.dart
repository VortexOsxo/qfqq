class Chat {
  final int id;
  final String name;
  final List<int> userIds;

  const Chat({required this.id, required this.name, required this.userIds});

  Chat.fromJson(Map<String, dynamic> data)
    : id = data['id'] as int,
      name = data['chatName'] as String,
      userIds = (data['userIds'] as List<dynamic>).cast<int>();
}
