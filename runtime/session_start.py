"""Claude SessionStart adapter; explicit opt-in via configure.session_hook."""
import json
from pathlib import Path
import sys
import memory
import layout, privacy

def main():
    # Installed location: <project>/.ai-toolkit/runtime/session_start.py.
    root=Path(__file__).resolve().parents[2]
    try:
        # No conversation log is read or written. No network request by this hook.
        if not layout.enabled(root,"memory"):
            return 0
        # SessionStart output can become model input even though the hook itself
        # makes no network request. Fail silently rather than emitting notes.
        if not privacy.check(root,"claude","")["passed"]:
            return 0
        data=memory.resume(root,budget=8000)
        if not privacy.check(root,"claude",data["context"])["passed"]:
            return 0
        print(json.dumps({"hookSpecificOutput":{"hookEventName":"SessionStart","additionalContext":data["context"]}},ensure_ascii=False))
        return 0
    except (ValueError,OSError) as exc:
        print("Toolkit context unavailable",file=sys.stderr)
        return 1

if __name__=="__main__":
    raise SystemExit(main())
