[nix.channel]
channel = "stable-22_11"

[languages.python]
language = "python3"

[[ports]]
localPort = 8000
externalPort = 80

[deployment]
run = ["sh", "-c", "cd backend && python -m uvicorn app.main:app --host 0.0.0.0 --port 8000"]

[env]
PYTHONPATH = "/home/runner/${REPL_SLUG}/backend"
