"""Lets Claude drive the live FilmCraft app (bridge mode). Mac + Windows, standard library only.

  python filmcraft.py setup              one-time connect: token + register FilmCraft with Claude (all projects)
  python filmcraft.py token              create the private control token (once; never printed)
  python filmcraft.py write-mcp DIR      alternative to setup: write DIR/.mcp.json (this folder only)
  python filmcraft.py start              start FilmCraft with its local control server on
  python filmcraft.py cli inspect        run filmcraft-cli against the live app (any CLI args)
  python filmcraft.py mcp                MCP stdio entry for the live app (used by .mcp.json)

The token lives in a per-user file only the user can read. It is passed to FilmCraft through this
process's environment only: never printed, never on a command line, never in a project file.
Set FILMCRAFT_HOME to override the install folder (e.g. a non-standard Mac location).
"""
import argparse
import json
import os
import secrets
import shutil
import subprocess
import sys

IS_WIN = sys.platform == "win32"
PORT = int(os.environ.get("FILMCRAFT_PORT", "9886"))

if IS_WIN:
    HOME = os.environ.get("FILMCRAFT_HOME", r"C:\Program Files\ArtCraft\FilmCraft")
    APP, CLI = os.path.join(HOME, "filmcraft.exe"), os.path.join(HOME, "filmcraft-cli.exe")
    TOKEN_DIR = os.path.join(os.environ.get("LOCALAPPDATA", ""), "FilmCraft-agent")
else:  # Mac location not yet verified on a real Mac: adjust FILMCRAFT_HOME if it differs
    HOME = os.environ.get("FILMCRAFT_HOME", "/Applications/FilmCraft.app/Contents/MacOS")
    APP, CLI = os.path.join(HOME, "filmcraft"), os.path.join(HOME, "filmcraft-cli")
    TOKEN_DIR = os.path.expanduser("~/Library/Application Support/FilmCraft-agent")
TOKEN = os.path.join(TOKEN_DIR, "control-token")


def need(path, what):
    if not os.path.exists(path):
        sys.exit(f"{what} not found at {path}. Is FilmCraft installed? (set FILMCRAFT_HOME if elsewhere)")


def token_env():
    if not os.path.exists(TOKEN):
        sys.exit("No control token yet: run  python filmcraft.py token")
    env = dict(os.environ)
    with open(TOKEN, encoding="ascii") as f:
        env["FILMCRAFT_CONTROL_TOKEN"] = f.read().strip()
    return env


def cmd_token(_):
    os.makedirs(TOKEN_DIR, exist_ok=True)
    if not os.path.exists(TOKEN):
        with open(TOKEN, "w", encoding="ascii") as f:
            f.write(secrets.token_hex(32))
    if IS_WIN:
        user = os.environ.get("USERNAME", "")
        subprocess.run(["icacls", TOKEN, "/inheritance:r", "/grant:r", f"{user}:(R,W)"],
                       stdout=subprocess.DEVNULL, check=True)
    else:
        os.chmod(TOKEN, 0o600)
    with open(TOKEN, encoding="ascii") as f:
        print(f"token ready: {TOKEN} (length {len(f.read().strip())}, private to this user)")


def running():
    if IS_WIN:
        out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq filmcraft.exe"], capture_output=True, text=True).stdout
        return "filmcraft.exe" in out.lower()
    return subprocess.run(["pgrep", "-x", "filmcraft"], capture_output=True).returncode == 0


def cmd_start(_):
    need(APP, "FilmCraft app")
    if running():
        sys.exit("FilmCraft is already running. Save your work, close it, then run this again.")
    kw = {"creationflags": subprocess.DETACHED_PROCESS} if IS_WIN else {"start_new_session": True}
    subprocess.Popen([APP, "--control", str(PORT), "--empty"], env=token_env(),
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **kw)
    print(f"FilmCraft started with control on 127.0.0.1:{PORT}")


def cmd_cli(a):
    need(CLI, "filmcraft-cli")
    sys.exit(subprocess.run([CLI, "--bridge", f"127.0.0.1:{PORT}", *a.args], env=token_env()).returncode)


def cmd_mcp(_):
    need(CLI, "filmcraft-cli")
    sys.exit(subprocess.run([CLI, "mcp", "--bridge", f"127.0.0.1:{PORT}"], env=token_env()).returncode)


def cmd_setup(_):
    """Token + register both MCP servers at user scope. The bridge runs a stable copy of this script
    (next to the token), so it keeps working when the plugin folder changes on updates."""
    need(CLI, "filmcraft-cli")
    cmd_token(None)
    stable = os.path.join(TOKEN_DIR, "filmcraft.py")
    shutil.copyfile(os.path.abspath(__file__), stable)
    claude = shutil.which("claude") or shutil.which(os.path.expanduser("~/.local/bin/claude"))
    if not claude:
        sys.exit("Claude Code's command line isn't installed; use  write-mcp <folder>  instead.")
    for name, cmd in (("filmcraft", [CLI, "mcp"]), ("filmcraft-bridge", [sys.executable, stable, "mcp"])):
        subprocess.run([claude, "mcp", "remove", name, "--scope", "user"], capture_output=True)
        subprocess.run([claude, "mcp", "add", "--scope", "user", "--transport", "stdio", name, "--", *cmd], check=True)
    print("FilmCraft is connected for every project. Restart Claude to load it.")


def cmd_write_mcp(a):
    need(CLI, "filmcraft-cli")
    path = os.path.join(os.path.abspath(a.dir), ".mcp.json")
    cfg = {}
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            cfg = json.load(f)
    servers = cfg.setdefault("mcpServers", {})
    servers["filmcraft"] = {"type": "stdio", "command": CLI, "args": ["mcp"], "env": {}}
    servers["filmcraft-bridge"] = {"type": "stdio", "command": sys.executable,
                                   "args": [os.path.abspath(__file__), "mcp"], "env": {}}
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(cfg, f, indent=2)
    print(f"wrote {path}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("setup").set_defaults(fn=cmd_setup)
    sub.add_parser("token").set_defaults(fn=cmd_token)
    sub.add_parser("start").set_defaults(fn=cmd_start)
    sub.add_parser("mcp").set_defaults(fn=cmd_mcp)
    p = sub.add_parser("cli")
    p.add_argument("args", nargs=argparse.REMAINDER)
    p.set_defaults(fn=cmd_cli)
    p = sub.add_parser("write-mcp")
    p.add_argument("dir")
    p.set_defaults(fn=cmd_write_mcp)
    a = ap.parse_args()
    a.fn(a)
