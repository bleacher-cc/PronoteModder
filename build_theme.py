#!/usr/bin/env python3
import os, sys, subprocess, time, zipfile

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
import pronote_modder as pm

theme_id = sys.argv[1] if len(sys.argv) > 1 else "pink"
theme = next(t for t in pm.THEMES if t["id"] == theme_id)
opts = {k: True for k in pm.PronoteModderApp.__init__.__code__.co_consts if False} if False else {
    "hide_profile": True, "color_grades": True, "hide_banner": True, "hide_widgets": True,
    "hide_footer": True, "compact_header": True, "clean_sidebar": True, "fast_anim": True,
    "arrow_labels": True, "kill_telemetry": True,
}

za, apks, java_home = pm.find_tools()
assert za and apks, "tools not found"
src_apk = os.path.join(pm.ASSETS_DIR, "rebuilt.apk")
idx_path = os.path.join(pm.ASSETS_DIR, "index.html")
ks_path = os.path.join(pm.ASSETS_DIR, "PronoteModder.jks")
assert all(os.path.exists(p) for p in (src_apk, idx_path, ks_path))

os.makedirs(pm.BUILD_DIR, exist_ok=True)
inject_js = pm.generate_inject_js(theme, opts)
loader_js = pm.build_loader_js(inject_js, theme["bg"], opts["kill_telemetry"])

with open(idx_path, "r", encoding="utf-8") as f:
    idx = f.read()
tag = '  <script type="text/javascript" src="js/PronoteModder-mod.js"></script>\n'
if "js/PronoteModder-mod.js" not in idx:
    anchor = '  <script type="text/javascript" src="cordova.js"></script>'
    idx = idx.replace(anchor, tag + anchor, 1) if anchor in idx else idx.replace("<head>", "<head>\n" + tag, 1)

unsigned = os.path.join(pm.BUILD_DIR, "patched-unsigned.apk")
aligned = os.path.join(pm.BUILD_DIR, "aligned.apk")
signed = os.path.join(pm.BUILD_DIR, "pronote-custom.apk")

new_files = {
    "assets/www/js/PronoteModder-mod.js": loader_js.encode("utf-8"),
    "assets/www/index.html": idx.encode("utf-8"),
}
with zipfile.ZipFile(src_apk, "r") as zin, zipfile.ZipFile(unsigned, "w") as zout:
    for item in zin.infolist():
        data = new_files[item.filename] if item.filename in new_files else zin.read(item.filename)
        zi = zipfile.ZipInfo(item.filename, date_time=item.date_time)
        zi.compress_type = zipfile.ZIP_DEFLATED if item.compress_type == zipfile.ZIP_DEFLATED else zipfile.ZIP_STORED
        zi.external_attr = item.external_attr
        zout.writestr(zi, data)

subprocess.check_call([za, "-f", "-p", "4", unsigned, aligned])
env = os.environ.copy()
if java_home:
    env["JAVA_HOME"] = java_home
subprocess.check_call([apks, "sign", "--ks", ks_path, "--ks-key-alias", "PronoteModder",
                      "--ks-pass", "pass:nyxnyx", "--key-pass", "pass:nyxnyx",
                      "--out", signed, aligned], env=env)

print("BUILD OK:", signed)
out = subprocess.check_output([pm.ADB, "install", "-r", signed], text=True, stderr=subprocess.STDOUT)
print(out.strip())
subprocess.call([pm.ADB, "shell", "monkey", "-p", "com.IndexEducation.Pronote", "-c", "android.intent.category.LAUNCHER", "1"])
print("LAUNCHED")
