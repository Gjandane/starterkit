## Focus

Now: arrivals

## Picked

Pending trial: [Text the late pair](#door): do guests answer a text at the door? [demo](./prototype-text.html)

Active group: Seat a party

### Seat a party
- Picks: [Check in party members](#door)
- Evidence: Walkthrough step 1, Observed
- Example: [Check in party members](#door)
- Interview effort: [door](./)
- Dependencies: none
- Open questions: none

### Reconcile attendance
- Picks: [Attendance summary (approach open)](#reports)
- Evidence: Walkthrough step 2, Predicted
- Example: Walkthrough step 2
- Interview effort: [attendance](../attendance/)
- Dependencies: none
- Open questions: Who receives the summary?

## Walkthrough

1. The host searches for the booking (`door.js:40`).
2. The manager counts arrivals by hand (`report.js:12`).

## Door

- [interviewed] Check in party members: seat guests as they arrive. Trial: skipped
- [raw] Text the late pair: tell them where to go. Trial: pending. Prototype: [demo](./prototype-text.html)
- [picked] Show the wait: guests see how long a table takes. Trial: skipped

## Reports

- [picked] Attendance summary: who came, by hour. Approach: open
- [rejected] Export to paper: nobody reads it. Rejected: too slow
