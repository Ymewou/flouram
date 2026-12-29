#!/usr/bin/env python3
"""Turns a clean checkout of DrKLO/Telegram into flouram. Usage: flouram_patch.py <telegram_dir>"""
import os, re, sys, shutil, pathlib, colorsys

here = pathlib.Path(__file__).resolve().parent
root = pathlib.Path(sys.argv[1]).resolve()
main = root / "TMessagesProj/src/main"
res = main / "res"

def sub(path, old, new, regex=False, required=True):
    p = root / path
    text = p.read_text(encoding="utf-8")
    out, n = re.subn(old if regex else re.escape(old), new if regex else (lambda m: new), text)
    if required and not n:
        sys.exit(f"flouram: not found in {path}: {old}")
    p.write_text(out, encoding="utf-8")

api_id = os.environ.get("TG_API_ID", "").strip()
api_hash = os.environ.get("TG_API_HASH", "").strip()
if not api_id.isdigit() or not re.fullmatch(r"[0-9a-f]{32}", api_hash):
    sys.exit("flouram: add the TG_API_ID and TG_API_HASH secrets (my.telegram.org)")

# own API keys; features that only work for the official app are switched off
bv = "TMessagesProj/src/main/java/org/telegram/messenger/BuildVars.java"
sub(bv, r"APP_ID = \d+;", f"APP_ID = {api_id};", True)
sub(bv, r'APP_HASH = "\w+";', f'APP_HASH = "{api_hash}";', True)
for flag, val in (("SUPPORTS_PASSKEYS", "false"), ("SUPPORTS_FPNV", "false"),
                  ("CHECK_UPDATES", "false"), ("IS_BILLING_UNAVAILABLE", "true")):
    sub(bv, rf"boolean {flag} = \w+;", f"boolean {flag} = {val};", True)

# package name, arm64 only
sub("gradle.properties", "APP_PACKAGE=org.telegram.messenger", "APP_PACKAGE=app.flouram")
sub("TMessagesProj_App/google-services.json", '"org.telegram.messenger', '"app.flouram')
sub("TMessagesProj_App/build.gradle", 'abiFilters "armeabi-v7a", "arm64-v8a", "x86", "x86_64"', 'abiFilters "arm64-v8a"')

# separate contacts account, so the official app can stay installed
java = "TMessagesProj/src/main/java/org/telegram/messenger/"
sub(java + "ContactsController.java", r'(getAccountsByType\(|new Account\(""[^;]*?, )"org\.telegram\.messenger"', r'\1"app.flouram"', True)
for f in ("auth.xml", "sync_contacts.xml"):
    sub(f"TMessagesProj/src/main/res/xml/{f}", 'accountType="org.telegram.messenger"', 'accountType="app.flouram"')
sub("TMessagesProj/src/main/res/xml/auth_menu.xml", 'targetPackage="org.telegram.messenger"', 'targetPackage="app.flouram"')

# name
strings = "TMessagesProj/src/main/res/values/strings.xml"
sub(strings, '<string name="AppName">Telegram</string>', '<string name="AppName">flouram</string>')
sub(strings, '<string name="AppNameBeta">Telegram Beta</string>', '<string name="AppNameBeta">flouram beta</string>')

# icons and splash
nodpi = res / "drawable-nodpi"
for src, dst in (("icon_background", "flouram_bg"), ("icon_foreground", "flouram_fg"),
                 ("icon_mono", "flouram_mono"), ("splash", "flouram_splash")):
    shutil.copy(here / f"{src}.png", nodpi / f"{dst}.png")
adaptive = """<?xml version="1.0" encoding="utf-8"?>
<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">
    <background android:drawable="@drawable/flouram_bg" />
    <foreground android:drawable="@drawable/flouram_fg" />
    <monochrome android:drawable="@drawable/flouram_mono" />
</adaptive-icon>
"""
for name in ("ic_launcher", "ic_launcher_round"):
    (res / f"mipmap-anydpi-v26/{name}.xml").write_text(adaptive)
    for png in res.glob(f"mipmap-*/{name}.png"):
        shutil.copy(here / "avatar.png", png)  # pre-Android 8
lic = "TMessagesProj/src/main/java/org/telegram/ui/LauncherIconController.java"
sub(lic, "R.drawable.icon_background_sa, R.mipmap.icon_foreground_sa", "R.drawable.flouram_bg, R.drawable.flouram_fg")
for folder in ("values-v31", "values-night"):
    f = f"TMessagesProj/src/main/res/{folder}/styles.xml"
    sub(f, "@drawable/tg_splash_320", "@drawable/flouram_splash")
    sub(f, r'(windowSplashScreenBackground">)[^<]+', r"\g<1>#4B2869", True)

# notification icon: ours instead of the Telegram plane
for old in res.glob("drawable*/notification.webp"):
    old.unlink()
shutil.copy(here / "notification.png", res / "drawable-xxhdpi/notification.png")

# built-in snow over the whole app
(main / "java/org/telegram/ui/Components/FlouramSnowView.java").write_text("""package org.telegram.ui.Components;

import android.content.Context;
import android.graphics.Canvas;
import android.view.View;

import org.telegram.messenger.LiteMode;
import org.telegram.messenger.MessagesController;

public class FlouramSnowView extends View {
    private static java.lang.ref.WeakReference<FlouramSnowView> current;
    private SnowflakesEffect effect;

    public FlouramSnowView(Context context) {
        super(context);
        current = new java.lang.ref.WeakReference<>(this);
    }

    public static boolean isOn() {
        return MessagesController.getGlobalMainSettings().getBoolean("flouram_snow", false);
    }

    public static void toggle() {
        MessagesController.getGlobalMainSettings().edit().putBoolean("flouram_snow", !isOn()).apply();
        FlouramSnowView view = current == null ? null : current.get();
        if (view != null) view.invalidate();
    }

    @Override
    protected void onDraw(Canvas canvas) {
        if (!isOn() || !LiteMode.isEnabled(LiteMode.FLAG_CHAT_BACKGROUND)) {
            effect = null;
            return;
        }
        if (effect == null) {
            effect = new SnowflakesEffect(1);
            effect.setForcedColor(0xFFC9B6F2);
        }
        effect.onDraw(this, canvas);
        postInvalidateOnAnimation();
    }
}
""", encoding="utf-8")
launch = "TMessagesProj/src/main/java/org/telegram/ui/LaunchActivity.java"
anchor = "frameLayout.addView(bottomSheetTabsOverlay = new BottomSheetTabsOverlay(this));"
sub(launch, anchor, anchor + "\n        frameLayout.addView(new org.telegram.ui.Components.FlouramSnowView(this));")

# plum theme, made from the stock Night theme
def plum(match):
    v = int(match.group(2)) & 0xffffffff
    a, r, g, b = v >> 24, (v >> 16) & 255, (v >> 8) & 255, v & 255
    h, l, s = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
    if s < 0.15 and l < 0.5:
        h, s = 0.77, 0.30
    elif 0.45 <= h <= 0.72:
        h = 0.76
    r, g, b = (round(c * 255) for c in colorsys.hls_to_rgb(h, l, s))
    n = (a << 24) | (r << 16) | (g << 8) | b
    return f"{match.group(1)}={n - (1 << 32) if n >= 1 << 31 else n}"
night = (main / "assets/night.attheme").read_text(encoding="utf-8")
(main / "assets/flouram.attheme").write_text(re.sub(r"(?m)^(\w+)=(-?\d+)$", plum, night), encoding="utf-8")
theme = "TMessagesProj/src/main/java/org/telegram/ui/ActionBar/Theme.java"
anchor = 'String themesString = themeConfig.getString("themes2", null);'
sub(theme, anchor, """themeInfo = new ThemeInfo();
        themeInfo.name = "Flouram";
        themeInfo.assetName = "flouram.attheme";
        themeInfo.previewBackgroundColor = 0xff2e1b45;
        themeInfo.previewInColor = 0xff4a3366;
        themeInfo.previewOutColor = 0xff9d6fe0;
        themeInfo.sortIndex = 6;
        themes.add(themeInfo);
        themesDict.put("Flouram", themeInfo);

        """ + anchor)

# two switches in Chat Settings
ta = "TMessagesProj/src/main/java/org/telegram/ui/ThemeActivity.java"
sub(ta, "private int directShareRow;", "private int directShareRow;\n    private int flouramSnowRow;\n    private int flouramThemeRow;")
sub(ta, "directShareRow = -1;", "directShareRow = -1;\n        flouramSnowRow = -1;\n        flouramThemeRow = -1;")
sub(ta, "directShareRow = rowCount++;", "flouramSnowRow = rowCount++;\n            flouramThemeRow = rowCount++;\n            directShareRow = rowCount++;")
sub(ta, r"\} else if \(position == directShareRow\) \{(\s+)SharedConfig\.toggleDirectShare\(\);",
    r"""} else if (position == flouramSnowRow) {
                org.telegram.ui.Components.FlouramSnowView.toggle();
                if (view instanceof TextCheckCell) {
                    ((TextCheckCell) view).setChecked(org.telegram.ui.Components.FlouramSnowView.isOn());
                }
            } else if (position == flouramThemeRow) {
                boolean on = "Flouram".equals(Theme.getActiveTheme().name);
                android.content.SharedPreferences prefs = org.telegram.messenger.MessagesController.getGlobalMainSettings();
                if (!on) prefs.edit().putString("flouram_prev_theme", Theme.getActiveTheme().getKey()).apply();
                Theme.ThemeInfo next = Theme.getTheme(on ? prefs.getString("flouram_prev_theme", "Blue") : "Flouram");
                if (next == null) next = Theme.getTheme("Blue");
                NotificationCenter.getGlobalInstance().postNotificationName(NotificationCenter.needSetDayNightTheme, next, false, null, -1);
                if (view instanceof TextCheckCell) {
                    ((TextCheckCell) view).setChecked(!on);
                }
            } else if (position == directShareRow) {\1SharedConfig.toggleDirectShare();""", True)
sub(ta, r"\} else if \(position == directShareRow\) \{(\s+)textCheckCell",
    r"""} else if (position == flouramSnowRow) {
                        textCheckCell.setTextAndCheck("Снег flouram", org.telegram.ui.Components.FlouramSnowView.isOn(), true);
                    } else if (position == flouramThemeRow) {
                        textCheckCell.setTextAndCheck("Сливовая тема flouram", "Flouram".equals(Theme.getActiveTheme().name), true);
                    } else if (position == directShareRow) {\1textCheckCell""", True)
sub(ta, "position == directShareRow || position == pauseOnMediaRow", "position == flouramSnowRow || position == flouramThemeRow || position == directShareRow || position == pauseOnMediaRow")

# gift bubbles around the avatar: off by default, switchable
gv = "TMessagesProj/src/main/java/org/telegram/ui/Stars/ProfileGiftsView.java"
pref = 'MessagesController.getGlobalMainSettings().getBoolean("flouram_bubbles", false)'
sub(gv, "private boolean bubbles = BUBBLES_SUPPORTED;", f"private boolean bubbles = BUBBLES_SUPPORTED && {pref};")
sub(gv, "bubbles = BUBBLES_SUPPORTED && enabled;", f"bubbles = BUBBLES_SUPPORTED && enabled && {pref};")
sub(ta, "private int flouramSnowRow;", "private int flouramSnowRow;\n    private int flouramBubblesRow;")
sub(ta, "flouramSnowRow = -1;", "flouramSnowRow = -1;\n        flouramBubblesRow = -1;")
sub(ta, "flouramSnowRow = rowCount++;", "flouramSnowRow = rowCount++;\n            flouramBubblesRow = rowCount++;")
sub(ta, "} else if (position == flouramThemeRow) {\n                boolean on", """} else if (position == flouramBubblesRow) {
                android.content.SharedPreferences p = org.telegram.messenger.MessagesController.getGlobalMainSettings();
                boolean value = !p.getBoolean("flouram_bubbles", false);
                p.edit().putBoolean("flouram_bubbles", value).apply();
                if (view instanceof TextCheckCell) {
                    ((TextCheckCell) view).setChecked(value);
                }
            } else if (position == flouramThemeRow) {
                boolean on""")
sub(ta, "} else if (position == flouramThemeRow) {\n                        textCheckCell", """} else if (position == flouramBubblesRow) {
                        textCheckCell.setTextAndCheck("Подарки-пузыри (Android 13+)", org.telegram.messenger.MessagesController.getGlobalMainSettings().getBoolean("flouram_bubbles", false), true);
                    } else if (position == flouramThemeRow) {
                        textCheckCell""")
sub(ta, "position == flouramSnowRow ||", "position == flouramSnowRow || position == flouramBubblesRow ||")

# animated launch logo (Android 12+)
def anim(name, start, end):
    return f"""<aapt:attr name="android:animation">
            <objectAnimator android:propertyName="{name}" android:valueFrom="{start}" android:valueTo="{end}"
                android:duration="450" android:interpolator="@android:interpolator/fast_out_slow_in" />
        </aapt:attr>"""
splash = f"""<?xml version="1.0" encoding="utf-8"?>
<animated-vector xmlns:android="http://schemas.android.com/apk/res/android"
    xmlns:aapt="http://schemas.android.com/aapt">
    <aapt:attr name="android:drawable">
        <vector android:width="288dp" android:height="288dp" android:viewportWidth="1024" android:viewportHeight="1024">
            <group android:name="ring" android:pivotX="512" android:pivotY="512">
                <path android:strokeColor="#66FFFFFF" android:strokeWidth="14"
                    android:pathData="M272,512a240,240 0 1,0 480,0a240,240 0 1,0 -480,0z" />
            </group>
            <group android:name="mark" android:pivotX="512" android:pivotY="512">
                <path android:fillColor="#D6C8E2" android:strokeColor="#D6C8E2" android:strokeWidth="72"
                    android:strokeLineJoin="round" android:pathData="M690,305L250,500L598,710z" />
            </group>
        </vector>
    </aapt:attr>
    <target android:name="mark">
        {anim("scaleX", 0.55, 1)}
        {anim("scaleY", 0.55, 1)}
        {anim("translateX", -120, 0)}
        {anim("translateY", 90, 0)}
    </target>
    <target android:name="ring">
        {anim("scaleX", 0.7, 1)}
        {anim("scaleY", 0.7, 1)}
    </target>
</animated-vector>
"""
(res / "drawable-v31").mkdir(exist_ok=True)
(res / "drawable-v31/flouram_splash_anim.xml").write_text(splash, encoding="utf-8")
for folder in ("values-v31", "values-night"):
    sub(f"TMessagesProj/src/main/res/{folder}/styles.xml", "@drawable/flouram_splash<", "@drawable/flouram_splash_anim<")

print("flouram: patch applied")
