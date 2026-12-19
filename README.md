# JTP tool guard

This repository holds only a safety guard for the isolated JTP review task. It contains no trading code, keys or data.
Before every tool call, `.claude/jtp_guard.py` refuses everything except the date command, tool loading and one phone notification.
