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

# more themes, recoloured from the stock ones
def recolor(source, target, hue, grey_hue=None, grey_sat=0.0, sat_scale=1.0):
    def change(match):
        v = int(match.group(2)) & 0xffffffff
        a, r, g, b = v >> 24, (v >> 16) & 255, (v >> 8) & 255, v & 255
        h, l, s_ = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
        if 0.45 <= h <= 0.72 and s_ >= 0.15:
            h, s_ = hue, min(1.0, s_ * sat_scale)
        elif s_ < 0.3 and l < 0.5:
            h, s_ = (grey_hue if grey_hue is not None else 0.0), grey_sat
        r, g, b = (round(c * 255) for c in colorsys.hls_to_rgb(h, l, s_))
        n = (a << 24) | (r << 16) | (g << 8) | b
        return f"{match.group(1)}={n - (1 << 32) if n >= 1 << 31 else n}"
    text = (main / "assets" / source).read_text(encoding="utf-8")
    (main / "assets" / target).write_text(re.sub(r"(?m)^(\w+)=(-?\d+)$", change, text), encoding="utf-8")
recolor("day.attheme", "flouram_lilac.attheme", 0.75)
recolor("night.attheme", "flouram_nothing.attheme", 0.0, sat_scale=1.3)
recolor("night.attheme", "flouram_m3.attheme", 0.73, 0.73, 0.10, 0.6)
entries = ""
for index, (name, asset, back, bubble_in, bubble_out) in enumerate((
        ("Flouram Lilac", "flouram_lilac", "0xffefe7fb", "0xffffffff", "0xffb693ea"),
        ("Nothing", "flouram_nothing", "0xff000000", "0xff1c1c1c", "0xffd71921"),
        ("Material 3", "flouram_m3", "0xff1c1b20", "0xff2b2930", "0xff7f67be"))):
    entries += f"""themeInfo = new ThemeInfo();
        themeInfo.name = "{name}";
        themeInfo.assetName = "{asset}.attheme";
        themeInfo.previewBackgroundColor = {back};
        themeInfo.previewInColor = {bubble_in};
        themeInfo.previewOutColor = {bubble_out};
        themeInfo.sortIndex = {7 + index};
        themes.add(themeInfo);
        themesDict.put("{name}", themeInfo);

        """
sub(theme, 'String themesString = themeConfig.getString("themes2", null);', entries + 'String themesString = themeConfig.getString("themes2", null);')

# own "flouram settings" screen, opened from the top of Settings
screen = (here / "FlouramSettingsActivity.java").read_text(encoding="utf-8")
(main / "java/org/telegram/ui/FlouramSettingsActivity.java").write_text(screen, encoding="utf-8")
shutil.copy(here / "FlouramPlayerActivity.java", main / "java/org/telegram/ui/FlouramPlayerActivity.java")
shutil.copy(here / "FlouramExtras.java", main / "java/org/telegram/ui/FlouramExtras.java")
# profile banner, streaks, player auto-open
pa = "TMessagesProj/src/main/java/org/telegram/ui/ProfileActivity.java"
sub(pa, "if (hasEmoji && !capturing) {", "org.telegram.ui.FlouramExtras.drawBanner(canvas, currentAccount, userId, getMeasuredWidth(), y1, 1f - mediaHeaderAnimationProgress);\n                if (hasEmoji && !capturing) {")
mc = "TMessagesProj/src/main/java/org/telegram/messenger/MessagesController.java"
sig = "public boolean updateInterfaceWithMessages(long dialogId, ArrayList<MessageObject> messages, int mode) {"
sub(mc, sig, sig + "\n        if (mode == 0) org.telegram.ui.FlouramExtras.noteMessages(currentAccount, dialogId, messages);")
ca = "TMessagesProj/src/main/java/org/telegram/ui/ChatActivity.java"
sub(ca, "avatarContainer.setTitle(AndroidUtilities.removeRTL(AndroidUtilities.removeDiacritics(UserObject.getUserName(user))), user.scam", "avatarContainer.setTitle(AndroidUtilities.removeRTL(AndroidUtilities.removeDiacritics(UserObject.getUserName(user))) + org.telegram.ui.FlouramExtras.streakSuffix(currentAccount, user.id), user.scam")
player = "TMessagesProj/src/main/java/org/telegram/messenger/MediaController.java"
started = "NotificationCenter.getInstance(messageObject.currentAccount).postNotificationName(NotificationCenter.messagePlayingDidStart, messageObject, oldMessageObject);"
sub(player, started, started + "\n        if (messageObject.isMusic() && oldMessageObject == null) org.telegram.ui.FlouramExtras.onMusicStarted();")
sa = "TMessagesProj/src/main/java/org/telegram/ui/SettingsActivity.java"
first = "items.add(SettingCell.Factory.of(1, IconBackgroundColors.BLUE.top"
sub(sa, first, 'items.add(SettingCell.Factory.of(1000, 0xFF9D6FE0, 0xFF6A3BB0, R.drawable.msg_theme, "Настройки flouram", "Снег, тема, оформление, безопасность"));\n        items.add(UItem.asShadow(null));\n        ' + first)
sub(sa, r"switch \(item\.id\) \{(\s+)case 1:(\s+)presentSettingFragment\(new UserInfoActivity\(\)\);",
    r"switch (item.id) {\1case 1000:\2presentSettingFragment(new FlouramSettingsActivity());\2break;\1case 1:\2presentSettingFragment(new UserInfoActivity());", True)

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
