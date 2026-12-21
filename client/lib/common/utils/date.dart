bool isDateBeforeToday(DateTime? date) {
  if (date == null) return false;

  final localDate = date.toLocal();
  final today = DateTime.now();
  return DateTime(
    localDate.year,
    localDate.month,
    localDate.day,
  ).isBefore(DateTime(today.year, today.month, today.day));
}

DateTime minDate(DateTime a, DateTime b) {
  return a.isBefore(b) ? a : b;
}

int compareDates(DateTime? a, DateTime? b, {required bool descending}) {
  if (a == null) return b == null ? 0 : 1;
  if (b == null) return -1;
  return descending ? b.compareTo(a) : a.compareTo(b);
}

DateTime parseDate(dynamic data, String key) => DateTime.parse(data[key]).toLocal();

DateTime? parseNullableDate(dynamic data, String key) {
  return data[key] != null ? DateTime.parse(data[key]).toLocal() : null;
}