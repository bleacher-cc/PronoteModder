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


def find_tools():
    """Locate Android build tools (zipalign, apksigner, java) across dependencies, SDKs and PATH.

    Returns (zipalign_path_or_None, apksigner_path, java_home).
    - apksigner_path may be a .jar (run with `java -jar`, cross-platform),
      an executable or a .bat.
    - zipalign_path is None on platforms where no zipalign binary exists:
      the build then falls back to the pure-python _python_zipalign().
    """
    is_win = os.name == "nt"
    bundled_apks = None
    # 1) bundled dependencies (Windows .exe/.bat, or the apksigner jar on any OS)
    for root in (DEPENDENCIES_DIR, os.path.join(BASE_DIR, "tools")):
        za = os.path.join(root, "bt", "android-15", "zipalign.exe")
        bat = os.path.join(root, "bt", "android-15", "apksigner.bat")
        jar = os.path.join(root, "bt", "android-15", "lib", "apksigner.jar")
        jre_dir = os.path.join(root, "jre")
        if is_win and os.path.exists(za) and os.path.exists(bat):
            return za, bat, _find_java_home(jre_dir)
        if bundled_apks is None and os.path.exists(jar):
            bundled_apks = jar

    # 2) Android SDK build-tools (native zipalign/apksigner for this platform)
    for root in _candidate_sdk_roots():
        bt_dir = os.path.join(root, "build-tools")
        if not os.path.isdir(bt_dir):
            continue
        versions = sorted(os.listdir(bt_dir), reverse=True)
        for v in versions:
            d = os.path.join(bt_dir, v)
            za = os.path.join(d, "zipalign.exe") if is_win else os.path.join(d, "zipalign")
            if not os.path.exists(za):
                continue
            apks = os.path.join(d, "apksigner.bat") if is_win else os.path.join(d, "apksigner")
            if os.path.exists(apks):
                return za, apks, _find_java_home(None)

    # 3) PATH
    za = _which("zipalign.exe") if is_win else _which("zipalign")
    apks = bundled_apks
    path_apks = _which("apksigner.bat") if is_win else _which("apksigner")
    if path_apks:
        apks = path_apks
    if za and apks:
        return za, apks, _find_java_home(None)
    if apks:  # apksigner found (jar), but no zipalign -> python zipalign fallback
        return None, apks, _find_java_home(None)
    return None, None, None


def _java_executable(java_home):
    """Return the java launcher path for the given JAVA_HOME (or 'java' from PATH)."""
    if java_home:
        for name in ("java.exe", "java"):
            p = os.path.join(java_home, "bin", name)
            if os.path.exists(p):
                return p
    return "java"


def _python_zipalign(src, out, align=4, so_align=4096):
    """Pure-python replacement for `zipalign -f -p 4`.

    Rewrites the zip so that every STORED (uncompressed) entry's data starts on a
    4-byte boundary, and stored native libraries (.so) start on a 4096-byte page
    boundary (mirroring zipalign -p). Compressed entries are rewritten unchanged.
    Padding is written as a valid extra field (ID 0xD935, same technique as AOSP
    zipalign) so the zip stays spec-compliant.
    """
    import struct
    pad_record_id = 0xD935
    cur = 0  # current archive offset (end of the last written local entry)
    with zipfile.ZipFile(src, "r") as zin, zipfile.ZipFile(out, "w") as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            zi = zipfile.ZipInfo(item.filename, date_time=item.date_time)
            zi.compress_type = item.compress_type
            zi.external_attr = item.external_attr
            zi.internal_attr = item.internal_attr
            zi.create_system = item.create_system
            base_extra = item.extra or b""
            need = 0
            if zi.compress_type == zipfile.ZIP_STORED:
                need = so_align if item.filename.endswith(".so") else align
            # offset at which the entry data will start:
            # local header (30 bytes) + file name + extra fields
            name_len = len(item.filename.encode("utf-8"))
            off = cur + 30 + name_len + len(base_extra)
            gap = (-off) % need if need else 0
            if gap and gap < 4:
                gap += 4  # a valid extra record needs at least 4 bytes
            if gap:
                zi.extra = base_extra + struct.pack("<HH", pad_record_id, gap - 4) + b"\x00" * (gap - 4)
            else:
                zi.extra = base_extra
            zout.writestr(zi, data)
            # advance to the next entry: header + name + final extra + data
            cur = cur + 30 + name_len + len(zi.extra) + zi.compress_size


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


def generate_inject_js(theme, opts):
    """Build the customized PronoteModder-inject.js source from the selected theme and checkboxes."""
    tint = json.dumps(theme["tint"])
    bg = theme["bg"]
    surface = theme["surface"]
    header = theme["header"]
    sidebar = theme["sidebar"]

    css_parts = [
        f"'html,body{{background-color:{bg} !important;background-image:none !important;}}',",
        "'*{-webkit-tap-highlight-color:transparent !important;}',",
        "'[class*=\"devoir\"],[class*=\"travail\"],.devoir,.travail-a-faire{color:#e4e4e8 !important;}',",
        f"'.pattern-chargement,.ecran-chargement,.contenue-chargement,[class*=\"chargement\"]{{background-image:none !important;background-color:{surface} !important;}}',",
        "'.ie-ripple::after,.waves-ripple,.ie-ripple .ie-ripple-wave{display:none !important;}',",
        "'html{scroll-behavior:auto !important;}',",
        "'a,button,[role=\"button\"],.btn-menu,.liste-clickable li{touch-action:manipulation !important;}',",
    ]

    if opts["fast_anim"]:
        css_parts.append(
            "'*,*::before,*::after{transition-property:transform,opacity !important;transition-duration:.12s !important;transition-delay:0s !important;animation-duration:.12s !important;}',"
        )

    if opts["compact_header"]:
        css_parts.extend([
            f"'.nav-wrapper.main-header,.nav-wrapper.main-header.disable-dark-mode{{background:{header} !important;background-image:none !important;border-radius:0 !important;height:52px !important;min-height:52px !important;border-bottom:1px solid rgba(255,255,255,.08) !important;box-shadow:0 4px 12px rgba(0,0,0,.32) !important;}}',",
            "'.header-fixed{padding-bottom:0 !important;height:auto !important;min-height:0 !important;}',",
            "'.header-fixed,.header-fixed>*{border-radius:0 !important;}',",
            "'.nav-wrapper.main-header *,.nav-wrapper.main-header::before,.nav-wrapper.main-header::after{background-image:none !important;}',",
            "'.main-header .header-gauche{display:flex !important;align-items:center !important;position:absolute !important;left:6px !important;top:50% !important;transform:translateY(-50%) !important;padding:0 !important;z-index:5 !important;}',",
            "'.main-header .header-droit{position:relative !important;display:flex !important;align-items:center !important;justify-content:center !important;width:100% !important;flex:1 1 auto !important;padding:0 90px !important;min-height:52px !important;height:52px !important;}',",
            "'.main-header .infos-container{position:static !important;display:flex !important;flex-direction:column !important;align-items:center !important;justify-content:center !important;width:100% !important;text-align:center !important;}',",
            "'.main-header .infos-container h1{position:absolute !important;left:46px !important;top:50% !important;transform:translateY(-50%) !important;display:flex !important;flex-direction:column !important;align-items:flex-start !important;line-height:1.05 !important;text-align:left !important;width:auto !important;max-width:96px !important;z-index:3 !important;margin:0 !important;}',",
            "'.main-header .infos-container h1 .PronoteModder-nom{font-weight:700 !important;font-size:14px !important;letter-spacing:.03em !important;color:#f1f1f3 !important;white-space:nowrap !important;overflow:hidden !important;text-overflow:ellipsis !important;max-width:96px !important;}',",
            "'.main-header .infos-container h1 .PronoteModder-prenom{font-weight:500 !important;font-size:12px !important;color:#b9bac0 !important;white-space:nowrap !important;overflow:hidden !important;text-overflow:ellipsis !important;max-width:96px !important;margin-top:1px !important;}',",
            "'.main-header .infos-container h2{text-align:center !important;width:auto !important;margin:0 !important;padding:0 !important;font-size:13px !important;font-weight:600 !important;letter-spacing:.01em !important;}',",
            "'.main-header .header-droit > .display-flex{position:absolute !important;right:14px !important;top:50% !important;transform:translateY(-50%) !important;z-index:4 !important;}',",
            "'.main-header .btn-container{display:flex !important;flex-direction:row !important;align-items:center !important;gap:2px !important;}',",
            "'.main-header .btn-container li{margin:0 !important;}',",
            "'.main-header .btn-container a.btn-menu{display:flex !important;align-items:center !important;justify-content:center !important;width:38px !important;height:38px !important;border-radius:10px !important;}',",
            "'.main-header .btn-container a.btn-menu::before{content:\"\" !important;display:block !important;width:23px !important;height:23px !important;font-size:0 !important;background:transparent url(\"data:image/svg+xml,%3Csvg%20xmlns%3D%22http%3A%2F%2Fwww.w3.org%2F2000%2Fsvg%22%20viewBox%3D%220%200%2024%2024%22%20fill%3D%22none%22%20stroke%3D%22%23eaeaee%22%20stroke-width%3D%222%22%20stroke-linecap%3D%22round%22%20stroke-linejoin%3D%22round%22%3E%3Cpath%20d%3D%22M3%2010.5%2012%203l9%207.5%22%2F%3E%3Cpath%20d%3D%22M5%209.5V21h14V9.5%22%2F%3E%3C%2Fsvg%3E\") center/contain no-repeat !important;}',",
            "'.main-header .btn-container a.icon_menu_burger::before{background-image:url(\"data:image/svg+xml,%3Csvg%20xmlns%3D%22http%3A%2F%2Fwww.w3.org%2F2000%2Fsvg%22%20viewBox%3D%220%200%2024%2024%22%20fill%3D%22none%22%20stroke%3D%22%23eaeaee%22%20stroke-width%3D%222%22%20stroke-linecap%3D%22round%22%3E%3Cpath%20d%3D%22M4%207h16M4%2012h16M4%2017h16%22%2F%3E%3C%2Fsvg%3E\") !important;}',",
        ])
    else:
        css_parts.append(
            f"'.nav-wrapper.main-header,.nav-wrapper.main-header.disable-dark-mode{{background:{header} !important;background-image:none !important;}}',"
        )

    if opts["hide_profile"]:
        css_parts.extend([
            "'#idPhotoMembre,img[id*=\"Photo\"],img[class*=\"photo\"]{display:none !important;}',",
            "'.photo-circle,.membre-photo,[class*=\"CtnPhoto\"],[id*=\"CtnPhoto\"],.membre-photo_container{display:none !important;}',",
            f"'.main-header .header-gauche .photo-circle{{display:block !important;width:34px !important;height:34px !important;min-width:34px !important;border-radius:50% !important;background-color:{surface} !important;background-image:url(\"' + SILHOUETTE + '\") !important;background-size:74% !important;background-position:center 64% !important;background-repeat:no-repeat !important;overflow:hidden !important;border:0 !important;margin:0 !important;}}',",
        ])

    if opts["hide_widgets"]:
        css_parts.append("'section.widget.pensebete,.widget.pensebete{display:none !important;}',")
    if opts["hide_footer"]:
        css_parts.append("'.footer-mobile,footer.ObjetBandeauPied{display:none !important;}',")
    if opts["hide_banner"]:
        css_parts.append("'[class*=\"message-informatif\"]{display:none !important;}',")

    if opts["clean_sidebar"]:
        css_parts.extend([
            f"'.side-menu-mobile,body.dark-mode .side-menu-mobile{{width:265px !important;max-width:72vw !important;background-color:{sidebar} !important;background-image:none !important;box-shadow:-8px 0 28px rgba(0,0,0,.55) !important;display:flex !important;flex-direction:column !important;}}',",
            "'.side-menu-mobile .btn-commands-container{position:absolute !important;left:-9999px !important;width:1px !important;height:1px !important;overflow:hidden !important;opacity:0 !important;pointer-events:none !important;}',",
            f"'.side-menu-mobile .global-menu-container,body.dark-mode .side-menu-mobile .global-menu-container{{display:flex !important;flex-direction:column !important;flex:1 1 auto !important;width:100% !important;max-width:100% !important;height:100% !important;min-width:0 !important;padding:0 !important;margin:0 !important;background-color:{sidebar} !important;background-image:none !important;}}',",
            "'.side-menu-mobile header.user-container,.side-menu-mobile .user-container{display:none !important;}',",
            f"'.side-menu-mobile .menu-container,body.dark-mode .side-menu-mobile .menu-container{{flex:1 1 auto !important;overflow-y:auto !important;padding:4px 0 !important;margin:0 !important;background-color:{sidebar} !important;background-image:none !important;}}',",
            "'.side-menu-mobile ul.menu-liste{margin:0 !important;padding:0 !important;}',",
            "'.PronoteModder-side-top{display:flex !important;align-items:center !important;justify-content:space-between !important;height:48px !important;min-height:48px !important;padding:0 12px 0 18px !important;border-bottom:1px solid rgba(255,255,255,.07) !important;flex-shrink:0 !important;}',",
            "'.PronoteModder-side-title{font-size:12px !important;font-weight:700 !important;letter-spacing:.08em !important;text-transform:uppercase !important;color:#8e8e94 !important;}',",
            "'.PronoteModder-side-close{display:flex !important;align-items:center !important;justify-content:center !important;width:34px !important;height:34px !important;border:0 !important;background:transparent !important;color:#c8c8ce !important;border-radius:8px !important;padding:0 !important;cursor:pointer !important;}',",
            f"'.PronoteModder-side-actions{{position:relative !important;display:flex !important;flex-direction:column !important;padding:8px 10px 64px !important;gap:2px !important;border-top:1px solid rgba(255,255,255,.07) !important;flex-shrink:0 !important;background:{bg} !important;}}',",
            "'.PronoteModder-side-act{display:flex !important;align-items:center !important;gap:12px !important;width:100% !important;padding:10px 10px !important;border:0 !important;background:transparent !important;color:#e4e4e8 !important;font-size:14px !important;font-weight:500 !important;text-align:left !important;border-radius:8px !important;cursor:pointer !important;}',",
            "'.PronoteModder-side-act svg{width:19px !important;height:19px !important;flex-shrink:0 !important;}',",
            "'.PronoteModder-side-act.PronoteModder-danger{color:#e06666 !important;}',",
            "'.PronoteModder-side-themes{box-sizing:border-box !important;position:absolute !important;right:14px !important;bottom:14px !important;display:flex !important;align-items:center !important;justify-content:center !important;width:44px !important;height:44px !important;padding:0 !important;gap:0 !important;border:1px solid rgba(255,255,255,.18) !important;border-radius:50% !important;background:rgba(255,255,255,.08) !important;color:#e4e4e8 !important;box-shadow:0 4px 12px rgba(0,0,0,.30) !important;}',",
            "'.PronoteModder-side-themes svg{width:21px !important;height:21px !important;}',",
        ])

    css_parts.extend([
        f"'._ObjetFenetreNotifications_Mobile_racine,._ObjetFenetreNotifications_Mobile_racine section.content,.ObjetCentraleNotifications{{background-color:{sidebar} !important;background-image:none !important;color:#ececef !important;}}',",
        f"'._ObjetFenetreNotifications_Mobile_racine .cn-header,._ObjetFenetreNotifications_Mobile_racine .cn-headertitre{{background-color:{surface} !important;background-image:none !important;border-bottom:1px solid rgba(255,255,255,.07) !important;}}',",
        "'._ObjetFenetreNotifications_Mobile_racine .cn_titre_notif,.ObjetCentraleNotifications .cn_titre_notif{color:#f1f1f3 !important;}',",
        "'._ObjetFenetreNotifications_Mobile_racine .cn_imgAucuneNouvelleNotif,.ObjetCentraleNotifications .cn_imgAucuneNouvelleNotif{color:#9a9aa0 !important;}',",
        "'._ObjetFenetreNotifications_Mobile_racine .cn_liste_notifs,.ObjetCentraleNotifications .cn_liste_notifs{background-color:transparent !important;}',",
        f"'.as-info.fixed,.as-info{{background:{surface} !important;border-radius:8px !important;padding:3px 9px !important;min-width:54px !important;text-align:right !important;}}',",
        "'.as-info .bareme{color:inherit !important;opacity:.8 !important;font-weight:600 !important;}',",
        "'.liste-clickable li{border-color:rgba(255,255,255,.06) !important;}',",
        "'.date-contain::before,.time.date-contain::before,.ie-line-color::before,.date-contain .date::before{background-color:#82828b !important;border-color:#82828b !important;color:#82828b !important;}',",
    ])

    css_array_js = "[\n    " + "\n    ".join(css_parts) + "\n  ].join('')"

    return f"""/* Generated by PronoteModder - Theme: {theme['name']} */
(function () {{
  try {{ if (/qr|scan/i.test(window.location.href || '')) return; }} catch (e) {{ }}
  var VERSION = Date.now();
  window.__PronoteModderVersion = VERSION;
  window.__PronoteModderModActive = true;
  var TINT = {tint};

  var BASES = [
    '--theme-sombre', '--theme-foncee', '--theme-moyen1', '--theme-moyen2', '--theme-moyen3',
    '--theme-claire', '--theme-legere', '--theme-legere2', '--theme-light',
    '--theme-neutre-sombre', '--theme-neutre-foncee', '--theme-neutre-moyen1', '--theme-neutre-moyen2',
    '--theme-neutre-moyen3', '--theme-neutre-claire', '--theme-neutre-legere', '--theme-neutre-legere2',
    '--theme-neutre-light'
  ];
  var SUFFIX = ['', '-rgb', '-scaleMoins50', '-scaleMoins40', '-scaleMoins30', '-scaleMoins20',
    '-scaleMoins15', '-scaleMoins10', '-scaleMoins2', '-scalePlus6', '-scalePlus10',
    '-scalePlus20', '-scalePlus60', '-scalePlus80'];

  function parseColor (v) {{
    if (!v) return null;
    var m = v.match(/rgba?\\(([^)]+)\\)/);
    if (m) {{ var p = m[1].split(','); return [parseFloat(p[0]), parseFloat(p[1]), parseFloat(p[2])]; }}
    m = v.match(/^#([0-9a-fA-F]{{3}}|[0-9a-fA-F]{{6}})$/);
    if (m) {{
      var h = m[1];
      if (h.length === 3) h = h[0] + h[0] + h[1] + h[1] + h[2] + h[2];
      return [parseInt(h.substr(0, 2), 16), parseInt(h.substr(2, 2), 16), parseInt(h.substr(4, 2), 16)];
    }}
    m = v.match(/^([0-9.]+)\\s*,\\s*([0-9.]+)\\s*,\\s*([0-9.]+)$/);
    if (m) return [parseFloat(m[1]), parseFloat(m[2]), parseFloat(m[3])];
    return null;
  }}

  function clamp (n) {{ return n < 0 ? 0 : (n > 255 ? 255 : Math.round(n)); }}

  function toThemeColor (raw) {{
    var c = parseColor(raw);
    if (!c) return null;
    var y = 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
    if (isNaN(y)) return null;
    if (y < 24) y = 24;
    if (!TINT) {{
      var g = clamp(y);
      return 'rgb(' + g + ', ' + g + ', ' + g + ')';
    }}
    return 'rgb(' + clamp(y * TINT[0]) + ', ' + clamp(y * TINT[1]) + ', ' + clamp(y * TINT[2]) + ')';
  }}

  var registry = [];
  var seen = (typeof WeakSet !== 'undefined') ? new WeakSet() : null;
  var paletteCache = {{}};

  function readPalette (el) {{
    var dark = document.body && document.body.classList.contains('dark-mode') ? '1' : '0';
    var key = dark + '|' + (el.className || '');
    if (paletteCache[key]) return paletteCache[key];

    var hadClass = el.classList && el.classList.contains('disable-dark-mode');
    var forced = hadClass && dark === '1';
    if (forced) el.classList.remove('disable-dark-mode');
    var cs = getComputedStyle(el);
    var values = [];
    for (var i = 0; i < BASES.length; i++) {{
      for (var j = 0; j < SUFFIX.length; j++) {{
        var name = BASES[i] + SUFFIX[j];
        if (el.style.getPropertyValue(name)) continue;
        var v = cs.getPropertyValue(name);
        if (!v) continue;
        var g = toThemeColor(v);
        if (g) values.push([name, g]);
      }}
    }}
    if (forced) el.classList.add('disable-dark-mode');
    paletteCache[key] = values;
    return values;
  }}

  function applyTo (el) {{
    var values = readPalette(el);
    if (!values.length) return;
    var names = [];
    for (var k = 0; k < values.length; k++) {{
      el.style.setProperty(values[k][0], values[k][1], 'important');
      names.push(values[k][0]);
    }}
    registry.push({{ el: el, names: names }});
    if (seen) seen.add(el);
  }}

  function scan () {{
    var list = document.querySelectorAll('[class*="Theme"], [class*="theme-"], .disable-dark-mode');
    for (var i = 0; i < list.length; i++) {{
      var el = list[i];
      if (seen && seen.has(el)) continue;
      applyTo(el);
    }}
  }}

  var SILHOUETTE = 'data:image/svg+xml,%3Csvg%20xmlns%3D%22http%3A%2F%2Fwww.w3.org%2F2000%2Fsvg%22%20viewBox%3D%220%200%2024%2024%22%20fill%3D%22%23b9b9c2%22%3E%3Cpath%20d%3D%22M12%2012.5a4.25%204.25%200%201%200%200-8.5%204.25%204.25%200%200%200%200%208.5zm0%201.9c-3.9%200-7.5%202-7.5%204.6v1.5h15v-1.5c0-2.6-3.6-4.6-7.5-4.6z%22%2F%3E%3C%2Fsvg%3E';
  var CSS = {css_array_js};

  function injectCss () {{
    var s = document.getElementById('__PronoteModder_style');
    if (!s) {{
      s = document.createElement('style');
      s.id = '__PronoteModder_style';
      (document.head || document.documentElement).appendChild(s);
    }}
    if (s.textContent !== CSS) s.textContent = CSS;
  }}

  function killBanner () {{
    if (!{str(opts['hide_banner']).lower()}) return;
    var re = /(time range|plage horaire|right to disconnect|droit à la déconnexion)/i;
    var nodes = document.querySelectorAll('[class*="message-informatif"], [class*="MessageInformatif"]');
    for (var i = 0; i < nodes.length; i++) {{
      if (re.test(nodes[i].textContent || '')) nodes[i].style.setProperty('display', 'none', 'important');
    }}
  }}

  function hidePhoto () {{
    if (!{str(opts['hide_profile']).lower()}) return;
    var imgs = document.querySelectorAll('.photo-circle img,.membre-photo img,[class*="CtnPhoto"] img,#idPhotoMembre,img[id*="Photo"],img[class*="photo"]');
    for (var i = 0; i < imgs.length; i++) imgs[i].style.setProperty('display', 'none', 'important');
  }}

  function colorGrades () {{
    if (!{str(opts['color_grades']).lower()}) return;
    var NOTERE = /^(\\d{{1,2}}(?:[.,]\\d{{1,2}})?)(?:\\s*\\/\\s*(\\d{{1,2}}(?:[.,]\\d{{1,2}})?))?$/;
    function paint (e) {{
      var m = (e.textContent || '').trim().match(NOTERE);
      if (!m || (e.closest && e.closest('.ie-sous-titre,.infos-supp'))) return;
      var den = m[2] ? parseFloat(m[2].replace(',', '.')) : 20;
      var val = parseFloat(m[1].replace(',', '.'));
      if (!(den > 0) || isNaN(val)) return;
      var ratio = val / den;
      var col = ratio >= 0.5 ? '#57c777' : (ratio >= 0.35 ? '#e3a63f' : '#e06060');
      e.style.setProperty('color', col, 'important');
      e.style.setProperty('font-weight', '700', 'important');
    }}
    var prim = document.querySelectorAll('.note-devoir');
    for (var a = 0; a < prim.length; a++) paint(prim[a]);
    var chips = document.querySelectorAll('.as-info.fixed,.as-info');
    for (var c = 0; c < chips.length; c++) {{
      var chip = chips[c];
      if (chip.getAttribute('data-PronoteModder-painted') === '1') continue;
      var li = chip.closest ? chip.closest('li') : null;
      var lab = li ? li.querySelector('a[aria-label]') : null;
      var src = lab ? (lab.getAttribute('aria-label') || '') : (chip.textContent || '');
      var gm = src.match(/grade\\s*:\\s*(\\d{{1,2}}(?:[.,]\\d{{1,2}})?)/i);
      var dm = src.match(/(?:out of|sur)\\s*(\\d{{1,2}}(?:[.,]\\d{{1,2}})?)/i);
      var bareme = chip.querySelector('.bareme');
      if (!dm && bareme) {{
        var bm = (bareme.textContent || '').match(/\\/\\s*(\\d{{1,2}}(?:[.,]\\d{{1,2}})?)/);
        if (bm) dm = bm;
      }}
      var val = gm ? parseFloat(gm[1].replace(',', '.')) : parseFloat((chip.textContent || '').replace(',', '.'));
      var den = dm ? parseFloat(dm[1].replace(',', '.')) : 20;
      if (!(den > 0) || isNaN(val)) continue;
      var ratio = val / den;
      var col = ratio >= 0.5 ? '#57c777' : (ratio >= 0.35 ? '#e3a63f' : '#e06060');
      chip.style.setProperty('color', col, 'important');
      chip.style.setProperty('font-weight', '700', 'important');
      chip.setAttribute('data-PronoteModder-painted', '1');
    }}
  }}

  function formatHeaderName () {{
    if (!{str(opts['compact_header']).lower()}) return;
    var h1 = document.querySelector('.main-header .infos-container h1');
    if (!h1 || h1.querySelector('.PronoteModder-nom')) return;
    var full = (h1.textContent || '').trim();
    if (!full) return;
    var parts = full.split(/\\s+/);
    var nom = [], pre = [];
    for (var i = 0; i < parts.length; i++) {{
      if (!pre.length && parts[i] === parts[i].toUpperCase()) nom.push(parts[i]);
      else pre.push(parts[i]);
    }}
    if (!nom.length) nom = [parts.shift()];
    if (!pre.length) pre = parts;
    var a = document.createElement('span'); a.className = 'PronoteModder-nom'; a.textContent = nom.join(' ');
    var b = document.createElement('span'); b.className = 'PronoteModder-prenom'; b.textContent = pre.join(' ');
    h1.innerHTML = ''; h1.appendChild(a); h1.appendChild(b);
  }}

  function arrowLabels () {{
    if (!{str(opts['arrow_labels']).lower()}) return;
    try {{
      var nodes = document.querySelectorAll('.ie-sous-titre,.zone-complementaire,[class*="moyenne"],[class*="Moyenne"]');
      for (var i = 0; i < nodes.length; i++) {{
        var w = document.createTreeWalker(nodes[i], NodeFilter.SHOW_TEXT, null);
        var n;
        while ((n = w.nextNode())) {{
          var v = n.nodeValue;
          if (v && v.indexOf(':') >= 0 && /average|moyenne/i.test(v)) n.nodeValue = v.replace(/\\s*:\\s*/, ' -> ');
        }}
      }}
    }} catch (e) {{ }}
  }}

  function hideWidgets () {{
    if (!{str(opts['hide_widgets']).lower()}) return;
    var HEAD = /(assignments? in the (upcoming|next)|upcoming (assignments|homework)|travail à faire (à venir|prochain)|devoirs? à venir)/i;
    var heads = document.querySelectorAll('section.widget h1,section.widget h2,section.widget h3,section.widget h4,.widget header span,.widget header h2');
    for (var i = 0; i < heads.length; i++) {{
      if (!HEAD.test(heads[i].textContent || '')) continue;
      var box = heads[i].closest ? (heads[i].closest('section.widget') || heads[i].closest('.widget') || heads[i].closest('article')) : null;
      (box || heads[i]).style.setProperty('display', 'none', 'important');
    }}
    var clickables = document.querySelectorAll('button,a,[role="button"]');
    for (var k = 0; k < clickables.length; k++) {{
      var t = (clickables[k].textContent || '').trim();
      if (t.length <= 24 && /^(view all|see all|voir tout|tout voir|voir plus)$/i.test(t)) {{
        clickables[k].style.setProperty('display', 'none', 'important');
      }}
    }}
  }}

  function triggerOrig (el) {{
    if (!el) return;
    var types = ['pointerdown', 'mousedown', 'pointerup', 'mouseup', 'click'];
    for (var i = 0; i < types.length; i++) {{
      try {{ el.dispatchEvent(new MouseEvent(types[i], {{ bubbles: true, cancelable: true, view: window }})); }} catch (e) {{ }}
    }}
  }}

  function enhanceSidebar () {{
    if (!{str(opts['clean_sidebar']).lower()}) return;
    var sm = document.querySelector('.side-menu-mobile');
    if (!sm) return;
    var gmc = sm.querySelector('.global-menu-container');
    if (!gmc) return;
    var bc = sm.querySelector('.btn-commands-container');
    if (!gmc.querySelector('.PronoteModder-side-top')) {{
      var top = document.createElement('div');
      top.className = 'PronoteModder-side-top';
      top.innerHTML = '<span class="PronoteModder-side-title">Menu</span><button type="button" class="PronoteModder-side-close" aria-label="Close"><svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M18 6 6 18M6 6l12 12"/></svg></button>';
      top.querySelector('.PronoteModder-side-close').addEventListener('click', function () {{
        triggerOrig(bc && bc.querySelector('.home-action-conteneur [role="button"], .home-action-conteneur i'));
      }});
      gmc.insertBefore(top, gmc.firstChild);
    }}
    if (!gmc.querySelector('.PronoteModder-side-actions')) {{
      var act = document.createElement('div');
      act.className = 'PronoteModder-side-actions';
      function makeBtn (cls, svg, label, finder) {{
        var b = document.createElement('button');
        b.type = 'button';
        b.className = 'PronoteModder-side-act' + (cls ? ' ' + cls : '');
        b.innerHTML = svg + '<span>' + label + '</span>';
        b.addEventListener('click', function () {{ triggerOrig(finder()); }});
        return b;
      }}
      var notifSvg = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M18 8a6 6 0 0 0-12 0c0 7-3 9-3 9h18s-3-2-3-9"/><path d="M13.73 21a2 2 0 0 1-3.46 0"/></svg>';
      var contactSvg = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3 7 9 6 9-6"/></svg>';
      var logoutSvg = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><polyline points="16 17 21 12 16 7"/><line x1="21" y1="12" x2="9" y2="12"/></svg>';
      var gearSvg = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="3.2"/><path d="M19.4 15a1.7 1.7 0 0 0 .34 1.87l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.7 1.7 0 0 0-1.87-.34 1.7 1.7 0 0 0-1 1.55V21a2 2 0 1 1-4 0v-.09a1.7 1.7 0 0 0-1-1.55 1.7 1.7 0 0 0-1.87.34l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.7 1.7 0 0 0 .34-1.87 1.7 1.7 0 0 0-1.55-1H3a2 2 0 1 1 0-4h.09a1.7 1.7 0 0 0 1.55-1 1.7 1.7 0 0 0-.34-1.87l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.7 1.7 0 0 0 1.87.34h.09a1.7 1.7 0 0 0 1-1.55V3a2 2 0 1 1 4 0v.09a1.7 1.7 0 0 0 1 1.55 1.7 1.7 0 0 0 1.87-.34l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.7 1.7 0 0 0-.34 1.87v.09a1.7 1.7 0 0 0 1.55 1H21a2 2 0 1 1 0 4h-.09a1.7 1.7 0 0 0-1.55 1z"/></svg>';
      act.appendChild(makeBtn('', notifSvg, 'Notifications', function () {{ return bc && bc.querySelectorAll('.notifs-conteneur [role="button"], .notifs-conteneur i')[0]; }}));
      act.appendChild(makeBtn('', contactSvg, 'Contact', function () {{ return bc && bc.querySelectorAll('.notifs-conteneur [role="button"], .notifs-conteneur i')[1]; }}));
      act.appendChild(makeBtn('PronoteModder-danger', logoutSvg, 'Disconnect', function () {{ return bc && bc.querySelector('.cta-mobile-conteneur [role="button"], .cta-mobile-conteneur i'); }}));
      var gear = document.createElement('button');
      gear.type = 'button';
      gear.className = 'PronoteModder-side-act PronoteModder-side-themes';
      gear.setAttribute('aria-label', 'Paramètres des thèmes');
      gear.innerHTML = gearSvg;
      gear.addEventListener('click', function () {{
        if (window.__PronoteModderOpenThemes) {{
          window.__PronoteModderOpenThemes();
          return;
        }}
        try {{ document.dispatchEvent(new CustomEvent('PronoteModderOpenThemes')); }} catch (e) {{ }}
      }});
      act.appendChild(gear);
      gmc.appendChild(act);
    }}
  }}

  function speedAnimations () {{
    if (!{str(opts['fast_anim']).lower()}) return;
    try {{
      if (!Element.prototype.__PronoteModderAnimate && Element.prototype.animate) {{
        var orig = Element.prototype.animate;
        var patched = function (frames, opts) {{
          var a = orig.call(this, frames, opts);
          try {{ if (a) a.playbackRate = 3.0; }} catch (e) {{ }}
          return a;
        }};
        patched.__PronoteModderAnimate = true;
        Element.prototype.animate = patched;
      }}
    }} catch (e) {{ }}
  }}

  var queued = false, running = false;
  function refresh () {{
    if (window.__PronoteModderVersion !== VERSION || running) return;
    running = true;
    try {{
      injectCss(); scan(); killBanner(); hidePhoto(); formatHeaderName();
      enhanceSidebar(); colorGrades(); arrowLabels(); hideWidgets(); speedAnimations();
    }} catch (e) {{ }} finally {{ running = false; }}
  }}
  window.__PronoteModderRefresh = refresh;

  function scheduleRefresh () {{
    if (running || queued) return;
    queued = true;
    Promise.resolve().then(function () {{ queued = false; refresh(); }});
  }}

  function boot () {{
    try {{ refresh(); }} catch (e) {{ }}
    try {{ setInterval(scheduleRefresh, 500); }} catch (e) {{ }}
  }}
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
}})();
"""


def build_loader_js(themes, default_theme, opts, iab_loader=""):
    """Build PronoteModder-mod.js with EVERY theme embedded, switchable in-app.

    Each theme's inject script is generated once at build time and bundled in
    the file. At runtime the loader executes the bundle stored in
    localStorage['PronoteModder_theme'] (falling back to the build-time
    default). A gear button at the bottom-right of the side menu opens an
    in-app panel that switches themes live: it strips the previous bundle's
    theme CSS variables, updates the status bar color, then executes the newly
    selected bundle. Changing theme never requires a rebuild.

    ``iab_loader`` is the same loader embedded for Cordova InAppBrowser pages
    (the Pronote app itself runs there): the main window injects it on every
    loadstop so the gear and theme panel also work inside the IAB.
    """
    bundles_js = ",\n".join(
        "    " + json.dumps(t["id"]) + ": " + json.dumps(generate_inject_js(t, opts))
        for t in themes
    )
    meta_js = ",\n".join(
        "    " + json.dumps({
            "id": t["id"], "name": t["name"], "bg": t["bg"], "surface": t["surface"],
            "header": t["header"], "sidebar": t["sidebar"], "accent": t["accent"],
        })
        for t in themes
    )
    telem_block = ""
    if opts.get("kill_telemetry"):
        telem_block = """
  try {
    if (window.FCMHMSPlugin) {
      FCMHMSPlugin.initPerformance = function (ok) { try { ok && ok(); } catch (e) {} };
    }
  } catch (e) {}"""

    js = r"""/* Generated by PronoteModder - every theme embedded, switchable in-app */
(function () {
  try { if (/qr|scan/i.test(window.location.href || '')) return; } catch (e) { }
  try { if (window.__PronoteModderLoaderLoaded) return; window.__PronoteModderLoaderLoaded = true; } catch (e) { }

  var PM_BUNDLES = {
__BUNDLES__
  };
  var PM_META = [
__META__
  ];
  var PM_DEFAULT = __DEFAULT__;
  var PM_KEY = 'PronoteModder_theme';
  var PM_IAB = __IAB_LOADER__;
  try { window.__PronoteModderOpenThemes = pmOpenPanel; } catch (e) { }
  var pmGearTouchAt = 0;
  var pmGearTouching = false;
  function pmGearTarget (t) {
    while (t && t !== document) {
      if (t.classList && (t.classList.contains('PronoteModder-side-themes') || t.classList.contains('PronoteModder-side-rail-themes'))) return t;
      t = t.parentNode;
    }
    return null;
  }
  function pmGearHit (ev) {
    var t = pmGearTarget(ev.target);
    if (t) return t;
    try {
      if (ev.target && ev.target.closest && ev.target.closest('#pm-backdrop, #pm-panel')) return null;
    } catch (e) { }
    var x = null, y = null;
    try {
      if (ev.changedTouches && ev.changedTouches.length) {
        x = ev.changedTouches[0].clientX;
        y = ev.changedTouches[0].clientY;
      } else if (ev.touches && ev.touches.length) {
        x = ev.touches[0].clientX;
        y = ev.touches[0].clientY;
      } else if (typeof ev.clientX === 'number') {
        x = ev.clientX;
        y = ev.clientY;
      }
    } catch (e) { }
    if (x === null || y === null) return null;
    var list = document.querySelectorAll('.PronoteModder-side-themes, .PronoteModder-side-rail-themes');
    for (var i = 0; i < list.length; i++) {
      var r = list[i].getBoundingClientRect();
      if (x >= r.left && x <= r.right && y >= r.top && y <= r.bottom) return list[i];
    }
    return null;
  }
  function pmGearTouchStart (ev) {
    if (!pmGearHit(ev)) { pmGearTouching = false; return; }
    pmGearTouching = true;
    pmGearTouchAt = Date.now();
    try { ev.preventDefault(); ev.stopPropagation(); } catch (e) { }
  }
  function pmGearTouchEnd (ev) {
    var hit = pmGearTouching || pmGearHit(ev);
    pmGearTouching = false;
    if (!hit) return;
    pmGearTouchAt = Date.now();
    try { ev.preventDefault(); ev.stopPropagation(); } catch (e) { }
    pmOpenPanel();
  }
  function pmGearClick (ev) {
    if (!pmGearHit(ev)) return;
    if (Date.now() - pmGearTouchAt < 700) return;
    try { ev.preventDefault(); ev.stopPropagation(); } catch (e) { }
    pmOpenPanel();
  }
  try {
    window.addEventListener('touchstart', pmGearTouchStart, true);
    window.addEventListener('touchend', pmGearTouchEnd, true);
    window.addEventListener('click', pmGearClick, true);
    document.addEventListener('PronoteModderOpenThemes', function () { pmOpenPanel(); }, false);
  } catch (e) { }

  function pmId () {
    try {
      var t = localStorage.getItem(PM_KEY);
      if (t && PM_BUNDLES[t]) return t;
      if (window.__PronoteModderInitialTheme && PM_BUNDLES[window.__PronoteModderInitialTheme]) return window.__PronoteModderInitialTheme;
    } catch (e) { }
    return PM_DEFAULT;
  }

  function pmMeta (id) {
    for (var i = 0; i < PM_META.length; i++) {
      if (PM_META[i].id === id) return PM_META[i];
    }
    return PM_META[0] || { bg: '#000000' };
  }

  function pmInject () { return PM_BUNDLES[pmId()]; }

  function applyLocal () {
    try {
      pmStrip();
      var s = document.createElement('script');
      s.textContent = pmInject();
      (document.head || document.documentElement).appendChild(s);
      s.parentNode.removeChild(s);
    } catch (e) { }
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', applyLocal);
  else applyLocal();

  function hookIAB () {
    if (!window.cordova || !cordova.InAppBrowser) return;
    var iab = cordova.InAppBrowser;
    if (!iab.open || iab.open.__PronoteModderWrapped) return;
    var orig = iab.open;
    var wrapped = function (url) {
      var ref = orig.apply(this, arguments);
      try {
        if (ref && ref.addEventListener) {
          var lastTheme = '';
          var themePoll = null;
          function iabApply (id) {
            if (!id || !PM_BUNDLES[id]) return;
            lastTheme = id;
            try { localStorage.setItem(PM_KEY, id); } catch (e) { }
            try { pmStatusBar(); } catch (e) { }
            try { ref.executeScript({ code: PM_BUNDLES[id] }); } catch (e) { }
            try { ref.executeScript({ code: 'window.__PronoteModderThemeRequest="";' }); } catch (e) { }
          }
          ref.addEventListener('loadstart', function () {
            try { ref.insertCSS({ code: 'html,body{background-color:' + pmMeta(pmId()).bg + ' !important;background-image:none !important;}' }); } catch (e) { }
          });
          ref.addEventListener('loadstop', function () {
            try {
              if (/qr|scan/i.test(url || '')) return;
              try { ref.executeScript({ code: 'window.__PronoteModderInitialTheme=' + JSON.stringify(pmId()) + ';' }); } catch (e) { }
              if (PM_IAB) ref.executeScript({ code: PM_IAB });
              lastTheme = pmId();
              try { ref.executeScript({ code: PM_BUNDLES[lastTheme] || '' }); } catch (e) { }
              if (!themePoll) {
                themePoll = setInterval(function () {
                  try {
                    ref.executeScript({ code: 'window.__PronoteModderThemeRequest || ""' }, function (res) {
                      var id = '';
                      try {
                        if (typeof res === 'string') {
                          var s = res.trim();
                          if (s.charAt(0) === '[') {
                            try { var arr = JSON.parse(s); id = arr && arr[0]; } catch (ee) { id = s; }
                          } else {
                            id = s;
                          }
                        } else if (res && res.length) {
                          id = res[0];
                        }
                      } catch (e) { }
                      id = String(id || '').replace(/^"|"$/g, '');
                      if (id && id !== lastTheme && PM_BUNDLES[id]) iabApply(id);
                    });
                  } catch (e) { }
                }, 1000);
              }
            } catch (e) { }
          });
          ref.addEventListener('exit', function () {
            try { if (themePoll) clearInterval(themePoll); themePoll = null; } catch (e) { }
          });
        }
      } catch (e) { }
      return ref;
    };
    wrapped.__PronoteModderWrapped = true;
    iab.open = wrapped;
  }

  document.addEventListener('deviceready', function () {
    hookIAB();__TELEM__
    try { pmStatusBar(); } catch (e) { }
  }, false);

  var tries = 0;
  var poll = setInterval(function () {
    hookIAB();
    if (++tries > 600) clearInterval(poll);
  }, 100);

  /* ---- live theme switch ---- */
  var PM_BASES = [
    '--theme-sombre', '--theme-foncee', '--theme-moyen1', '--theme-moyen2', '--theme-moyen3',
    '--theme-claire', '--theme-legere', '--theme-legere2', '--theme-light',
    '--theme-neutre-sombre', '--theme-neutre-foncee', '--theme-neutre-moyen1', '--theme-neutre-moyen2',
    '--theme-neutre-moyen3', '--theme-neutre-claire', '--theme-neutre-legere', '--theme-neutre-legere2',
    '--theme-neutre-light'
  ];
  var PM_SUFFIX = ['', '-rgb', '-scaleMoins50', '-scaleMoins40', '-scaleMoins30', '-scaleMoins20',
    '-scaleMoins15', '-scaleMoins10', '-scaleMoins2', '-scalePlus6', '-scalePlus10',
    '-scalePlus20', '-scalePlus60', '-scalePlus80'];
  var PM_VARS = [];
  for (var _b = 0; _b < PM_BASES.length; _b++) {
    for (var _s = 0; _s < PM_SUFFIX.length; _s++) PM_VARS.push(PM_BASES[_b] + PM_SUFFIX[_s]);
  }

  function pmStrip () {
    try {
      var st = document.getElementById('__PronoteModder_style');
      if (st && st.parentNode) st.parentNode.removeChild(st);
    } catch (e) { }
    try {
      var els = document.documentElement.querySelectorAll('*');
      for (var i = 0; i < els.length; i++) {
        var s2 = els[i].style;
        if (!s2) continue;
        for (var j = 0; j < PM_VARS.length; j++) s2.removeProperty(PM_VARS[j]);
      }
    } catch (e) { }
  }

  function pmStatusBar () {
    try {
      var hex = pmMeta(pmId()).bg;
      if (window.StatusBar && window.StatusBar.backgroundColorByHexString) window.StatusBar.backgroundColorByHexString(hex);
      else if (window.cordova && cordova.plugins && cordova.plugins.statusbar && cordova.plugins.statusbar.backgroundColorByHexString) cordova.plugins.statusbar.backgroundColorByHexString(hex);
    } catch (e) { }
  }

  function pmSwitch (id) {
    if (!PM_BUNDLES[id] || id === pmId()) return;
    try { localStorage.setItem(PM_KEY, id); } catch (e) { }
    try { window.__PronoteModderThemeRequest = id; } catch (e) { }
    pmStrip();
    pmStatusBar();
    applyLocal();
  }

  /* ---- settings panel ---- */
  var PANEL_CSS = '.PronoteModder-side-rail-themes{box-sizing:border-box;display:flex;align-items:center;justify-content:center;width:42px;height:42px;margin:8px auto 0;padding:0;border:1px solid rgba(255,255,255,.18);border-radius:50%;background:rgba(255,255,255,.08);color:#e4e4e8;cursor:pointer;flex-shrink:0;}'
    + '.PronoteModder-side-rail-themes svg{width:20px;height:20px;stroke:currentColor;}'
    + '#pm-backdrop{position:fixed;left:0;right:0;top:0;bottom:0;background:rgba(0,0,0,.5);z-index:2147483001;display:flex;align-items:flex-end;justify-content:center;}'
    + '#pm-panel{width:min(94vw,430px);max-height:80vh;overflow:auto;background:#1c1c21;color:#e8e8ee;border-radius:16px 16px 0 0;padding:14px 14px 16px;font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;box-sizing:border-box;}'
    + '#pm-panel h2{margin:2px 0 2px;font-size:16px;font-weight:700;}'
    + '#pm-panel .pm-sub{font-size:12px;color:#9a9aa2;margin:0 0 10px;}'
    + '.pm-row{display:flex;align-items:center;gap:10px;width:100%;padding:10px;border:0;border-radius:10px;background:transparent;color:#e8e8ee;font-size:14px;text-align:left;cursor:pointer;font-family:inherit;box-sizing:border-box;}'
    + '.pm-row:active{background:rgba(255,255,255,.08);}'
    + '.pm-row.pm-cur{background:rgba(255,255,255,.10);outline:1px solid rgba(255,255,255,.22);}'
    + '.pm-sw{display:flex;gap:3px;flex-shrink:0;}'
    + '.pm-dot{width:15px;height:15px;border-radius:50%;border:1px solid rgba(255,255,255,.25);}'
    + '.pm-name{flex:1 1 auto;}'
    + '.pm-check{color:#7ee2a0;font-weight:700;}'
    + '.pm-foot{font-size:11px;color:#8b8b93;margin:10px 0 0;}'
    + '#pm-toast{position:fixed;left:50%;bottom:70px;transform:translateX(-50%);background:rgba(28,28,33,.95);color:#ececf2;border-radius:20px;padding:8px 16px;font-size:13px;z-index:2147483002;transition:opacity .3s;pointer-events:none;font-family:system-ui,sans-serif;}';

  function pmEnsurePanelCss () {
    if (document.getElementById('__PronoteModder_panel_style')) return;
    var s = document.createElement('style');
    s.id = '__PronoteModder_panel_style';
    s.textContent = PANEL_CSS;
    (document.head || document.documentElement).appendChild(s);
  }

  function pmToast (msg) {
    try {
      var t = document.createElement('div');
      t.id = 'pm-toast';
      t.textContent = msg;
      document.body.appendChild(t);
      setTimeout(function () { t.style.opacity = '0'; }, 1500);
      setTimeout(function () { if (t.parentNode) t.parentNode.removeChild(t); }, 1900);
    } catch (e) { }
  }

  function pmClosePanel () {
    var bd = document.getElementById('pm-backdrop');
    if (bd && bd.parentNode) bd.parentNode.removeChild(bd);
  }

  function pmOpenPanel () {
    try {
      pmEnsurePanelCss();
      pmClosePanel();
      var bd = document.createElement('div');
      bd.id = 'pm-backdrop';
      var p = document.createElement('div');
      p.id = 'pm-panel';
      var h = document.createElement('h2');
      h.textContent = 'PronoteModder - Thèmes';
      var sub = document.createElement('p');
      sub.className = 'pm-sub';
      sub.textContent = 'Touchez un thème : appliqué instantanément, mémorisé sur l\'appareil.';
      p.appendChild(h);
      p.appendChild(sub);
      var cur = pmId();
      for (var i = 0; i < PM_META.length; i++) {
        (function (m) {
          var row = document.createElement('button');
          row.type = 'button';
          row.className = 'pm-row' + (m.id === cur ? ' pm-cur' : '');
          var sw = document.createElement('span');
          sw.className = 'pm-sw';
          var cols = [m.bg, m.surface, m.header, m.accent];
          for (var k = 0; k < cols.length; k++) {
            var d = document.createElement('span');
            d.className = 'pm-dot';
            d.style.background = cols[k];
            sw.appendChild(d);
          }
          var lab = document.createElement('span');
          lab.className = 'pm-name';
          lab.textContent = m.name;
          row.appendChild(sw);
          row.appendChild(lab);
          if (m.id === cur) {
            var ck = document.createElement('span');
            ck.className = 'pm-check';
            ck.textContent = '\u2713';
            row.appendChild(ck);
          }
          row.addEventListener('click', function () {
            pmSwitch(m.id);
            pmClosePanel();
            pmToast('Thème appliqué : ' + m.name);
          });
          p.appendChild(row);
        })(PM_META[i]);
      }
      var foot = document.createElement('p');
      foot.className = 'pm-foot';
      foot.textContent = 'Tous les thèmes sont intégrés dans l\'APK - aucun rebuild pour changer.';
      p.appendChild(foot);
      bd.appendChild(p);
      bd.addEventListener('click', function (ev) { if (ev.target === bd) pmClosePanel(); });
      document.body.appendChild(bd);
    } catch (e) { }
  }

  var MENU_SVG = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="3.2"/><path d="M19.4 15a1.7 1.7 0 0 0 .34 1.87l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.7 1.7 0 0 0-1.87-.34 1.7 1.7 0 0 0-1 1.55V21a2 2 0 1 1-4 0v-.09a1.7 1.7 0 0 0-1-1.55 1.7 1.7 0 0 0-1.87.34l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.7 1.7 0 0 0 .34-1.87 1.7 1.7 0 0 0-1.55-1H3a2 2 0 1 1 0-4h.09a1.7 1.7 0 0 0 1.55-1 1.7 1.7 0 0 0-.34-1.87l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.7 1.7 0 0 0 1.87.34h.09a1.7 1.7 0 0 0 1-1.55V3a2 2 0 1 1 4 0v.09a1.7 1.7 0 0 0 1 1.55 1.7 1.7 0 0 0 1.87-.34l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.7 1.7 0 0 0-.34 1.87v.09a1.7 1.7 0 0 0 1.55 1H21a2 2 0 1 1 0 4h-.09a1.7 1.7 0 0 0-1.55 1z"/></svg>';

  function pmAddMenuEntry () {
    pmEnsurePanelCss();
    var menus = document.querySelectorAll('.side-menu-mobile');
    for (var i = 0; i < menus.length; i++) {
      var sm = menus[i];
      if (sm.querySelector('.PronoteModder-side-themes, .PronoteModder-side-rail-themes')) continue;
      var act = sm.querySelector('.PronoteModder-side-actions');
      if (act) {
        var btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'PronoteModder-side-act PronoteModder-side-themes';
        btn.setAttribute('aria-label', 'Paramètres des thèmes');
        btn.innerHTML = MENU_SVG;
        btn.addEventListener('click', pmOpenPanel);
        act.appendChild(btn);
        continue;
      }
      var rail = sm.querySelector('.btn-commands-container');
      if (!rail) continue;
      var railBtn = document.createElement('button');
      railBtn.type = 'button';
      railBtn.className = 'PronoteModder-side-rail-themes';
      railBtn.setAttribute('aria-label', 'Paramètres des thèmes');
      railBtn.innerHTML = MENU_SVG;
      railBtn.addEventListener('click', pmOpenPanel);
      rail.appendChild(railBtn);
    }
  }

  function pmBoot () {
    pmEnsurePanelCss();
    pmStatusBar();
    try { window.__PronoteModderThemeRequest = pmId(); } catch (e) { }
    pmAddMenuEntry();
    setInterval(pmAddMenuEntry, 500);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', pmBoot);
  else pmBoot();
})();
"""
    return (js
            .replace("__BUNDLES__", bundles_js)
            .replace("__META__", meta_js)
            .replace("__DEFAULT__", json.dumps(default_theme["id"]))
            .replace("__IAB_LOADER__", json.dumps(iab_loader))
            .replace("__TELEM__", telem_block))


def find_adb():
    p = _which("adb.exe") or _which("adb")
    if p:
        return p
    for env in ("ANDROID_HOME", "ANDROID_SDK_ROOT", "ANDROID_SDK"):
        v = os.environ.get(env)
        if v:
            cand = os.path.join(v, "platform-tools", "adb.exe")
            if os.path.exists(cand):
                return cand
            cand = os.path.join(v, "platform-tools", "adb")
            if os.path.exists(cand):
                return cand
    la = os.environ.get("LOCALAPPDATA")
    if la:
        cand = os.path.join(la, "Android", "Sdk", "platform-tools", "adb.exe")
        if os.path.exists(cand):
            return cand
    return None


ADB = find_adb() or "adb"


def _adb_devices():
    """Return the list of (serial, state) tuples from `adb devices`; [] on any failure."""
    try:
        r = subprocess.run([ADB, "devices"], capture_output=True, text=True, timeout=15)
        out = r.stdout or ""
    except Exception:
        return []
    devs = []
    for line in out.splitlines():
        line = line.strip()
        if not line or line.startswith("List of devices attached") or line.startswith("*"):
            continue
        parts = line.split()
        if len(parts) >= 2:
            devs.append((parts[0], parts[1]))
    return devs


def _adb_wait_device(fast_timeout=10, slow_timeout=45):
    """Wait for a phone usable by adb ('device' state).

    - No device at all: poll for fast_timeout seconds (user may still plug one in).
    - Device present but unauthorized/offline: keep polling for slow_timeout
      seconds so the user can accept the 'Allow USB debugging?' dialog.
    Returns (serial, None) on success or (None, last_seen_devices) on timeout.
    """
    deadline = time.time() + fast_timeout
    seen = []
    while True:
        seen = _adb_devices()
        for serial, state in seen:
            if state == "device":
                return serial, None
        if time.time() >= deadline:
            break
        time.sleep(1)
    if seen:
        print("  [i] Waiting for the phone to become ready (accept the 'Allow USB debugging?' dialog if shown)...")
        deadline = time.time() + slow_timeout
        while time.time() < deadline:
            seen = _adb_devices()
            for serial, state in seen:
                if state == "device":
                    return serial, None
            time.sleep(1)
    return None, seen


# --- build logic ---
FEATURES = [
    ("hide_profile", "Hide profile photo (neutral silhouette)"),
    ("color_grades", "Color-coded grades (green / orange / red)"),
    ("hide_banner", "Hide 'Right to disconnect' banner"),
    ("hide_widgets", "Hide Pense-bete & 'Upcoming work' / 'View all'"),
    ("hide_footer", "Hide Index Education legal footer"),
    ("compact_header", "Compact header (52px) + larger Home/Menu icons"),
    ("clean_sidebar", "Clean sidebar (Notifications, Contact, Disconnect)"),
    ("fast_anim", "Fast animations (120ms, zero color flash)"),
    ("arrow_labels", "Replace 'moyenne :' with 'moyenne ->'"),
    ("kill_telemetry", "Disable Firebase / HMS telemetry"),
]

def _interactive():
    try:
        import msvcrt
    except ImportError:
        msvcrt = None
    if msvcrt is None:
        # Fallback for non-Windows: simple numbered input
        print("  Choose a theme:")
        print()
        for i, t in enumerate(THEMES, 1):
            print(f"   {i:2d}) {t['name']}")
        print()
        while True:
            c = input("  Enter number: ").strip()
            if c.isdigit() and 1 <= int(c) <= len(THEMES):
                theme = THEMES[int(c) - 1]
                break
            print("  Invalid choice.")
        opts = {k: True for k, _ in FEATURES}
        print()
        print("  Features (enter numbers to toggle, 0 to build):")
        for i, (k, label) in enumerate(FEATURES, 1):
            print(f"   {i:2d}) [{'X' if opts[k] else ' '}] {label}")
        while True:
            c = input("  Toggle (0 to build): ").strip()
            if c == "0":
                break
            if c.isdigit() and 1 <= int(c) <= len(FEATURES):
                k = FEATURES[int(c) - 1][0]
                opts[k] = not opts[k]
                for i, (kk, label) in enumerate(FEATURES, 1):
                    print(f"   {i:2d}) [{'X' if opts[kk] else ' '}] {label}")
        return theme, opts
    # Windows interactive with arrow keys
    import msvcrt
    # theme selection
    for i, t in enumerate(THEMES, 1):
        print(f"   {i:2d}) {t['name']}")
    print()
    while True:
        c = input("  [?] Enter a number -> ").strip()
        if c.isdigit() and 1 <= int(c) <= len(THEMES):
            theme = THEMES[int(c) - 1]
            break
        print("  Invalid choice.")
    # feature toggles
    opts = {k: True for k, _ in FEATURES}
    cursor = 0
    while True:
        print("  Features (Up/Down move, Space toggle, Enter to build):")
        print()
        for i, (k, label) in enumerate(FEATURES):
            mark = "X" if opts[k] else " "
            ptr = ">" if i == cursor else " "
            print(f"  {ptr} [{mark}] {label}")
        print()
        key = msvcrt.getch()
        if key == b"\r":
            break
        if key == b" ":
            k = FEATURES[cursor][0]
            opts[k] = not opts[k]
        elif key == b"\xe0":
            nxt = msvcrt.getch()
            if nxt == b"H":
                cursor = (cursor - 1) % len(FEATURES)
            elif nxt == b"P":
                cursor = (cursor + 1) % len(FEATURES)
    return theme, opts

# Extra CLI flags are accepted and ignored: this script only builds the APK.
_ARGS = [a for a in sys.argv[1:] if a not in ("-n", "--no-install")]
if _ARGS:
    theme_id = _ARGS[0]
    _matches = [t for t in THEMES if t["id"] == theme_id]
    if not _matches:
        ids = ", ".join(t["id"] for t in THEMES)
        print(f"  [!] Unknown theme '{theme_id}'. Available themes: {ids}")
        print("  [i] Usage: build.py [theme]")
        sys.exit(1)
    theme = _matches[0]
    opts = {k: True for k, _ in FEATURES}
else:
    theme, opts = _interactive()

import threading, time, urllib.request

def _spinner(msg, stop_event):
    frames = ["|", "/", "-", "\\"]
    i = 0
    while not stop_event.is_set():
        sys.stdout.write(f"\r{msg} {frames[i % len(frames)]}")
        sys.stdout.flush()
        time.sleep(0.1)
        i += 1
    sys.stdout.write(f"\r{msg} done\n")
    sys.stdout.flush()

def _download(url, dest):
    stop = threading.Event()
    t = threading.Thread(target=_spinner, args=("[*] Downloading...", stop), daemon=True)
    t.start()
    urllib.request.urlretrieve(url, dest)
    stop.set()
    t.join()

def _safe_extract_zip(zf, dest):
    """Extract a zip translating Windows '\\' separators to '/'.

    The upstream release zips (assets.zip, deps.zip) are created on Windows and
    some entry names carry backslash separators (e.g. 'assets\\rebuilt.apk').
    Python's extractall() writes those as literal file NAMES on Linux/macOS
    (a file called 'assets\\rebuilt.apk' in the project root), leaving
    ./assets empty and the build aborting with 'Missing files in ./assets'.
    Also guards against path traversal outside dest.
    """
    dest_abs = os.path.abspath(dest)
    for info in zf.infolist():
        name = info.filename.replace("\\", "/").lstrip("/")
        parts = [p for p in name.split("/") if p not in ("", ".", "..")]
        if not parts:
            continue
        target = os.path.join(dest_abs, *parts)
        if not target.startswith(dest_abs + os.sep):
            continue  # traversal attempt: skip
        if name.endswith("/"):
            os.makedirs(target, exist_ok=True)
            continue
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with zf.open(info) as src, open(target, "wb") as out:
            shutil.copyfileobj(src, out)


def _extract_assets_from_phone():
    os.makedirs(ASSETS_DIR, exist_ok=True)
    try:
        out = subprocess.check_output([ADB, "shell", "pm", "path", "com.IndexEducation.Pronote"],
                                     text=True, stderr=subprocess.STDOUT)
    except Exception as e:
        print(f"  [!] pm path failed: {e}")
        if not any(st == "device" for _, st in _adb_devices()):
            print("  [!] No usable Android device connected via ADB (plug the phone in with USB debugging enabled).")
            print("  [i] Falling back to the base APK from the GitHub release.")
        return
    paths = []
    for line in out.splitlines():
        line = line.strip()
        if line.startswith("package:"):
            paths.append(line[len("package:"):].strip())
    base_path = None
    for p in paths:
        if p.endswith("base.apk"):
            base_path = p
            break
    if not base_path and paths:
        base_path = paths[0]
    if not base_path:
        print("  [!] No APK found on phone for Pronote.")
        return
    local_apk = os.path.join(ASSETS_DIR, "rebuilt.apk")
    print(f"  [*] Pulling {base_path} ...")
    subprocess.check_call([ADB, "pull", base_path, local_apk])
    # extract index.html from the pulled apk
    try:
        with zipfile.ZipFile(local_apk) as z:
            if "assets/www/index.html" in z.namelist():
                data = z.read("assets/www/index.html")
                with open(os.path.join(ASSETS_DIR, "index.html"), "wb") as f:
                    f.write(data)
            # keystore is not in apk; download if missing
    except Exception as e:
        print(f"  [!] Failed to extract index.html: {e}")

za, apks, java_home = find_tools()
src_apk = os.path.join(ASSETS_DIR, "rebuilt.apk")
idx_path = os.path.join(ASSETS_DIR, "index.html")
ks_path = os.path.join(ASSETS_DIR, "PronoteModder.jks")

# generate keystore if missing
os.makedirs(ASSETS_DIR, exist_ok=True)
if not os.path.exists(ks_path):
    jh = java_home or _find_java_home(None)
    keytool = None
    if jh:
        keytool = os.path.join(jh, "bin", "keytool.exe")
        if not os.path.exists(keytool):
            keytool = os.path.join(jh, "bin", "keytool")
    if keytool and os.path.exists(keytool):
        print("  [*] Generating keystore...")
        subprocess.check_call([keytool, "-genkeypair", "-alias", "PronoteModder",
                              "-keyalg", "RSA", "-keysize", "2048", "-validity", "10000",
                              "-keystore", ks_path, "-storepass", "nyxnyx", "-keypass", "nyxnyx",
                              "-dname", "CN=PronoteModder, OU=Dev, O=PronoteModder, L=NA, ST=NA, C=US"])
    else:
        print("  [!] keytool not found; cannot generate keystore.")

def _pin_capture_layout_id(decoded):
    """Pin res/layout/capture.xml to the resource ID the compiled code expects.

    The original Pronote APK ships WITHOUT res/layout/capture.xml (resource
    shrinker stripped it) but the CaptureActivity still inflates
    R.layout.capture from the plugin R class baked into the dex. If the rebuilt
    resource table assigns a different ID to the injected layout, the scanner
    crashes instantly with Resources$NotFoundException. We read the constant
    from the baksmali'd R class and add a <public> entry so aapt2 assigns
    exactly that ID.
    """
    import glob
    import re
    try:
        public_path = os.path.join(decoded, "res", "values", "public.xml")
        if not os.path.exists(public_path):
            return
        with open(public_path, "r", encoding="utf-8", errors="replace") as f:
            public_xml = f.read()
        if re.search(r'<public[^>]*type="layout"[^>]*name="capture"', public_xml):
            return  # layout already part of the resource table: nothing to pin

        # Which R class does CaptureActivity reference for the layout constant?
        for act in glob.glob(os.path.join(decoded, "smali*", "com", "google", "zxing",
                                          "client", "android", "CaptureActivity.smali")):
            with open(act, "r", encoding="utf-8", errors="replace") as f:
                act_src = f.read()
            m = re.search(r"L(\w[\w/$]*R\$layout);->capture:I", act_src)
            if not m:
                continue
            r_rel = m.group(1).replace("/", os.sep) + ".smali"
            r_src = None
            for r_file in glob.glob(os.path.join(decoded, "smali*", r_rel)):
                with open(r_file, "r", encoding="utf-8", errors="replace") as f:
                    r_src = f.read()
                break
            if not r_src:
                continue
            rm = re.search(r"\.field\s+(?:public\s+)?static\s+(?:final\s+)?capture:I\s*=\s*(0x[0-9a-fA-F]+)", r_src)
            if not rm:
                continue
            rid = rm.group(1)
            # Safety: do not pin if the ID is already taken by another layout
            if re.search(r'<public[^>]*type="layout"[^>]*id="' + rid + '"', public_xml):
                print(f"  [!] R$layout.capture = {rid} collides with an existing layout; skipping pin")
                return
            public_xml = public_xml.rstrip("\n") + f'\n    <public type="layout" name="capture" id="{rid}" />\n'
            with open(public_path, "w", encoding="utf-8") as f:
                f.write(public_xml)
            print(f"  [*] Pinned layout/capture -> {rid} (ID referenced by compiled CaptureActivity)")
            return
    except Exception as e:
        print(f"  [!] Could not pin capture layout ID ({e}); relying on apktool ID assignment")


def _apktool_rebuild(src, out):
    """Decompile, inject capture.xml layout (compiled, not raw), recompile."""
    import shutil
    decoded = os.path.join(BUILD_DIR, "decoded")
    if os.path.exists(decoded):
        shutil.rmtree(decoded, ignore_errors=True)
    apktool = os.path.join(DEPENDENCIES_DIR, "apktool.jar")
    jh = java_home or _find_java_home(None)
    java = _java_executable(jh)
    # decompile
    subprocess.check_call([java, "-jar", apktool, "d", src, "-o", decoded, "-f"])
    # inject layout: only ADD it when the APK does not ship one; it must go
    # through apktool so it ends up as COMPILED binary XML in the APK
    layout_dir = os.path.join(decoded, "res", "layout")
    os.makedirs(layout_dir, exist_ok=True)
    capture_src = os.path.join(BASE_DIR, "capture.xml")
    if os.path.exists(capture_src) and not os.path.exists(os.path.join(layout_dir, "capture.xml")):
        shutil.copyfile(capture_src, os.path.join(layout_dir, "capture.xml"))
        _pin_capture_layout_id(decoded)
    # recompile
    subprocess.check_call([java, "-jar", apktool, "b", decoded, "-o", out, "-f"])
    return out

if not os.path.isdir(DEPENDENCIES_DIR) or not os.path.exists(os.path.join(DEPENDENCIES_DIR, "bt")):
    print("  [*] Downloading dependencies...")
    _download("https://github.com/bleacher-cc/PronoteModder/releases/latest/download/deps.zip",
              os.path.join(PROJECT_DIR, "deps.zip"))
    with zipfile.ZipFile(os.path.join(PROJECT_DIR, "deps.zip")) as z:
        _safe_extract_zip(z, PROJECT_DIR)
    os.remove(os.path.join(PROJECT_DIR, "deps.zip"))
else:
    print("  [-] Dependencies already downloaded")

if not all(os.path.exists(p) for p in (src_apk, idx_path, ks_path)):
    print("  [*] Extracting APK from phone...")
    _extract_assets_from_phone()
    if not all(os.path.exists(p) for p in (src_apk, idx_path, ks_path)):
        print("  [*] Downloading assets...")
        _download("https://github.com/bleacher-cc/PronoteModder/releases/latest/download/assets.zip",
                  os.path.join(PROJECT_DIR, "assets.zip"))
        with zipfile.ZipFile(os.path.join(PROJECT_DIR, "assets.zip")) as z:
            _safe_extract_zip(z, PROJECT_DIR)
        os.remove(os.path.join(PROJECT_DIR, "assets.zip"))
else:
    print("  [-] Assets already downloaded")

za, apks, java_home = find_tools()
if not apks:  # apksigner is mandatory; missing zipalign falls back to _python_zipalign()
    print("ERROR: Android tools not found.")
    sys.exit(1)
if not all(os.path.exists(p) for p in (src_apk, idx_path, ks_path)):
    print("ERROR: Missing files in ./assets")
    sys.exit(1)

os.makedirs(BUILD_DIR, exist_ok=True)
# rebuild with apktool to inject missing capture.xml layout
rebuilt_fixed = os.path.join(BUILD_DIR, "rebuilt-fixed.apk")
try:
    print("  [*] Rebuilding APK with apktool (inject capture.xml)...")
    _apktool_rebuild(src_apk, rebuilt_fixed)
    src_apk = rebuilt_fixed
    with zipfile.ZipFile(src_apk) as z:
        if "assets/www/index.html" in z.namelist():
            with open(idx_path, "wb") as f:
                f.write(z.read("assets/www/index.html"))
    print("  [-] APK rebuilt")
except Exception as e:
    print(f"  [!] apktool rebuild failed: {e}; using original apk")
    print("  [!] WARNING: the QR scanner layout could not be injected (compiled); scanning may crash on this build")
print(f"  [*] Embedding {len(THEMES)} themes in the APK (default: {theme['name']}, switchable in-app)...")
iab_loader_js = build_loader_js(THEMES, theme, opts)
loader_js = build_loader_js(THEMES, theme, opts, iab_loader=iab_loader_js)
print("  [-] Themes embedded")

with open(idx_path, "r", encoding="utf-8") as f:
    idx = f.read()
tag = '  <script type="text/javascript" src="js/PronoteModder-mod.js"></script>\n'
if "js/PronoteModder-mod.js" not in idx:
    anchor = '  <script type="text/javascript" src="cordova.js"></script>'
    idx = idx.replace(anchor, tag + anchor, 1) if anchor in idx else idx.replace("<head>", "<head>\n" + tag, 1)

unsigned = os.path.join(BUILD_DIR, "patched-unsigned.apk")
aligned = os.path.join(BUILD_DIR, "aligned.apk")
signed = os.path.join(BUILD_DIR, "pronote-custom.apk")

# NOTE: res/layout/capture.xml is deliberately NOT injected here.
# The compiled (binary AXML) layout is already inside the APK from the apktool
# rebuild step. Overwriting it with the raw text XML from scripts/capture.xml
# would ship an INVALID resource (resources must be binary-compiled AXML) and
# made the QR scanner activity crash instantly with InflateException whenever
# the camera was opened (see git history: "app instant crashing when camera is
# authorized and used").
new_files = {
    "assets/www/js/PronoteModder-mod.js": loader_js.encode("utf-8"),
    "assets/www/index.html": idx.encode("utf-8"),
}
with zipfile.ZipFile(src_apk, "r") as zin, zipfile.ZipFile(unsigned, "w") as zout:
    existing = {item.filename for item in zin.infolist()}
    for item in zin.infolist():
        if item.filename == "assets/www/js/nyx-mod.js":
            continue  # replaced by PronoteModder-mod.js
        data = new_files[item.filename] if item.filename in new_files else zin.read(item.filename)
        zi = zipfile.ZipInfo(item.filename, date_time=item.date_time)
        zi.compress_type = zipfile.ZIP_DEFLATED if item.compress_type == zipfile.ZIP_DEFLATED else zipfile.ZIP_STORED
        zi.external_attr = item.external_attr
        zout.writestr(zi, data)
    for name, data in new_files.items():
        if name not in existing:
            zi = zipfile.ZipInfo(name, date_time=(2024, 1, 1, 0, 0, 0))
            zi.compress_type = zipfile.ZIP_DEFLATED
            zout.writestr(zi, data)
print("  [*] Building APK")
if za:
    subprocess.check_call([za, "-f", "-p", "4", unsigned, aligned])
else:
    print("  [*] zipalign binary not found; using built-in python zipalign (-f -p 4)")
    _python_zipalign(unsigned, aligned)
print("  [-] APK Builded")
env = os.environ.copy()
if java_home:
    env["JAVA_HOME"] = java_home
print("  [*] Signing APK...")
if str(apks).endswith(".jar"):
    subprocess.check_call([_java_executable(java_home), "-jar", apks,
                           "sign", "--ks", ks_path, "--ks-key-alias", "PronoteModder",
                           "--ks-pass", "pass:nyxnyx", "--key-pass", "pass:nyxnyx",
                           "--out", signed, aligned], env=env)
else:
    subprocess.check_call([apks, "sign", "--ks", ks_path, "--ks-key-alias", "PronoteModder",
                          "--ks-pass", "pass:nyxnyx", "--key-pass", "pass:nyxnyx",
                          "--out", signed, aligned], env=env)

pass
print("  [-] APK signed")
print()
print("  [+] Build successful in -> ", signed)
print()

# --- install / launch on the phone (unless --no-install) ---
if any(a in sys.argv[1:] for a in ("-n", "--no-install")):
    print("  [i] Automatic install skipped (--no-install).")
    print(f"  [i] Your APK is ready: {signed}")
    print()
    sys.exit(0)

print("  [*] Installing on phone via ADB...")
print()
try:
    try:
        subprocess.call([ADB, "start-server"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass
    print("  [i] Waiting for a phone (plug it in / accept the USB debugging dialog)...")
    serial, devs = _adb_wait_device()
    if serial is None:
        print("  [!] No usable device connected via ADB - skipping automatic install.")
        for s, st in devs:
            if st == "unauthorized":
                print(f"  [!] Device {s}: UNAUTHORIZED - accept the 'Allow USB debugging?' dialog on the phone, then re-run.")
            elif st == "offline":
                print(f"  [!] Device {s}: offline - unlock the phone screen and replug the USB cable.")
        if not devs:
            print("  [!] No phone showed up. Connect it with USB debugging enabled and re-run this script,")
            print("      or install the APK on the phone manually:")
        print(f"  [i] Your APK is ready: {signed}")
        print(f"  [i] Manual install once the phone is connected: adb install -r \"{signed}\"")
        print("  [i] ...or copy the APK to the phone storage and open it (allow 'install unknown apps').")
        print()
        print("  [-] Build finished (automatic install skipped: no phone connected).")
        sys.exit(0)
    print(f"  [*] Installing on {serial} ...")
    try:
        out = subprocess.check_output([ADB, "-s", serial, "install", "-r", signed],
                                      text=True, stderr=subprocess.STDOUT, timeout=600)
        print(out.strip())
    except subprocess.CalledProcessError as e:
        msg = (e.output or "") + (e.stderr or "")
        print(msg.strip())
        if "INSTALL_FAILED_UPDATE_INCOMPATIBLE" in msg:
            print("  [!] Signature mismatch: the existing Pronote is signed differently.")
            print("  [!] Replacing it requires uninstalling first - ALL Pronote data on the phone will be lost.")
            try:
                ans = input("  [?] Uninstall and reinstall anyway? [y/N] -> ").strip().lower()
            except EOFError:
                ans = ""
            if ans in ("y", "yes"):
                subprocess.call([ADB, "-s", serial, "uninstall", "com.IndexEducation.Pronote"],
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                out = subprocess.check_output([ADB, "-s", serial, "install", signed],
                                              text=True, stderr=subprocess.STDOUT, timeout=600)
                print(out.strip())
            else:
                print("  [!] Kept the existing install - wiping nothing.")
                print(f"  [i] Your APK is ready: {signed}")
                print(f"  [i] Manual install if you accept the data loss: adb install -r \"{signed}\"")
                sys.exit(1)
        else:
            print("  [!] ADB install failed (see adb output above).")
            print(f"  [i] Manual install: adb install -r \"{signed}\"")
            sys.exit(1)
    subprocess.call([ADB, "-s", serial, "shell", "monkey", "-p", "com.IndexEducation.Pronote",
                     "-c", "android.intent.category.LAUNCHER", "1"],
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print("  LAUNCHED")
    print()
    print("  [-] Installation and Launching successful !")
except KeyboardInterrupt:
    print()
    print("  [!] Install cancelled - your built APK stays at:", signed)
