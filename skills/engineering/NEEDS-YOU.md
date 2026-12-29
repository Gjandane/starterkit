# Needs you

`Needs you` is the one field that says what an Issue needs from the user. Every new Issue and Decision ticket carries it, whoever files it and whatever its Status, so a reader can tell three cases apart:

| The field | Means |
| --- | --- |
| lists needs | The user has these to give. |
| says `none` | Someone read the whole Issue and found no need. |
| is missing | Unknown. Nobody has checked this older Issue. |

A project's tracker doc can be older than this field. Write the field even when the template there lacks it.

## Find the needs

A **need** is something the work cannot finish without and only the user can supply. The steps every Issue goes through, such as filing, triage, review and Ship, are not needs.

Read the finished text: each acceptance criterion, each Constraint and each Verify step, or a Decision ticket's question. Done when each one has its needs listed or needs nothing. "Stop and ask at 8 paid runs" is a need, though it sits in the Constraints and no step mentions it.

| Kind | What the user does | When, unless the Issue says otherwise |
| --- | --- | --- |
| **Input** | Gives a fact, a file or a choice that the work cannot find or derive | Before the build |
| **Approval with a cap** | Allows spending or another reserved action, up to a limit | Before the build |
| **Verdict** | Judges or approves something the build made | Once that result exists |
| **Act only the user can perform** | Does what no agent can: sign in, tap a device, find readers | Once the state it needs exists, such as "once the build is on the phone" |

One Issue can hold several needs, also of one kind.

## Write the field

Write `**Needs you:** none`, or one list item per need, with a blank line on both sides of the list:

```markdown
**Where:** cli
**Needs you:**

- **Input**, after the draft is frozen: a recipe the draft has never seen. Independent judgment: no.
- **Approval with a cap**, before the build, only if a prompt changed: up to 8 paid comparison runs, shared by this Issue and 07. Independent judgment: no.
- **Verdict**, once both pages exist: which page is easier to follow. Independent judgment: yes.

**Constraints:** If a prompt changed, compare it in paid runs. Stop and ask at 8, counted together with 07.
```

Each item gives, in this order:

1. **Kind**, by its name in the table.
2. **When** the user can meet it.
3. **Condition**, copied from the Issue. Where the Issue writes none, the need is unconditional and the item has no "only if".
4. **What** to give or do, clear to someone who reads this line alone. A cap names its amount, its unit and its scope: the Issues, retries or period that share it. The amount is what the build will ask for, and only the user's reply approves it. Where the Issue gives no amount, ask for a maximum in that unit. For one reserved action, such as publishing a package, the cap is that action, once.
5. **Independent judgment**: `yes` when the Issue wants the user's own view, free of any recommendation ("without a hint", "before seeing our pick"). Then the item asks the question and leaves out the expected answer. Otherwise `no`.

End each Verify step that a need affects with a short pointer, such as `(needs you: say which page is easier)`, after any `Cases:` list and with nothing behind it. A cap from the Constraints gets its pointer on the step that spends. A need that no step reaches stays in the field alone.

## Place it

An Issue has one `Needs you` field, at its top:

- **Local tracker**: in the header, under `**Where:**`. Without that line, under `**Status:**`, or under `Model tier:` on a Decision ticket.
- **Real tracker**: in the opening lines of the body, under `**Scratch:**` and `**Spec:**`, above the first section.
- **An Issue or PR on a real tracker whose body someone else wrote**: at the top of its agent brief or, with no brief, in a comment of its own.

An edit that changes the criteria, Constraints or Verify steps updates the field with them, wherever it already sits. On an Issue without the field, write it only after reading the whole Issue. Otherwise leave it missing.
