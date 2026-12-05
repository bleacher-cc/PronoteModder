import os
import shutil
import signal
import subprocess
import sys

signal.signal(signal.SIGINT, lambda s, f: sys.exit(0))

_REQUIRED_PACKAGES = []

def _ensure_package(pkg):
    try:
        __import__(pkg)
    except ImportError:
        print(f"[bootstrap] Installing missing package: {pkg}")
        subprocess.check_call([sys.executable, "-m", "pip", "install", pkg])

for _pkg in _REQUIRED_PACKAGES:
    _ensure_package(_pkg)


def _tkinter_available():
    """tkinter only works if the C extension _tkinter loads (it links the system Tcl/Tk libs, e.g. libtk8.6.so)."""
    try:
        import _tkinter  # noqa: F401
        import tkinter  # noqa: F401
        return True
    except Exception:
        return False


def _exit_with_tk_hint(hint):
    print()
    print("[bootstrap] ERROR: tkinter is unavailable, PronoteModder cannot start.")
    print(f"[bootstrap] Fix it manually with: {hint}")
    sys.exit(1)


def _remove_pypi_dummy_tk():
    """The PyPI package 'tk' (0.1.0) is an empty placeholder: it does NOT provide tkinter nor libtk8.6.so."""
    try:
        from importlib import metadata
        if metadata.distribution("tk").version == "0.1.0":
            print("[bootstrap] Removing useless PyPI placeholder package 'tk'...")
            subprocess.call([sys.executable, "-m", "pip", "uninstall", "-y", "tk"],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass


def _linux_tk_setup():
    """Return (cmd, hint) to install the system Tcl/Tk package on Linux."""
    if shutil.which("pacman"):
        return ["pacman", "-S", "--noconfirm", "tk"], "sudo pacman -S tk"
    if shutil.which("apt") or shutil.which("apt-get"):
        return ["apt-get", "install", "-y", "python3-tk"], "sudo apt install python3-tk"
    if shutil.which("dnf"):
        return ["dnf", "install", "-y", "python3-tkinter"], "sudo dnf install python3-tkinter"
    if shutil.which("zypper"):
        return ["zypper", "install", "-y", "python3-tk"], "sudo zypper install python3-tk"
    if shutil.which("apk"):
        return ["apk", "add", "tk"], "apk add tk"
    return None, "install the Tcl/Tk package of your distribution (e.g. sudo pacman -S tk)"


if not _tkinter_available():
    print("[bootstrap] tkinter is not available (system Tcl/Tk libraries are missing).")
    print("[bootstrap] Note: 'pip install tk' is useless (PyPI placeholder), the fix is a system package.")
    _remove_pypi_dummy_tk()
    if sys.platform.startswith("linux"):
        cmd, hint = _linux_tk_setup()
        if cmd is None:
            _exit_with_tk_hint(hint)
        if os.geteuid() == 0:
            run_cmd = list(cmd)
        elif shutil.which("sudo"):
            run_cmd = ["sudo"] + cmd
        else:
            _exit_with_tk_hint(hint)
        print(f"[bootstrap] Trying system install: {' '.join(run_cmd)}")
        try:
            subprocess.check_call(run_cmd)
        except Exception:
            _exit_with_tk_hint(hint)
        if not _tkinter_available():
            _exit_with_tk_hint(hint)
    elif sys.platform == "darwin":
        _exit_with_tk_hint(
            f"brew install python-tk@{sys.version_info.major}.{sys.version_info.minor} "
            "(or reinstall Python from python.org with Tcl/Tk)"
        )
    else:
        _exit_with_tk_hint("reinstall Python from python.org and keep 'tcl/tk and IDLE' checked")
    print("[bootstrap] tkinter is now available.")

import json
import threading
import tkinter as tk
from tkinter import ttk, messagebox
import zipfile

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(BASE_DIR)
ASSETS_DIR = os.path.join(PROJECT_DIR, "assets")
BUILD_DIR = os.path.join(PROJECT_DIR, "build")
DEPENDENCIES_DIR = os.path.join(PROJECT_DIR, "dependencies")

THEMES = [
    {
        "id": "gray",
        "name": "Gray Neutral (Graphite)",
        "bg": "#181818",
        "surface": "#222222",
        "header": "#383838",
        "sidebar": "#1c1c1c",
        "accent": "#9a9aa0",
        "tint": None,
    },
    {
        "id": "oled",
        "name": "Pure OLED Black",
        "bg": "#000000",
        "surface": "#121212",
        "header": "#1c1c1c",
        "sidebar": "#0c0c0c",
        "accent": "#a0a0a6",
        "tint": None,
    },
    {
        "id": "blue",
        "name": "Ocean Blue",
        "bg": "#0f1724",
        "surface": "#162235",
        "header": "#1e3352",
        "sidebar": "#131d2d",
        "accent": "#5b9bd5",
        "tint": [0.78, 0.92, 1.18],
    },
    {
        "id": "electric_blue",
        "name": "Electric Blue",
        "bg": "#0e1525",
        "surface": "#162038",
        "header": "#1d4ed8",
        "sidebar": "#121b30",
        "accent": "#60a5fa",
        "tint": [0.72, 0.88, 1.25],
    },
    {
        "id": "pink",
        "name": "Pastel Pink / Neon",
        "bg": "#1d131a",
        "surface": "#281924",
        "header": "#4a2038",
        "sidebar": "#21151e",
        "accent": "#f472b6",
        "tint": [1.18, 0.78, 1.02],
    },
    {
        "id": "green",
        "name": "Emerald Green",
        "bg": "#0f1b16",
        "surface": "#15261f",
        "header": "#1b4332",
        "sidebar": "#12201a",
        "accent": "#4ade80",
        "tint": [0.85, 1.1, 0.9],
    },
    {
        "id": "purple",
        "name": "Amethyst Purple",
        "bg": "#181322",
        "surface": "#221b30",
        "header": "#3b255e",
        "sidebar": "#1c1628",
        "accent": "#a78bfa",
        "tint": [0.96, 0.78, 1.20],
    },
    {
        "id": "red",
        "name": "Crimson Red",
        "bg": "#1d1214",
        "surface": "#28181b",
        "header": "#4c1d24",
        "sidebar": "#221518",
        "accent": "#f87171",
        "tint": [1.22, 0.74, 0.78],
    },
    {
        "id": "orange",
        "name": "Amber Orange",
        "bg": "#1c1510",
        "surface": "#271d16",
        "header": "#4a2c16",
        "sidebar": "#211913",
        "accent": "#fb923c",
        "tint": [1.20, 0.94, 0.70],
    },
    {
        "id": "cyan",
        "name": "Cyan / Mint",
        "bg": "#0f1c1e",
        "surface": "#15272a",
        "header": "#164e54",
        "sidebar": "#122124",
        "accent": "#2dd4bf",
        "tint": [0.72, 1.12, 1.14],
    },
]


def _candidate_sdk_roots():
    roots = [DEPENDENCIES_DIR, os.path.join(BASE_DIR, "tools")]
    for env in ("ANDROID_HOME", "ANDROID_SDK_ROOT", "ANDROID_SDK"):
        v = os.environ.get(env)
        if v and os.path.isdir(v):
            roots.append(v)
    la = os.environ.get("LOCALAPPDATA")
    if la:
        roots.append(os.path.join(la, "Android", "Sdk"))
    pf = os.environ.get("ProgramFiles")
    if pf:
        roots.append(os.path.join(pf, "Android", "android-sdk"))
    return roots


_IS_WINDOWS = sys.platform.startswith("win")


def _exe(name):
    """Platform-correct executable name ('keytool.exe' on Windows, 'keytool' elsewhere)."""
    return name + ".exe" if _IS_WINDOWS else name


def find_tools():
    """Locate Android build tools (zipalign, apksigner, java) across dependencies, SDKs and PATH.

    Only binaries native to the current OS are accepted: the bundled deps.zip ships Windows
    binaries (zipalign.exe / apksigner.bat / .exe JRE) which cannot run on Linux/macOS.
    """
    za_name = "zipalign.exe" if _IS_WINDOWS else "zipalign"
    apks_name = "apksigner.bat" if _IS_WINDOWS else "apksigner"
    for root in (DEPENDENCIES_DIR, os.path.join(BASE_DIR, "tools")):
        bt = os.path.join(root, "bt", "android-15")
        za = os.path.join(bt, za_name)
        apks = os.path.join(bt, apks_name)
        if os.path.exists(za) and os.path.exists(apks):
            return za, apks, _find_java_home(os.path.join(root, "jre"))

    for root in _candidate_sdk_roots():
        bt_dir = os.path.join(root, "build-tools")
        if not os.path.isdir(bt_dir):
            continue
        versions = sorted(os.listdir(bt_dir), reverse=True)
        for v in versions:
            d = os.path.join(bt_dir, v)
            za = os.path.join(d, za_name)
            apks = os.path.join(d, apks_name)
            if os.path.exists(za) and os.path.exists(apks):
                return za, apks, _find_java_home(None)

    za = _which(za_name)
    apks = _which(apks_name)
    if za and apks:
        return za, apks, _find_java_home(None)
    return None, None, None


def _which(name):
    for part in os.environ.get("PATH", "").split(os.pathsep):
        p = os.path.join(part, name)
        if os.path.exists(p):
            return p
    return None


def _has_java(d):
    """True if d/bin contains a java launcher usable on the current OS."""
    names = ("java.exe", "java") if _IS_WINDOWS else ("java",)
    return any(os.path.exists(os.path.join(d, "bin", n)) for n in names)


def _find_java_home(preferred_dir=None):
    dirs = []
    if preferred_dir and os.path.isdir(preferred_dir):
        dirs.extend(os.path.join(preferred_dir, d) for d in sorted(os.listdir(preferred_dir), reverse=True))
    jh = os.environ.get("JAVA_HOME")
    if jh:
        dirs.append(jh)
    jre_dir = os.path.join(DEPENDENCIES_DIR, "jre")
    if os.path.isdir(jre_dir):
        dirs.extend(os.path.join(jre_dir, d) for d in sorted(os.listdir(jre_dir), reverse=True))
    for d in dirs:
        if os.path.isdir(d) and _has_java(d):
            return d
    java = _which("java.exe") or _which("java")
    if java:
        return os.path.dirname(os.path.dirname(java))
    return None
