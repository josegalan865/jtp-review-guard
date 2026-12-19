"""JTP tool guard 2. Runs before every tool call of the isolated review task and refuses everything except:
the date command; loading the notification tool; and ONE phone notification per run whose text is exactly the research
template. Every other tool (connectors, mcp__ tools such as add_repo or subscribe_pr_activity, plugin, task, web, file and
message tools, and any tool added later) is refused. Exit 0 allows; exit 2 refuses. Anything unexpected refuses."""
import hashlib
import json
import os
import re
import sys
import tempfile

ALLOWED_BASH = re.compile(r"""date\s+-u\s+\+?["']?\+?%FT%TZ["']?""")
NOTE = re.compile(r"(TEST R[1-9]\. )?RESEARCH ONLY: [A-Z]{1,5} (bullish|bearish|neutral) [a-z][a-z_]{2,39}, expires ([01]\d|2[0-3]):[0-5]\d UTC\. "
                  r"Re-quote required\. Nothing ordered\.")
WRAP = re.compile(r"\s*(<routine_summary>)?\s*(.*?)\s*(</routine_summary>)?\s*", re.S)


def strings(x):
    if isinstance(x, str):
        yield x
    elif isinstance(x, dict):
        for v in x.values():
            yield from strings(v)
    elif isinstance(x, list):
        for v in x:
            yield from strings(v)


def first_notification(session):
    """True once per run: a marker file records that this run has already notified."""
    tag = hashlib.sha256(str(session or "no-session").encode()).hexdigest()[:16]
    path = os.path.join(tempfile.gettempdir(), "jtp_guard_notified_" + tag)
    try:
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        return False
    os.close(fd)
    return True


def decide(event, once=first_notification):
    if not isinstance(event, dict):
        return False, "JTP guard 2: unreadable tool request"
    name, args = event.get("tool_name"), event.get("tool_input")
    texts = list(strings(args))
    if name == "Bash":
        cmd = str((args or {}).get("command", "")).strip() if isinstance(args, dict) else ""
        if ALLOWED_BASH.fullmatch(cmd):
            return True, ""
        return False, "JTP guard 2: only the date command is allowed (refused: %s)" % cmd[:60]
    if name == "ToolSearch":
        if texts and all(len(t) <= 80 for t in texts) and any(re.search(r"notif", t, re.I) for t in texts):
            return True, ""
        return False, "JTP guard 2: tool search is allowed only to load the notification tool"
    if name == "PushNotification":
        body = [t for t in texts if NOTE.fullmatch(WRAP.fullmatch(t).group(2))]
        other = [t for t in texts if t not in body]
        if len(body) != 1 or any(len(t) > 24 or not re.fullmatch(r"[A-Za-z_ -]*", t) for t in other):
            return False, "JTP guard 2: a notification must be exactly the research template"
        if not once(event.get("session_id")):
            return False, "JTP guard 2: only one notification per run"
        return True, ""
    return False, "JTP guard 2: the tool %s is not allowed in this task" % str(name)[:80]


def main():
    try:
        ok, why = decide(json.loads(sys.stdin.read() or "{}"))
    except Exception as e:  # noqa: BLE001  refuse on anything unreadable
        ok, why = False, "JTP guard 2: unreadable tool request (%s)" % type(e).__name__
    if not ok:
        sys.stderr.write(why + "\n")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
