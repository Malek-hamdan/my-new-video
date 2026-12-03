import 'package:flutter/foundation.dart' show kIsWeb;
import 'package:flutter_local_notifications/flutter_local_notifications.dart';
import 'package:timezone/data/latest.dart' as tzdata;
import 'package:timezone/timezone.dart' as tz;

import 'fmt.dart';
import 'models.dart';

/// Reminds you of payments that are not paid yet, [daysBefore] days before
/// their due date. Reminders live on each phone: every phone that can see
/// payments plans its own from the shared list, so they all stay in step.
class Reminders {
  Reminders._();
  static final instance = Reminders._();

  static const daysBefore = 3;

  /// Reminders go off at this hour (phone's local time).
  static const hour = 9;

  final _plugin = FlutterLocalNotificationsPlugin();
  bool _ready = false;

  Future<void> _init() async {
    if (_ready || kIsWeb) return;
    tzdata.initializeTimeZones();
    await _plugin.initialize(
      settings: const InitializationSettings(android: AndroidInitializationSettings('ic_stat_notify')),
    );
    // Replace the first version of the channel so the pop-up style applies.
    await _plugin
        .resolvePlatformSpecificImplementation<AndroidFlutterLocalNotificationsPlugin>()
        ?.deleteNotificationChannel(channelId: 'payment_reminders');
    _ready = true;
  }

  /// Asks Android for permission to show notifications (Android 13 and up).
  /// Returns whether notifications are allowed.
  Future<bool> requestPermission() async {
    if (kIsWeb) return false;
    try {
      await _init();
      final android = _plugin.resolvePlatformSpecificImplementation<AndroidFlutterLocalNotificationsPlugin>();
      if (android == null) return false;
      return await android.requestNotificationsPermission() ?? false;
    } catch (_) {
      return false;
    }
  }

  /// When the reminder for a payment due on [due] should appear, or null if
  /// that moment can't be used any more.
  ///
  /// Normally 9:00 on the day [daysBefore] days earlier. If that has already
  /// passed but the payment is still ahead, the next 9:00 is used instead.
  static DateTime? reminderTime(DateTime due, {DateTime? now}) {
    now ??= DateTime.now();
    final dueDay = DateTime(due.year, due.month, due.day);
    var at = DateTime(dueDay.year, dueDay.month, dueDay.day - daysBefore, hour);
    if (at.isAfter(now)) return at;
    // Too late for the 3-day mark: remind at the next 9:00, if that is
    // still on or before the due day.
    var next = DateTime(now.year, now.month, now.day, hour);
    if (!next.isAfter(now)) next = next.add(const Duration(days: 1));
    next = DateTime(next.year, next.month, next.day, hour);
    final dueDayEnd = DateTime(dueDay.year, dueDay.month, dueDay.day, 23, 59);
    return next.isAfter(dueDayEnd) ? null : next;
  }

  static int _idOf(Payment p) => p.id.hashCode & 0x7fffffff;

  /// "dani smith" -> "Dani". Empty when there is no name.
  static String firstName(String full) {
    final words = full.trim().split(RegExp(r'\s+'));
    final w = words.isEmpty ? '' : words.first;
    return w.isEmpty ? '' : w[0].toUpperCase() + w.substring(1);
  }

  /// Text for a loan that has to be paid back.
  static String loanBodyFor(CapitalEntry loan, double owed, String name) {
    final first = firstName(name);
    final hello = first.isEmpty ? 'Good morning' : 'Good morning $first';
    final who = loan.label.isEmpty ? 'the loan' : loan.label;
    return "$hello, please don't forget to repay $who · ${money(owed)} · due ${dayLabelPlain(loan.due!)}.";
  }

  /// The text under the title: greets the person and says what to pay.
  static String bodyFor(Payment p, String name) {
    final first = firstName(name);
    final hello = first.isEmpty ? 'Good morning' : 'Good morning $first';
    return "$hello, please don't forget to pay ${p.description} · ${money(p.amountUsd)} · due ${dayLabelPlain(p.due!)}.";
  }

  /// Replaces all planned reminders with the ones for [payments] and [capital].
  /// Pending payments with a due date, and loans still owed with a due date,
  /// each get one.
  Future<void> sync(List<Payment> payments, {List<CapitalEntry> capital = const [], String name = ''}) async {
    if (kIsWeb) return;
    try {
      await _init();
      await _plugin.cancelAll();
      final now = DateTime.now();

      final todo = <({int id, DateTime due, String kind, String body})>[];
      for (final p in payments) {
        if (p.paid || p.due == null || p.id.isEmpty) continue;
        todo.add((id: _idOf(p), due: p.due!, kind: 'Payment', body: bodyFor(p, name)));
      }
      for (final l in capital.where((e) => e.isLoan && e.due != null && e.id.isNotEmpty)) {
        final owed = loanOwed(l, capital);
        if (owed <= 0) continue;
        todo.add((id: 'loan:${l.id}'.hashCode & 0x7fffffff, due: l.due!, kind: 'Loan', body: loanBodyFor(l, owed, name)));
      }

      for (final t in todo) {
        final at = reminderTime(t.due, now: now);
        if (at == null) continue;
        final days = DateTime(t.due.year, t.due.month, t.due.day).difference(DateTime(at.year, at.month, at.day)).inDays;
        final when = days <= 0 ? 'today' : (days == 1 ? 'tomorrow' : 'in $days days');
        await _plugin.zonedSchedule(
          id: t.id,
          title: '${t.kind} due $when',
          body: t.body,
          // The instant is what matters, so UTC is a safe place to express it.
          scheduledDate: tz.TZDateTime.from(at, tz.UTC),
          notificationDetails: NotificationDetails(
            android: AndroidNotificationDetails(
              'payment_reminders_v2',
              'Payment reminders',
              channelDescription: 'Reminds you of payments that are coming due',
              // Max importance + high priority make it drop down from the top
              // of the screen like a call or a message.
              importance: Importance.max,
              priority: Priority.high,
              category: AndroidNotificationCategory.reminder,
              playSound: true,
              enableVibration: true,
              // Show the whole sentence when the notification is opened up.
              styleInformation: BigTextStyleInformation(t.body),
            ),
          ),
          // Roughly on time is enough and needs no special permission.
          androidScheduleMode: AndroidScheduleMode.inexactAllowWhileIdle,
        );
      }
    } catch (_) {
      // Reminders are a convenience: never let them break the app.
    }
  }

  Future<void> cancelAll() async {
    if (kIsWeb || !_ready) return;
    try {
      await _plugin.cancelAll();
    } catch (_) {}
  }
}
