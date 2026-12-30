import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "plugins", "mason", "skills", "mason", "scripts"))
from check_tickets import MOST_A_WEEK as A_WEEK, building_cap, may_be_paid, new_cost  # noqa: E402

LEAST, KEPT_BACK, DAYS_IN_A_WEEK = 2, 1, 7
A_BUILD, A_TICKET, AN_HOUR = 4, 2, 10
RULE = "$%d a build and $%d for each ticket still open" % (A_BUILD, A_TICKET)
LONG = "Count a ticket you expect to take over 15 minutes at $%d an hour instead" % AN_HOUR
QUERY = ("query($owner: String!, $name: String!, $number: Int!) { repository(owner: $owner, name: $name) { "
         "issue(number: $number) { body author { login } lastEditedAt editor { login } } } }")


def source(gh, repo, number):
    """The blueprint's text with who wrote it and who edited it last, in one answer, or None where GitHub gives none."""
    owner, name = repo.split("/")
    try:
        answer = gh("graphql", "-f", "query=" + QUERY, "-f", "owner=" + owner, "-f", "name=" + name,
                    "-F", "number=%d" % number)
        return json.loads(answer)["data"]["repository"]["issue"]
    except (subprocess.CalledProcessError, ValueError, KeyError, TypeError):
        return None


def number(found):
    cap = building_cap(found["body"] or "")
    return cap if isinstance(cap, float) else None


def refusal(found, owner):
    """Why no lead may start on this blueprint, what he can do about it, and whether the bench label then starts it, or
    None where one may."""
    writer = found and (found["author"] or {}).get("login")
    editor = found and (found["editor"] or {}).get("login")
    if not writer or found["lastEditedAt"] and not editor:
        return ("GitHub could not say who wrote it and who edited it last",
                "Where the blueprint's text and its number are as you want them, leave them.", True)
    if writer != owner:
        return ("it was written from the account `%s`, not from yours" % writer,
                "File the blueprint again, its tickets with it, from your own account, with that line, or your own number, in it. "
                "Then mark the new one `mason-ready`, and close the old one", False)
    if editor and editor != owner:
        return ("it was last edited from the account `%s`, not from yours" % editor,
                "Read the blueprint through, then save it from your own account with that line, or your own number, in it.", True)
    if number(found) is None:
        said = building_cap(found["body"] or "")
        return ("it has no building cap that a build here can go by" + (": it says %s" % said if said else ""),
                "Put that line, or your own number, into the blueprint's text from your own account.", True)
    return None


def cost_refusal(found):
    """Why no lead may start on this blueprint for what he would newly have to pay, what can be done about it, and whether
    Mason's scheduled run does it without him; or None where one may."""
    cost = new_cost(found["body"] or "")
    if may_be_paid(cost):
        return None
    if cost is None:
        return ("it does not say whether it brings anything new to pay for",
                "Where it brings nothing, put the line `New cost: $0` into its text.", True)
    return ("it would bring something new to pay for: %s" % cost,
            "Have it planned again with free parts, or tell Mason yes or no to that cost.", False)


def size_refusal(cap):
    return ("its building cap of %s is over the $%d that the builds of one repository may use in a week" % (money(cap), A_WEEK),
            "Have it split into blueprints that each fit, or its cap set lower.", True)


def accepted_cost(found):
    """The new cost that he accepted for this blueprint, or None where it brings none."""
    cost = new_cost(found["body"] or "")
    return cost if cost != "$0" and may_be_paid(cost) else None


def over_the_week(cap, used):
    return round(used + cap, 2) > A_WEEK


def reached(cap, used):
    return round(cap - used, 2) < LEAST


def limit(cap, used):
    """What a lead may use, or 0 where too little is left to start one. A session can pass its limit by a little."""
    return 0 if reached(cap, used) else round(cap - used - KEPT_BACK, 2)


def money(dollars):
    return "$%d" % dollars if dollars == int(dollars) else "$%.2f" % dollars


def recommended(still_open, used=0):
    return round(used + A_BUILD + A_TICKET * still_open, 2)


def asked(remedy, still_open, used, last=""):
    """What he can do where a build needs a number from him: the number recommended, and the steps in their order."""
    return "I recommend the line `Building cap: $%.2f`: %s, with %d ticket%s open%s. %s. %s%s" % (
        recommended(still_open, used), RULE, still_open, "" if still_open == 1 else "s",
        ", added to the $%.2f already used" % used if used else "", LONG, remedy, last)


def unbench(bench, here, to):
    return " Then take `%s` off %s, last, to %s" % (bench, here, to)
