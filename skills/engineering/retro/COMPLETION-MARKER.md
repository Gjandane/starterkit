# Retro completion marker

Review and delivery owns `.scratch/<effort>/retro-done.md`. Use the effort's own tickets, read through its configured tracker.

## Covered tickets

A Decision ticket carries a local `Type:` line or a tracker label for its Wayfinder ticket type. Other tickets are build tickets. A ticket is done when its local Status is `resolved` or `done`, or its tracker issue is closed.

The marker covers every build ticket in the effort. When there are no build tickets, it covers every Decision ticket.

## When to write

- **Shipped.** If Ship removed the effort folder, leave it deleted.
- **Build tickets.** Write the marker after the last build ticket is done. Any open build ticket, including one a builder stopped, leaves the effort mid-build.
- **Decision-only.** With no build tickets, write the marker only when at least one Decision ticket exists and both skip sources establish that the Decision tickets delivered the work:
  - The effort's `interview-log.md` has `Status: done` and a settled `D<n>` recording the user's choice to skip writing a spec and creating build tickets.
  - The effort's `map.md` (the `wayfinder:map` issue on a tracker) credits the Decision tickets with the deliverable in Destination or Notes, has no open item under Not yet specified, and every Decision ticket is done.

Otherwise leave any existing marker untouched. An effort awaiting its first build ticket has no completed build to review.

## When it counts

A marker is current when at least one covered ticket exists, all are done and the marker file's modification time is strictly later than each ticket's last change. Use the local ticket file's modification time or the tracker issue's last-updated time. Reopening a covered ticket makes the marker stale through the rebuild. Only a review finished after the last change can renew it.

Losing a skip source withdraws the decision-only skips. A completed review still counts while its marker is current. The interview log and map establish the skips, and the covered tickets establish freshness.
