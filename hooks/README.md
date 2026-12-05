# Optional local quality gate

Run python3 hooks/check.py from the installed project's root. It lints staged PHP files (including spaces in paths) without executing them. It does not install dependencies, run migrations, or access the network. A project may call it from an existing Git pre-commit hook after review; never overwrite existing hooks. Example shell hook: exec python3 hooks/check.py. The project CI remains authoritative.
