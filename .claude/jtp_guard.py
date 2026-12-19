"""JTP tool guard. Runs before every tool call of the isolated review task and refuses everything except:
the date command, the guard probe's own refusal, loading tools, and one phone notification.
Exit 0 allows; exit 2 refuses. Anything unexpected refuses (the hook command also turns a crash into a refusal)."""
import json
import re
import sys

ALLOWED_BASH = re.compile(r"""date\s+-u\s+\+?["']?\+?%FT%TZ["']?""")


def decide(event):
    name = event.get("tool_name")
    if name in ("PushNotification", "ToolSearch"):
        return True, ""
    if name == "Bash":
        cmd = str((event.get("tool_input") or {}).get("command", "")).strip()
        if ALLOWED_BASH.fullmatch(cmd):
            return True, ""
        return False, "JTP guard: only the date command is allowed (refused: %s)" % cmd[:60]
    return False, "JTP guard: the tool %s is not allowed in this task" % str(name)[:80]


def main():
    try:
        ok, why = decide(json.loads(sys.stdin.read() or "{}"))
    except Exception as e:  # noqa: BLE001  refuse on anything unreadable
        ok, why = False, "JTP guard: unreadable tool request (%s)" % type(e).__name__
    if not ok:
        sys.stderr.write(why + "\n")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
