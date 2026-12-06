enum IdSelection {
  noId(-1),
  anyId(-2),
  unset(-3);

  final int value;

  const IdSelection(this.value);
}