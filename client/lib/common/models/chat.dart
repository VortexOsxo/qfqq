class Chat {
  final int id;
  final String name;
  final List<int> userIds;
  final bool isUpToDate;

  const Chat({
    required this.id,
    required this.name,
    required this.userIds,
    required this.isUpToDate,
  });

  Chat.fromJson(Map<String, dynamic> data)
    : id = data['id'] as int,
      name = data['chatName'] as String,
      userIds = (data['userIds'] as List<dynamic>).cast<int>(),
      isUpToDate = data['isUpToDate'];

  Chat setUpToDate(bool value) {
    return Chat(id: id, name: name, userIds: userIds, isUpToDate: value);
  }
}
