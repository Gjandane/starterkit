"""One private account per Effort, unit and scope. The caller holds the Effort lock."""
from decimal import Decimal, Inexact, localcontext
import json

import answers
import needs


def approved(home, issue, unit, scope):
    early, _ = answers.split_requests(issue)
    for key, path in answers.available(home, answers.records(home), early):
        item = early[key][0]
        # An Input may still point to a combined answer after its cap was replaced.
        if not item.startswith("**Approval with a cap**"):
            continue
        record = json.loads(path.read_text(encoding="utf-8"))
        answers.validate(record, item)
        cap = record["cap"]
        if (cap["unit"], cap["scope"]) == (unit, scope):
            return Decimal(str(cap["amount"]))


def balance(operations, limit):
    charged = sum(Decimal(row["charge"]) for row in operations.values() if "charge" in row)
    pending = {key: row for key, row in operations.items() if "charge" not in row}
    reserved = sum(Decimal(row["maximum"]) for row in pending.values())
    remaining = str(limit - charged - reserved) if limit is not None else None
    return dict(remaining=remaining, charged=str(charged), reserved=str(reserved), pending=pending)


def amount(data, name):
    value = data.get(name)
    if not isinstance(value, Decimal) or not value.is_finite() or value < 0:
        raise needs.Refused(f"Ask for a finite nonnegative {name} before proceeding.")
    return value


def apply(private, issue, attended, action, data, put):
    unit, scope = data.get("unit"), data.get("scope")
    limit = approved(private / "attended" if attended else private, issue, unit, scope)
    if limit is None and action != "settle":
        raise needs.Refused("Ask the user for an explicit ceiling, unit and scope for this Issue.")
    path = private / "spending.json"
    accounts = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    operations = accounts.setdefault(json.dumps([unit, scope]), {})
    with localcontext() as context:
        context.traps[Inexact] = True
        if action == "balance":
            return 0, balance(operations, limit)
        operation = data.get("operation")
        if not isinstance(operation, str) or not operation.strip():
            raise needs.Refused("Supply an operation ID.")
        owner = issue["path"].stem
        if action == "reserve":
            if operation in operations:
                raise needs.Refused("Already recorded. Check the service before retrying.")
            maximum = amount(data, "maximum")
            current = balance(operations, limit)
            if maximum > Decimal(current["remaining"]):
                return 3, dict(hold="Ask the user to raise the scoped ceiling before spending.", **current)
            operations[operation] = dict(issue=owner, attended=attended, maximum=str(maximum))
        else:
            # A receipt still counts if the request has since changed or gone away.
            row = operations.get(operation)
            if not row or row["issue"] != owner or row["attended"] != attended:
                raise needs.Refused("No such reservation for this builder and Issue.")
            charge = amount(data, "charge")
            if charge > Decimal(row["maximum"]) or "charge" in row and charge != Decimal(row["charge"]):
                raise needs.Refused("Check the service receipt against the reservation and any recorded charge.")
            row["charge"] = str(charge)
        result = balance(operations, limit)
        put(path, json.dumps(accounts).encode())
        return 0, dict(action=action, operation=operation, **result)
