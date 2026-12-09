"""The managed tool home: where yt-dlp, ffmpeg and Whisper live, and how to find them.

Layout of the tool home (default ~/.yt2agent, override with YT2AGENT_HOME):

    venv/         a private Python environment (yt-dlp, the Whisper backend, optional extras)
    bin/          bundled binaries (ffmpeg when the system has none, uv when setup fetched it)
    models/       the Whisper speech model, downloaded the first time a video has no captions
    python/       the Python that uv fetched for the environment, when it had to
    config.json   what setup chose (Whisper backend and model, impersonation support)

Nothing here needs an API key, and nothing is installed system-wide.
"""
from __future__ import annotations

import json
import os
import platform
import shutil
import subprocess
import sys
import time
from pathlib import Path

from . import __version__

WINDOWS = os.name == "nt"
UV_INSTALL = "curl -LsSf https://astral.sh/uv/install.sh | sh"   # what a user would run by hand
VENV_PYTHON = "3.12"
DEFAULT_MODELS = {
    "mlx": "mlx-community/whisper-large-v3-turbo",
    "faster": "small",
}
EARSHOT_SPEC = "earshot @ git+https://github.com/Leonxlnx/earshot@v1.0.0"


HOME_MARKER = ".yt2agent-home"


def model_for(backend: str, wanted: str | None = None) -> str:
    """The model name to hand a backend. The two backends name models differently: mlx takes a
    Hugging Face repo (mlx-community/...), faster-whisper takes its own short names (small,
    medium, large-v3). A name saved for one is never passed to the other."""
    name = (wanted or "").strip()
    if not name:
        return DEFAULT_MODELS[backend]
    if backend == "faster" and name.startswith("mlx-community/"):
        return DEFAULT_MODELS["faster"]
    if backend == "mlx" and "/" not in name:
        raise ToolError(f"on Apple Silicon the model is a Hugging Face repo name, for example "
                        f"{DEFAULT_MODELS['mlx']}. Got: {name}")
    return name


class ToolError(Exception):
    """A problem the user can fix. The message says how."""


def home() -> Path:
    return Path(os.environ.get("YT2AGENT_HOME") or "~/.yt2agent").expanduser()


def venv_dir() -> Path:
    return home() / "venv"


def venv_bin(name: str) -> Path:
    sub = "Scripts" if WINDOWS else "bin"
    exe = name + (".exe" if WINDOWS else "")
    return venv_dir() / sub / exe


def venv_python() -> Path:
    return venv_bin("python")


def managed_bin(name: str) -> Path:
    return home() / "bin" / (name + (".exe" if WINDOWS else ""))


def load_config() -> dict:
    try:
        return json.loads((home() / "config.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def save_config(cfg: dict) -> None:
    home().mkdir(parents=True, exist_ok=True)
    (home() / "config.json").write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")


def find_tool(name: str) -> str | None:
    """Locate a tool. An env override wins, then the managed copy for yt-dlp
    (kept fresh, because YouTube breaks old versions), then the system PATH,
    then the managed copy for everything else."""
    override = os.environ.get("YT2AGENT_" + name.upper().replace("-", "_"))
    if override:
        return override if Path(override).exists() else shutil.which(override)
    managed = [venv_bin(name), managed_bin(name)]
    system = shutil.which(name)
    order = managed + [system] if name == "yt-dlp" else [system] + managed
    for cand in order:
        if cand and Path(str(cand)).exists():
            return str(cand)
    return None


def run(cmd: list[str], timeout: int | None = None, env: dict | None = None,
        cwd: str | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, env=env, cwd=cwd,
                          stdin=subprocess.DEVNULL, errors="replace")


def tool_env() -> dict:
    """Environment for child tools: the managed bin folders go first on PATH so
    a bundled ffmpeg or deno is found by yt-dlp and Whisper."""
    env = dict(os.environ)
    extra = [str(home() / "bin"), str(venv_bin("x").parent)]
    env["PATH"] = os.pathsep.join(extra + [env.get("PATH", "")])
    # The speech model is over a gigabyte. It goes in the tool home, not in a cache folder
    # elsewhere, so removing the tool home removes it.
    env["HF_HOME"] = str(home() / "models")
    # The small caches yt-dlp and deno keep go there too, for the same reason.
    env["XDG_CACHE_HOME"] = str(home() / "cache")
    env["DENO_DIR"] = str(home() / "cache" / "deno")
    return env


def uv_env() -> dict:
    """Environment for uv: the Python it fetches stays in the tool home too, and it keeps no
    download cache, which would otherwise sit somewhere else at more than a gigabyte."""
    env = tool_env()
    env["UV_PYTHON_INSTALL_DIR"] = str(home() / "python")
    env["UV_NO_CACHE"] = "1"
    env["PIP_NO_CACHE_DIR"] = "1"   # for the fallback without uv
    return env


def js_runtime() -> tuple[str, str] | None:
    """yt-dlp needs a JavaScript runtime for YouTube. Returns (kind, path)."""
    for kind in ("deno", "node", "bun"):
        path = find_tool(kind)
        if path:
            return kind, path
    return None


def impersonation_ok(ytdlp: str) -> bool:
    """yt-dlp lists every target it knows, and marks the ones it cannot use "(unavailable)",
    for example when curl_cffi is not installed. Only a usable Chrome target counts."""
    try:
        r = run([ytdlp, "--list-impersonate-targets"], timeout=60, env=tool_env())
    except (OSError, subprocess.TimeoutExpired):
        return False
    return r.returncode == 0 and any("chrome" in line and "curl_cffi" in line and "unavailable" not in line
                                     for line in r.stdout.lower().splitlines())


def ytdlp_base() -> list[str]:
    """The yt-dlp command prefix every call shares."""
    ytdlp = find_tool("yt-dlp")
    if not ytdlp:
        raise ToolError("yt-dlp is not installed. Run: yt2agent setup")
    cfg = load_config()
    cmd = [ytdlp, "--no-update", "--no-color", "--ignore-config"]
    imp = cfg.get("impersonate")
    # A saved "yes" is checked again once per version: 1.0.0 could save one that was wrong,
    # and then every download failed. A "no" set by hand is left alone.
    if imp is None or (imp and cfg.get("impersonate_checked") != __version__):
        imp = impersonation_ok(ytdlp)
        if cfg:
            cfg.update(impersonate=imp, impersonate_checked=__version__)
            save_config(cfg)
    if imp:
        cmd += ["--impersonate", "chrome"]
    js = js_runtime()
    if js and js[0] != "deno":
        cmd += ["--js-runtimes", js[0]]
    ffmpeg = find_tool("ffmpeg")
    if ffmpeg and not shutil.which("ffmpeg"):
        cmd += ["--ffmpeg-location", ffmpeg]
    browser = os.environ.get("YT2AGENT_COOKIES_FROM_BROWSER")
    cookies = os.environ.get("YT2AGENT_COOKIES")
    if browser:
        cmd += ["--cookies-from-browser", browser]
    elif cookies:
        cmd += ["--cookies", cookies]
    return cmd


def need_ffmpeg() -> str:
    ffmpeg = find_tool("ffmpeg")
    if not ffmpeg:
        raise ToolError("ffmpeg is not installed. Run: yt2agent setup")
    return ffmpeg


# ---------------------------------------------------------------- setup


def _say(msg: str) -> None:
    print(msg, flush=True)


def _find_uv() -> str | None:
    found = shutil.which("uv")
    if found:
        return found
    for p in (Path("~/.local/bin/uv").expanduser(), Path("~/.cargo/bin/uv").expanduser(), managed_bin("uv")):
        if p.exists():
            return str(p)
    return None


def _bootstrap_uv() -> str | None:
    """Fetch uv into the tool home. Installed this way it touches nothing else: no shell
    profile is edited and nothing lands in the user's own bin folder."""
    env = dict(os.environ, UV_UNMANAGED_INSTALL=str(home() / "bin"), UV_NO_MODIFY_PATH="1")
    code = subprocess.call(["sh", "-c", "curl -LsSf https://astral.sh/uv/install.sh | sh"], env=env,
                           stdin=subprocess.DEVNULL)
    return _find_uv() if code == 0 else None


def _is_tool_home(root: Path) -> bool:
    """A folder made by a version from before the marker file: it holds our own config and
    environment, or the installer's download of this repo (`install.sh --no-setup`)."""
    try:
        skill = (root / "src" / "skills" / "youtube-to-agent" / "SKILL.md").read_text(encoding="utf-8", errors="replace")
        if "\nname: youtube-to-agent\n" in skill[:400]:
            return True
    except OSError:
        pass
    try:
        cfg = json.loads((root / "config.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return isinstance(cfg, dict) and "whisper_backend" in cfg and (root / "venv" / "pyvenv.cfg").is_file()


def _stream(cmd: list[str], env: dict | None = None) -> int:
    """Run a long install step and let its output through."""
    _say("  $ " + " ".join(cmd))
    return subprocess.call(cmd, env=env, stdin=subprocess.DEVNULL)


def _pip(uv: str | None, packages: list[str], extra: list[str] | None = None) -> bool:
    extra = extra or []
    if uv:
        cmd = [uv, "pip", "install", "--python", str(venv_python())] + extra + packages
    else:
        cmd = [str(venv_python()), "-m", "pip", "install", "--disable-pip-version-check"] + extra + packages
    return _stream(cmd, env=uv_env()) == 0


def _venv_imports(module: str) -> bool:
    py = venv_python()
    if not py.exists():
        return False
    try:
        return run([str(py), "-c", "import " + module], timeout=180, env=tool_env()).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def default_backend() -> str:
    apple_silicon = sys.platform == "darwin" and platform.machine() == "arm64"
    return "mlx" if apple_silicon else "faster"


def setup(whisper: str = "auto", with_earshot: bool = False, bootstrap_uv: bool = False,
          update: bool = False) -> int:
    """Create the tool home and install everything the pipeline needs."""
    root = home()
    if root.is_dir() and not (root / HOME_MARKER).exists() and any(root.iterdir()) and not _is_tool_home(root):
        raise ToolError(f"{root} already holds other files, so it will not be used as the tool home. "
                        "Point YT2AGENT_HOME at an empty folder, or unset it to use ~/.yt2agent.")
    root.mkdir(parents=True, exist_ok=True)
    (root / "bin").mkdir(exist_ok=True)
    # The uninstaller removes a folder only when it carries this file.
    (root / HOME_MARKER).write_text("The yt2agent tool home. Everything in here can be rebuilt with: yt2agent setup\n",
                                    encoding="utf-8")
    _say(f"yt2agent {__version__} setup. Tool home: {root}")

    uv = _find_uv()
    if not uv and bootstrap_uv:
        _say(f"Installing uv (a Python package manager) into {root / 'bin'} ...")
        uv = _bootstrap_uv()

    # 1. the private Python environment
    if not venv_python().exists() or update:
        if uv:
            code = _stream([uv, "venv", "--python", VENV_PYTHON, "--allow-existing", str(venv_dir())], env=uv_env())
        elif (3, 9) <= sys.version_info[:2] <= (3, 13):
            code = _stream([sys.executable, "-m", "venv", str(venv_dir())])
        else:
            v = ".".join(map(str, sys.version_info[:2]))
            raise ToolError(
                f"Python {v} is outside the 3.9 to 3.13 range the Whisper packages support, and uv is not "
                f"installed to fetch a matching one.\nFix: run `{UV_INSTALL}` and then `yt2agent setup` again, "
                "or run `yt2agent setup --bootstrap-uv` to let setup install uv for you.")
        if code != 0:
            raise ToolError("Could not create the Python environment (see the output above).")

    # 2. yt-dlp with its extras, plus bundled binaries the system lacks
    core = ["yt-dlp[default,curl-cffi]"]
    if not (shutil.which("deno") or shutil.which("node") or shutil.which("bun")):
        core.append("deno")
    if not shutil.which("ffmpeg"):
        core.append("imageio-ffmpeg")
    if not _pip(uv, core, ["--upgrade"]):
        raise ToolError("Installing yt-dlp failed (see the output above). Check your network and try again.")
    if "imageio-ffmpeg" in core:
        r = run([str(venv_python()), "-c", "import imageio_ffmpeg as m; print(m.get_ffmpeg_exe())"], timeout=120)
        exe = r.stdout.strip().splitlines()[-1] if r.returncode == 0 and r.stdout.strip() else ""
        if not exe or not Path(exe).exists():
            raise ToolError("Could not install a bundled ffmpeg. Install ffmpeg yourself "
                            "(macOS: brew install ffmpeg, Debian/Ubuntu: sudo apt install ffmpeg) and rerun setup.")
        link = managed_bin("ffmpeg")
        if link.exists() or link.is_symlink():
            link.unlink()
        try:
            link.symlink_to(exe)
        except OSError:
            shutil.copy2(exe, link)

    # 3. Whisper, for videos with no captions
    cfg = load_config()
    backend = whisper if whisper != "auto" else (cfg.get("whisper_backend") or default_backend())
    if backend == "mlx" and default_backend() != "mlx":
        _say("mlx-whisper only runs on Apple Silicon. Using faster-whisper.")
        backend = "faster"
    if backend == "mlx":
        if not _pip(uv, ["mlx-whisper"]) or not _venv_imports("mlx_whisper"):
            _say("mlx-whisper did not install cleanly. Falling back to faster-whisper.")
            backend = "faster"
    if backend == "faster":
        if not _pip(uv, ["faster-whisper"]) or not _venv_imports("faster_whisper"):
            raise ToolError("Installing faster-whisper failed (see the output above). "
                            "Captions still work; rerun `yt2agent setup --whisper none` to skip Whisper.")

    # 4. optional: Earshot, for sources where the sound itself is the lesson
    earshot = bool(cfg.get("earshot"))
    if with_earshot:
        extra = [] if sys.platform == "darwin" else ["--extra-index-url", "https://download.pytorch.org/whl/cpu"]
        earshot = _pip(uv, [EARSHOT_SPEC], extra)
        if not earshot:
            _say("Earshot did not install. Everything else works without it.")

    ytdlp = find_tool("yt-dlp")
    cfg.update({
        "version": __version__,
        "whisper_backend": backend,
        # a model saved for the other backend does not carry over
        "whisper_model": (cfg.get("whisper_model") if cfg.get("whisper_backend") == backend else None)
                         or DEFAULT_MODELS.get(backend),
        "impersonate": impersonation_ok(ytdlp) if ytdlp else False,
        "impersonate_checked": __version__,
        "earshot": earshot,
        "updated": time.strftime("%Y-%m-%d"),
    })
    save_config(cfg)
    _say("")
    return doctor()


# ---------------------------------------------------------------- doctor


def _version_line(cmd: list[str]) -> str:
    try:
        r = run(cmd, timeout=60, env=tool_env())
    except (OSError, subprocess.TimeoutExpired):
        return ""
    text = (r.stdout or r.stderr).strip()
    return text.splitlines()[0] if text else ""


def doctor_report() -> dict:
    cfg = load_config()
    checks = []

    def add(name, ok, detail, required=True, fix=""):
        checks.append({"name": name, "ok": bool(ok), "detail": detail, "required": required, "fix": fix})

    v = sys.version_info
    add("python", v >= (3, 9), f"{v.major}.{v.minor}.{v.micro}", fix="Install Python 3.9 or newer.")

    ytdlp = find_tool("yt-dlp")
    version = _version_line([ytdlp, "--version"]) if ytdlp else ""
    detail = f"{version} ({ytdlp})" if ytdlp else "not found"
    try:
        y, m, d = (int(x) for x in version.split(".")[:3])
        age = (time.time() - time.mktime((y, m, d, 0, 0, 0, 0, 0, -1))) / 86400
        if age > 120:
            detail += f"; {int(age)} days old, run: yt2agent setup --update"
    except (ValueError, OverflowError):
        pass
    add("yt-dlp", ytdlp and version, detail, fix="yt2agent setup")

    js = js_runtime()
    add("javascript runtime", js, f"{js[0]} ({js[1]})" if js else "none of deno, node or bun found",
        fix="yt2agent setup (it bundles deno)")

    ffmpeg = find_tool("ffmpeg")
    line = _version_line([ffmpeg, "-version"]) if ffmpeg else ""
    add("ffmpeg", ffmpeg and line, f"{' '.join(line.split()[:3])} ({ffmpeg})" if line else "not found",
        fix="yt2agent setup (it bundles ffmpeg)")

    imp = impersonation_ok(ytdlp) if ytdlp else False
    add("browser impersonation", imp, "chrome via curl_cffi" if imp else "not available; rate limits are more likely",
        required=False, fix="yt2agent setup")

    backend = cfg.get("whisper_backend")
    if backend == "none":
        add("whisper", True, "skipped by choice; videos without captions will be reported, not transcribed",
            required=False)
    elif backend in ("mlx", "faster"):
        module = "mlx_whisper" if backend == "mlx" else "faster_whisper"
        ok = _venv_imports(module)
        add("whisper", ok, f"{module}, model {cfg.get('whisper_model')}" if ok else f"{module} does not import",
            fix="yt2agent setup")
    else:
        add("whisper", False, "not set up; captions still work", fix="yt2agent setup")

    if cfg.get("earshot"):
        ok = bool(find_tool("earshot"))
        add("earshot (optional)", ok, "installed" if ok else "configured but missing", required=False,
            fix="yt2agent setup --with-earshot")
    else:
        add("earshot (optional)", True, "not installed; only needed to analyse sound itself", required=False)

    add("api keys", True, "none needed", required=False)
    ok = all(c["ok"] for c in checks if c["required"])
    return {"ok": ok, "version": __version__, "home": str(home()), "checks": checks}


def doctor(as_json: bool = False) -> int:
    report = doctor_report()
    if as_json:
        print(json.dumps(report, indent=2))
        return 0 if report["ok"] else 1
    print(f"yt2agent {report['version']}  (tool home: {report['home']})")
    for c in report["checks"]:
        mark = "ok  " if c["ok"] else ("MISS" if c["required"] else "warn")
        print(f"  [{mark}] {c['name']}: {c['detail']}")
        if not c["ok"] and c["fix"]:
            print(f"         fix: {c['fix']}")
    print("\nReady." if report["ok"] else "\nNot ready. Run: yt2agent setup")
    return 0 if report["ok"] else 1
