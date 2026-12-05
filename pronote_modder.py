#!/usr/bin/env python3
"""
PronoteModder - Interface graphique pour personnaliser et installer Pronote Mobile via ADB.
Aucune dépendance externe requise (utilise uniquement la bibliothèque standard Python + tkinter).
"""

import subprocess
import sys

# --- Auto-install missing Python libraries ---
_REQUIRED_PACKAGES = []  # add package names here if needed

def _ensure_package(pkg):
    try:
        __import__(pkg)
    except ImportError:
        print(f"[bootstrap] Installing missing package: {pkg}")
        subprocess.check_call([sys.executable, "-m", "pip", "install", pkg])

for _pkg in _REQUIRED_PACKAGES:
    _ensure_package(_pkg)

try:
    import tkinter
except ImportError:
    print("[bootstrap] tkinter not found; attempting to install tk...")
    _ensure_package("tk")

import json
import os
import subprocess
import threading
import tkinter as tk
from tkinter import ttk, messagebox
import zipfile

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
BUILD_DIR = os.path.join(BASE_DIR, "build")
DEPENDENCIES_DIR = os.path.join(BASE_DIR, "dependencies")

THEMES = [
    {
        "id": "gray",
        "name": "Gray Neutral (Graphite)",
        "bg": "#181818",
        "surface": "#222222",
        "header": "#383838",
        "sidebar": "#1c1c1c",
        "accent": "#9a9aa0",
        "tint": None,  # pure grayscale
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
        "tint": [0.76, 1.15, 0.86],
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


def find_tools():
    """Locate Android build tools (zipalign, apksigner, java) across dependencies, SDKs and PATH."""
    # 1) Prefer bundled dependencies (bt/android-15 layout)
    for root in (DEPENDENCIES_DIR, os.path.join(BASE_DIR, "tools")):
        za = os.path.join(root, "bt", "android-15", "zipalign.exe")
        apks = os.path.join(root, "bt", "android-15", "apksigner.bat")
        if os.path.exists(za) and os.path.exists(apks):
            jre_dir = os.path.join(root, "jre")
            java_home = _find_java_home(jre_dir)
            return za, apks, java_home

    # 2) Standard Android SDK layout: build-tools/<version>/
    for root in _candidate_sdk_roots():
        bt_dir = os.path.join(root, "build-tools")
        if not os.path.isdir(bt_dir):
            continue
        versions = sorted(os.listdir(bt_dir), reverse=True)
        for v in versions:
            d = os.path.join(bt_dir, v)
            za = os.path.join(d, "zipalign.exe")
            apks = os.path.join(d, "apksigner.bat")
            if not os.path.exists(apks):
                apks = os.path.join(d, "apksigner")
            if os.path.exists(za) and os.path.exists(apks):
                java_home = _find_java_home(None)
                return za, apks, java_home

    # 3) PATH fallback
    za = _which("zipalign.exe") or _which("zipalign")
    apks = _which("apksigner.bat") or _which("apksigner")
    if za and apks:
        return za, apks, _find_java_home(None)
    return None, None, None


def _which(name):
    for part in os.environ.get("PATH", "").split(os.pathsep):
        p = os.path.join(part, name)
        if os.path.exists(p):
            return p
    return None


def _find_java_home(preferred_dir=None):
    if preferred_dir and os.path.isdir(preferred_dir):
        for d in sorted(os.listdir(preferred_dir), reverse=True):
            p = os.path.join(preferred_dir, d)
            if os.path.isdir(p) and os.path.exists(os.path.join(p, "bin", "java.exe")):
                return p
    # JAVA_HOME
    jh = os.environ.get("JAVA_HOME")
    if jh and os.path.exists(os.path.join(jh, "bin", "java.exe")):
        return jh
    # dependencies/jre
    jre_dir = os.path.join(DEPENDENCIES_DIR, "jre")
    if os.path.isdir(jre_dir):
        for d in sorted(os.listdir(jre_dir), reverse=True):
            p = os.path.join(jre_dir, d)
            if os.path.isdir(p) and os.path.exists(os.path.join(p, "bin", "java.exe")):
                return p
    # PATH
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
            f"'.PronoteModder-side-actions{{display:flex !important;flex-direction:column !important;padding:8px 10px 14px !important;gap:2px !important;border-top:1px solid rgba(255,255,255,.07) !important;flex-shrink:0 !important;background:{bg} !important;}}',",
            "'.PronoteModder-side-act{display:flex !important;align-items:center !important;gap:12px !important;width:100% !important;padding:10px 10px !important;border:0 !important;background:transparent !important;color:#e4e4e8 !important;font-size:14px !important;font-weight:500 !important;text-align:left !important;border-radius:8px !important;cursor:pointer !important;}',",
            "'.PronoteModder-side-act svg{width:19px !important;height:19px !important;flex-shrink:0 !important;}',",
            "'.PronoteModder-side-act.PronoteModder-danger{color:#e06666 !important;}',",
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
      act.appendChild(makeBtn('', notifSvg, 'Notifications', function () {{ return bc && bc.querySelectorAll('.notifs-conteneur [role="button"], .notifs-conteneur i')[0]; }}));
      act.appendChild(makeBtn('', contactSvg, 'Contact', function () {{ return bc && bc.querySelectorAll('.notifs-conteneur [role="button"], .notifs-conteneur i')[1]; }}));
      act.appendChild(makeBtn('PronoteModder-danger', logoutSvg, 'Disconnect', function () {{ return bc && bc.querySelector('.cta-mobile-conteneur [role="button"], .cta-mobile-conteneur i'); }}));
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
    }} finally {{ running = false; }}
  }}
  window.__PronoteModderRefresh = refresh;

  function scheduleRefresh () {{
    if (running || queued) return;
    queued = true;
    Promise.resolve().then(function () {{ queued = false; refresh(); }});
  }}

  function boot () {{
    refresh();
    try {{ new MutationObserver(scheduleRefresh).observe(document.documentElement, {{ childList: true, subtree: true }}); }} catch (e) {{ }}
  }}
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
}})();
"""


def build_loader_js(inject_src, bg_color, kill_telemetry):
    """Wrap the injected script in the Cordova InAppBrowser loader."""
    telem_block = ""
    if kill_telemetry:
        telem_block = """
  try {
    if (window.FCMHMSPlugin) {
      FCMHMSPlugin.initPerformance = function (ok) { try { ok && ok(); } catch (e) {} };
    }
  } catch (e) {}"""

    return f"""(function () {{
  var INJECT = {json.dumps(inject_src)};
  function applyLocal () {{
    try {{
      var s = document.createElement('script');
      s.textContent = INJECT;
      (document.head || document.documentElement).appendChild(s);
      s.parentNode.removeChild(s);
    }} catch (e) {{ }}
  }}
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', applyLocal);
  else applyLocal();

  function hookIAB () {{
    if (!window.cordova || !cordova.InAppBrowser) return;
    var iab = cordova.InAppBrowser;
    if (!iab.open || iab.open.__PronoteModderWrapped) return;
    var orig = iab.open;
    var wrapped = function () {{
      var ref = orig.apply(this, arguments);
      try {{
        if (ref && ref.addEventListener) {{
          ref.addEventListener('loadstart', function () {{
            try {{ ref.insertCSS({{ code: 'html,body{{background-color:{bg_color} !important;background-image:none !important;}}' }}); }} catch (e) {{ }}
          }});
          ref.addEventListener('loadstop', function () {{
            try {{ ref.executeScript({{ code: INJECT }}); }} catch (e) {{ }}
          }});
        }}
      }} catch (e) {{ }}
      return ref;
    }};
    wrapped.__PronoteModderWrapped = true;
    iab.open = wrapped;
  }}

  document.addEventListener('deviceready', function () {{
    hookIAB();{telem_block}
  }}, false);

  var tries = 0;
  var poll = setInterval(function () {{
    hookIAB();
    if (++tries > 600) clearInterval(poll);
  }}, 100);
}})();
"""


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


class PronoteModderApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Pronote Modder — Customization & ADB Deployment")
        self.geometry("760x740")
        self.configure(bg="#181818")
        self.resizable(True, True)

        self.selected_theme = tk.StringVar(value=THEMES[0]["id"])
        self.opts = {
            "hide_profile": tk.BooleanVar(value=True),
            "color_grades": tk.BooleanVar(value=True),
            "hide_banner": tk.BooleanVar(value=True),
            "hide_widgets": tk.BooleanVar(value=True),
            "hide_footer": tk.BooleanVar(value=True),
            "compact_header": tk.BooleanVar(value=True),
            "clean_sidebar": tk.BooleanVar(value=True),
            "fast_anim": tk.BooleanVar(value=True),
            "arrow_labels": tk.BooleanVar(value=True),
            "kill_telemetry": tk.BooleanVar(value=True),
        }

        self._build_ui()
        self.refresh_adb()

    def _build_ui(self):
        pad = {"padx": 14, "pady": 6}

        # Header
        hdr = tk.Frame(self, bg="#242424", pady=10, padx=14)
        hdr.pack(fill="x")
        tk.Label(hdr, text="Pronote Modder", font=("Segoe UI", 16, "bold"), bg="#242424", fg="#f1f1f3").pack(side="left")
        self.adb_label = tk.Label(hdr, text="ADB: checking...", font=("Segoe UI", 10), bg="#242424", fg="#9a9aa0")
        self.adb_label.pack(side="right", padx=(0, 8))
        tk.Button(hdr, text="Refresh ADB", command=self.refresh_adb, bg="#383838", fg="#f1f1f3", relief="flat", padx=10, pady=4).pack(side="right", padx=6)

        body = tk.Frame(self, bg="#181818")
        body.pack(fill="both", expand=True, **pad)
        body.columnconfigure(0, weight=1)
        body.columnconfigure(1, weight=1)

        # Left column: Themes
        left = tk.LabelFrame(body, text=" Theme choice ", font=("Segoe UI", 11, "bold"), bg="#1e1e1e", fg="#e4e4e8", padx=10, pady=8)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 8), pady=4)

        for t in THEMES:
            row = tk.Frame(left, bg="#1e1e1e")
            row.pack(fill="x", pady=3)
            swatch = tk.Label(row, text="  ", bg=t["header"], width=3, relief="solid", bd=1)
            swatch.pack(side="left", padx=(2, 8))
            rb = tk.Radiobutton(
                row,
                text=t["name"],
                variable=self.selected_theme,
                value=t["id"],
                bg="#1e1e1e",
                fg="#e4e4e8",
                selectcolor="#2c2c2c",
                activebackground="#1e1e1e",
                activeforeground="#ffffff",
                font=("Segoe UI", 10),
                anchor="w",
            )
            rb.pack(side="left", fill="x", expand=True)

        # Right column: Checkboxes
        right = tk.LabelFrame(body, text=" Options & Modifications ", font=("Segoe UI", 11, "bold"), bg="#1e1e1e", fg="#e4e4e8", padx=10, pady=8)
        right.grid(row=0, column=1, sticky="nsew", padx=(8, 0), pady=4)

        labels = [
            ("hide_profile", "Hide profile photo (neutral silhouette)"),
            ("color_grades", "Color-coded grades (green / orange / red)"),
            ("hide_banner", "Hide 'Right to disconnect' banner"),
            ("hide_widgets", "Hide Pense-bete & 'Upcoming work' / 'View all'"),
            ("hide_footer", "Hide Index Éducation legal footer"),
            ("compact_header", "Compact header (52px) + larger Home/Menu icons"),
            ("clean_sidebar", "Clean sidebar (Notifications, Contact, Disconnect)"),
            ("fast_anim", "Fast animations (120ms, zero color flash)"),
            ("arrow_labels", "Replace 'moyenne :' with 'moyenne ->'"),
            ("kill_telemetry", "Disable Firebase / HMS telemetry"),
        ]
        for key, text in labels:
            cb = tk.Checkbutton(
                right,
                text=text,
                variable=self.opts[key],
                bg="#1e1e1e",
                fg="#e4e4e8",
                selectcolor="#2c2c2c",
                activebackground="#1e1e1e",
                activeforeground="#ffffff",
                font=("Segoe UI", 10),
                anchor="w",
            )
            cb.pack(fill="x", pady=3)

        # Action buttons
        btns = tk.Frame(self, bg="#181818")
        btns.pack(fill="x", padx=14, pady=6)
        self.install_btn = tk.Button(
            btns,
            text="Build, Sign & Install on phone (ADB)",
            command=self.start_install,
            bg="#2d6cdf",
            fg="#ffffff",
            font=("Segoe UI", 11, "bold"),
            relief="flat",
            padx=14,
            pady=8,
        )
        self.install_btn.pack(side="left", fill="x", expand=True)

        # Log console
        self.log_box = tk.Text(self, height=9, bg="#121212", fg="#b9bac0", font=("Consolas", 9), relief="flat", padx=8, pady=6)
        self.log_box.pack(fill="both", expand=False, padx=14, pady=(0, 12))

    def log(self, msg):
        self.log_box.insert("end", msg + "\n")
        self.log_box.see("end")

    def refresh_adb(self):
        try:
            out = subprocess.check_output([ADB, "devices"], text=True, stderr=subprocess.STDOUT)
            devs = [l.split()[0] for l in out.splitlines()[1:] if "\tdevice" in l]
            if devs:
                self.adb_label.config(text=f"Connected: {devs[0]}", fg="#57c777")
                self.log(f"[ADB] Device detected: {', '.join(devs)}")
            else:
                self.adb_label.config(text="No ADB device", fg="#e06060")
                self.log("[ADB] No device detected. Check the USB cable and USB debugging.")
        except Exception as e:
            self.adb_label.config(text="ADB not found", fg="#e06060")
            self.log(f"[ADB] Error : {e}")

    def start_install(self):
        self.install_btn.config(state="disabled")
        threading.Thread(target=self._run_build_and_install, daemon=True).start()

    def _run_build_and_install(self):
        try:
            theme = next(t for t in THEMES if t["id"] == self.selected_theme.get())
            opts = {k: v.get() for k, v in self.opts.items()}
            self.after(0, self.log, f"[BUILD] Theme selected : {theme['name']}")

            za, apks, java_home = find_tools()
            if not za or not apks:
                raise RuntimeError("Android tools (zipalign / apksigner) not found in ./dependencies (or ./tools).")

            src_apk = os.path.join(ASSETS_DIR, "rebuilt.apk")
            idx_path = os.path.join(ASSETS_DIR, "index.html")
            ks_path = os.path.join(ASSETS_DIR, "PronoteModder.jks")
            if not all(os.path.exists(p) for p in (src_apk, idx_path, ks_path)):
                raise RuntimeError("Missing files in ./assets (rebuilt.apk, index.html, PronoteModder.jks).")

            os.makedirs(BUILD_DIR, exist_ok=True)
            inject_js = generate_inject_js(theme, opts)
            loader_js = build_loader_js(inject_js, theme["bg"], opts["kill_telemetry"])

            with open(idx_path, "r", encoding="utf-8") as f:
                idx = f.read()
            tag = '  <script type="text/javascript" src="js/PronoteModder-mod.js"></script>\n'
            if "js/PronoteModder-mod.js" not in idx:
                anchor = '  <script type="text/javascript" src="cordova.js"></script>'
                idx = idx.replace(anchor, tag + anchor, 1) if anchor in idx else idx.replace("<head>", "<head>\n" + tag, 1)

            unsigned_apk = os.path.join(BUILD_DIR, "patched-unsigned.apk")
            aligned_apk = os.path.join(BUILD_DIR, "aligned.apk")
            signed_apk = os.path.join(BUILD_DIR, "pronote-custom.apk")

            new_files = {
                "assets/www/js/PronoteModder-mod.js": loader_js.encode("utf-8"),
                "assets/www/index.html": idx.encode("utf-8"),
            }
            with zipfile.ZipFile(src_apk, "r") as zin, zipfile.ZipFile(unsigned_apk, "w") as zout:
                for item in zin.infolist():
                    data = new_files[item.filename] if item.filename in new_files else zin.read(item.filename)
                    zi = zipfile.ZipInfo(item.filename, date_time=item.date_time)
                    zi.compress_type = zipfile.ZIP_DEFLATED if item.compress_type == zipfile.ZIP_DEFLATED else zipfile.ZIP_STORED
                    zi.external_attr = item.external_attr
                    zout.writestr(zi, data)

            self.after(0, self.log, "[BUILD] Zipalign...")
            subprocess.check_call([za, "-f", "-p", "4", unsigned_apk, aligned_apk])

            self.after(0, self.log, "[BUILD] Signing APK...")
            env = os.environ.copy()
            if java_home:
                env["JAVA_HOME"] = java_home
            subprocess.check_call([
                apks, "sign",
                "--ks", ks_path,
                "--ks-key-alias", "PronoteModder",
                "--ks-pass", "pass:nyxnyx",
                "--key-pass", "pass:nyxnyx",
                "--out", signed_apk,
                aligned_apk,
            ], env=env)

            self.after(0, self.log, "[ADB] Installing on phone (adb install -r)...")
            out = subprocess.check_output([ADB, "install", "-r", signed_apk], text=True, stderr=subprocess.STDOUT)
            self.after(0, self.log, f"[ADB] {out.strip()}")

            subprocess.call([ADB, "shell", "monkey", "-p", "com.IndexEducation.Pronote", "-c", "android.intent.category.LAUNCHER", "1"])
            self.after(0, self.log, "[OK] Pronote updated and relaunched on phone!")
        except Exception as e:
            self.after(0, self.log, f"[ERROR] {e}")
            self.after(0, messagebox.showerror, "Error", str(e))
        finally:
            self.after(0, lambda: self.install_btn.config(state="normal"))


if __name__ == "__main__":
    app = PronoteModderApp()
    app.mainloop()
