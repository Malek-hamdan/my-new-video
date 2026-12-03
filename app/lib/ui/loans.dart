import 'package:flutter/services.dart';
import 'package:flutter_animate/flutter_animate.dart';
import 'package:material_ui/material_ui.dart';

import '../fmt.dart';
import '../models.dart';
import '../state.dart';
import '../theme.dart';
import 'forms.dart';
import 'widgets.dart';

/// Opens the right sheet for a capital entry: loans and repayments have
/// their own, everything else uses the normal form.
void openEntry(BuildContext context, CapitalEntry e) {
  final app = AppScope.read(context);
  if (e.isLoan) {
    showSheet(context, LoanSheet(loanId: e.id));
  } else if (e.isRepayment) {
    final loan = app.capital.where((x) => x.id == e.ref).firstOrNull;
    showSheet(context, RepaySheet(loanId: loan?.id ?? '', entry: e));
  } else {
    showSheet(context, CapitalForm(entry: e));
  }
}

String _dueText(CapitalEntry loan) {
  if (loan.due == null) return 'no deadline';
  final now = DateTime.now();
  final left = DateTime(loan.due!.year, loan.due!.month, loan.due!.day).difference(DateTime(now.year, now.month, now.day)).inDays;
  if (left < 0) return 'overdue ${-left}d';
  if (left == 0) return 'due today';
  if (left == 1) return 'due tomorrow';
  return 'due ${dayLabelPlain(loan.due!)}';
}

/// What you owe: one row per loan.
class DebtCard extends StatelessWidget {
  const DebtCard({super.key});
  @override
  Widget build(BuildContext context) {
    final app = AppScope.of(context);
    final loans = app.loans;
    final canEdit = app.role.canEditCapital;
    return Panel(
      padding: EdgeInsets.zero,
      child: Column(children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(16, 14, 16, 12),
          child: Row(children: [
            Expanded(
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                const Label('You still owe'),
                const SizedBox(height: 4),
                RollingMoney(app.debt, style: mono(28, color: app.debt > 0 ? C.down : C.up)),
              ]),
            ),
            if (app.debt <= 0) const Tag('All repaid', C.up),
          ]),
        ),
        for (final l in loans)
          Pressable(
            scale: .98,
            onTap: canEdit ? () => showSheet(context, LoanSheet(loanId: l.id)) : null,
            child: Builder(builder: (context) {
              final owed = loanOwed(l, app.capital);
              final overdue = owed > 0 && l.due != null && DateTime.now().isAfter(DateTime(l.due!.year, l.due!.month, l.due!.day + 1));
              return Container(
                padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
                decoration: const BoxDecoration(border: Border(top: BorderSide(color: C.line))),
                child: Row(children: [
                  Expanded(
                    child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                      Text(l.label.isEmpty ? 'Loan' : l.label, style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 13.5)),
                      const SizedBox(height: 3),
                      Text(
                        owed <= 0 ? 'Repaid in full · ${money0(l.amount)}' : '${money0(l.amount)} borrowed · ${_dueText(l)}',
                        style: subStyle.copyWith(fontSize: 11.5, color: overdue ? C.down : C.mute),
                      ),
                    ]),
                  ),
                  Text(owed <= 0 ? '✓' : money0(owed), style: mono(15, color: owed <= 0 ? C.up : C.down)),
                ]),
              );
            }),
          ),
      ]),
    );
  }
}

class LoanSheet extends StatelessWidget {
  const LoanSheet({super.key, required this.loanId});
  final String loanId;

  @override
  Widget build(BuildContext context) {
    final app = AppScope.of(context);
    final loan = app.capital.where((x) => x.id == loanId).firstOrNull;
    if (loan == null) {
      return const SizedBox(height: 120, child: Center(child: Text('This loan was removed.', style: subStyle)));
    }
    final owed = loanOwed(loan, app.capital);
    final repaid = loan.amount - owed;
    final repayments = app.capital.where((x) => x.isRepayment && x.ref == loan.id).toList();
    return SheetFrame(
      title: loan.label.isEmpty ? 'Loan' : 'Loan · ${loan.label}',
      items: [
        Row(children: [
          Expanded(child: _Fig('Borrowed', money0(loan.amount), C.fg)),
          const SizedBox(width: 10),
          Expanded(child: _Fig('Repaid', money0(repaid), C.up)),
          const SizedBox(width: 10),
          Expanded(child: _Fig('Still owed', money0(owed), owed > 0 ? C.down : C.up)),
        ]),
        Text('Borrowed ${dateLabel(loan.date)} · ${_dueText(loan)}', style: subStyle),
        if (repayments.isNotEmpty) ...[
          const Label('Repayments'),
          Panel(
            padding: EdgeInsets.zero,
            child: Column(children: [
              for (final r in repayments)
                Pressable(
                  scale: .98,
                  onTap: () {
                    Navigator.pop(context);
                    showSheet(context, RepaySheet(loanId: loan.id, entry: r));
                  },
                  child: Container(
                    padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
                    decoration: const BoxDecoration(border: Border(bottom: BorderSide(color: C.line))),
                    child: Row(children: [
                      Expanded(child: Text(dateLabel(r.date), style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 13))),
                      Text('−${money0(r.amount)}', style: mono(13.5, color: C.down)),
                    ]),
                  ),
                ),
            ]),
          ),
        ],
        const Text('Repaying a loan is not an expense, so it never lowers your profit. If you also paid interest or fees, record them as a payment.',
            style: subStyle),
      ],
      actions: [
        if (owed > 0)
          ActionButton(
            label: 'Record repayment',
            icon: Icons.north_east_rounded,
            onPressed: () async {
              Navigator.pop(context);
              showSheet(context, RepaySheet(loanId: loan.id));
            },
          ),
        ActionButton(
          label: 'Edit loan',
          icon: Icons.edit_rounded,
          filled: false,
          onPressed: () async {
            Navigator.pop(context);
            showSheet(context, CapitalForm(entry: loan));
          },
        ),
      ],
    );
  }
}

class _Fig extends StatelessWidget {
  const _Fig(this.label, this.value, this.color);
  final String label, value;
  final Color color;
  @override
  Widget build(BuildContext context) => Panel(
        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 10),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Text(label.toUpperCase(), maxLines: 1, overflow: TextOverflow.ellipsis, style: labelStyle.copyWith(fontSize: 9)),
          const SizedBox(height: 4),
          Text(value, style: mono(18, color: color)),
        ]),
      );
}

/// Record money given back on a loan (or fix / remove one you recorded).
class RepaySheet extends StatefulWidget {
  const RepaySheet({super.key, required this.loanId, this.entry});
  final String loanId;
  final CapitalEntry? entry;
  @override
  State<RepaySheet> createState() => _RepaySheetState();
}

class _RepaySheetState extends State<RepaySheet> {
  late DateTime date = widget.entry?.date ?? DateTime.now();
  late final amount = TextEditingController(text: widget.entry == null ? '' : _num(widget.entry!.amount));
  bool tried = false;
  bool _filled = false;

  static String _num(double v) => v == v.roundToDouble() ? v.toStringAsFixed(0) : v.toStringAsFixed(2);

  @override
  Widget build(BuildContext context) {
    final app = AppScope.of(context);
    final loan = app.capital.where((x) => x.id == widget.loanId).firstOrNull;
    final editing = widget.entry != null;
    // Start from what is still owed, so a full repayment is one tap.
    if (!_filled && !editing && loan != null) {
      final owed = loanOwed(loan, app.capital);
      amount.text = owed > 0 ? _num(owed) : '';
      _filled = true;
    }
    final a = parseNum(amount.text);
    return SheetFrame(
      title: editing ? 'Edit repayment' : 'Record repayment',
      items: [
        if (loan != null) Text('${loan.label.isEmpty ? 'Loan' : loan.label} · ${money0(loanOwed(loan, app.capital))} still owed', style: subStyle),
        Field('Amount repaid (USD)', Input(controller: amount, number: true, hint: '0', prefix: r'$ ', onChanged: (_) => setState(() {}))),
        DateTimeRow(value: date, onChanged: (d) => setState(() => date = d)),
        if (tried && a <= 0) const Text('Enter an amount to save.', style: TextStyle(color: C.down, fontSize: 12)).animate().shakeX(hz: 5, amount: 3),
      ],
      actions: [
        ActionButton(
          label: editing ? 'Save changes' : 'Save repayment',
          icon: Icons.check_rounded,
          onPressed: () async {
            if (a <= 0) {
              setState(() => tried = true);
              HapticFeedback.heavyImpact();
              return;
            }
            final e = CapitalEntry(
              id: widget.entry?.id ?? '',
              kind: 'repayment',
              ref: widget.loanId,
              date: date,
              amount: a,
              label: loan?.label ?? widget.entry?.label ?? '',
              by: widget.entry?.by ?? app.myId,
              byName: widget.entry?.byName ?? app.myName,
            );
            // Work out what stays owed before saving, from the numbers on screen now.
            final left = loan == null ? 0.0 : loanOwed(loan, app.capital) + (editing ? widget.entry!.amount : 0) - a;
            await guard(context, () => app.backend.saveCapital(e));
            if (context.mounted) {
              Navigator.pop(context);
              toast(context, left <= 0.005 ? 'Loan fully repaid ✓' : 'Repaid ${money0(a)} · ${money0(left)} still owed');
            }
          },
        ),
        if (editing)
          DeleteButton(onConfirm: () async {
            await guard(context, () => app.backend.deleteCapital(widget.entry!.id));
            if (context.mounted) {
              Navigator.pop(context);
              toast(context, 'Repayment deleted', icon: Icons.delete_rounded, color: C.down);
            }
          }),
      ],
    );
  }
}
