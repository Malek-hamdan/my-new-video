import 'package:flutter_test/flutter_test.dart';
import 'package:ledger/models.dart';
import 'package:ledger/reminders.dart';

void main() {
  final now = DateTime(2026, 11, 30, 14, 0); // Mon 30 Nov, 2:00 PM

  test('3 days before at 9:00 when there is time', () {
    expect(Reminders.reminderTime(DateTime(2026, 12, 10), now: now), DateTime(2026, 12, 7, 9));
  });

  test('already inside the 3 days: next 9:00', () {
    expect(Reminders.reminderTime(DateTime(2026, 12, 2), now: now), DateTime(2026, 12, 1, 9));
  });

  test('due tomorrow: next 9:00 is tomorrow, still on the due day', () {
    expect(Reminders.reminderTime(DateTime(2026, 12, 1), now: now), DateTime(2026, 12, 1, 9));
  });

  test('due today after 9:00 has passed: nothing left to send', () {
    expect(Reminders.reminderTime(DateTime(2026, 11, 30), now: now), isNull);
  });

  test('due today before 9:00: sends at 9:00 today', () {
    expect(Reminders.reminderTime(DateTime(2026, 11, 30), now: DateTime(2026, 11, 30, 7)), DateTime(2026, 11, 30, 9));
  });

  test('overdue: nothing', () {
    expect(Reminders.reminderTime(DateTime(2026, 11, 20), now: now), isNull);
  });

  final p = Payment(
    id: 'p1',
    date: DateTime(2026, 11, 20),
    category: 'Website',
    description: 'Domain renewal',
    amount: 11,
    amountUsd: 11,
    status: 'pending',
    due: DateTime(2027, 12, 1),
  );

  test('message greets the person and completes the sentence', () {
    expect(
      Reminders.bodyFor(p, 'dani smith'),
      "Good morning Dani, please don't forget to pay Domain renewal · \$11.00 · due Wed 1 Dec.",
    );
  });

  test('message without a name still reads well', () {
    expect(Reminders.bodyFor(p, ''), startsWith("Good morning, please don't forget"));
  });
}
