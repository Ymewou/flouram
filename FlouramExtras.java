package org.telegram.ui;

import android.content.SharedPreferences;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Canvas;
import android.graphics.Matrix;
import android.graphics.Paint;
import android.net.Uri;

import org.telegram.messenger.AndroidUtilities;
import org.telegram.messenger.ApplicationLoader;
import org.telegram.messenger.MessageObject;
import org.telegram.messenger.MessagesController;
import org.telegram.messenger.UserConfig;
import org.telegram.ui.ActionBar.BaseFragment;

import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.util.ArrayList;
import java.util.TimeZone;

/** Profile banner, chat streaks and player auto-open. Everything stays on the device. */
public class FlouramExtras {
    private static Bitmap banner;
    private static boolean bannerLoaded;
    private static final Paint bannerPaint = new Paint(Paint.FILTER_BITMAP_FLAG);
    private static final Matrix matrix = new Matrix();

    private static SharedPreferences prefs() {
        return MessagesController.getGlobalMainSettings();
    }

    private static File bannerFile() {
        return new File(ApplicationLoader.applicationContext.getFilesDir(), "flouram_banner.jpg");
    }

    public static boolean hasBanner() {
        return bannerFile().exists();
    }

    public static void saveBanner(Uri uri) {
        try {
            BitmapFactory.Options options = new BitmapFactory.Options();
            options.inJustDecodeBounds = true;
            try (InputStream in = ApplicationLoader.applicationContext.getContentResolver().openInputStream(uri)) {
                BitmapFactory.decodeStream(in, null, options);
            }
            options.inSampleSize = 1;
            while (Math.max(options.outWidth, options.outHeight) / options.inSampleSize > 1600) options.inSampleSize *= 2;
            options.inJustDecodeBounds = false;
            try (InputStream in = ApplicationLoader.applicationContext.getContentResolver().openInputStream(uri);
                 FileOutputStream out = new FileOutputStream(bannerFile())) {
                Bitmap bitmap = BitmapFactory.decodeStream(in, null, options);
                if (bitmap != null) bitmap.compress(Bitmap.CompressFormat.JPEG, 90, out);
            }
        } catch (Exception e) {
            org.telegram.messenger.FileLog.e(e);
        }
        bannerLoaded = false;
    }

    public static void removeBanner() {
        bannerFile().delete();
        bannerLoaded = false;
    }

    /** Fills the profile header of your own profile with the banner. */
    public static void drawBanner(Canvas canvas, int account, long userId, int width, int height, float alpha) {
        if (userId != UserConfig.getInstance(account).getClientUserId() || width <= 0 || height <= 0) return;
        if (!bannerLoaded) {
            bannerLoaded = true;
            banner = hasBanner() ? BitmapFactory.decodeFile(bannerFile().getAbsolutePath()) : null;
        }
        if (banner == null) return;
        float scale = Math.max(width / (float) banner.getWidth(), height / (float) banner.getHeight());
        matrix.setScale(scale, scale);
        matrix.postTranslate((width - banner.getWidth() * scale) / 2f, (height - banner.getHeight() * scale) / 2f);
        bannerPaint.setAlpha((int) (255 * Math.max(0, Math.min(1, alpha))));
        canvas.save();
        canvas.clipRect(0, 0, width, height);
        canvas.drawBitmap(banner, matrix, bannerPaint);
        canvas.restore();
    }

    private static long day(long seconds) {
        return (seconds + TimeZone.getDefault().getOffset(seconds * 1000L) / 1000) / 86400;
    }

    /** A streak day counts once both people have written that day. Private chats only. */
    public static void noteMessages(int account, long dialogId, ArrayList<MessageObject> messages) {
        long self = UserConfig.getInstance(account).getClientUserId();
        if (dialogId <= 0 || dialogId == self || messages == null) return;
        long today = day(System.currentTimeMillis() / 1000);
        String key = "flouram_streak_" + self + "_" + dialogId;
        SharedPreferences p = prefs();
        boolean out = p.getLong(key + "_out", 0) == today;
        boolean in = p.getLong(key + "_in", 0) == today;
        boolean changed = false;
        for (MessageObject message : messages) {
            if (message == null || message.messageOwner == null || day(message.messageOwner.date) != today) continue;
            if (message.isOut()) {
                changed |= !out;
                out = true;
            } else {
                changed |= !in;
                in = true;
            }
        }
        if (!changed) return;
        SharedPreferences.Editor editor = p.edit();
        if (out) editor.putLong(key + "_out", today);
        if (in) editor.putLong(key + "_in", today);
        long counted = p.getLong(key + "_day", 0);
        if (out && in && counted != today) {
            editor.putInt(key + "_count", counted == today - 1 ? p.getInt(key + "_count", 0) + 1 : 1);
            editor.putLong(key + "_day", today);
        }
        editor.apply();
    }

    public static String streakSuffix(int account, long dialogId) {
        String key = "flouram_streak_" + UserConfig.getInstance(account).getClientUserId() + "_" + dialogId;
        if (prefs().getLong(key + "_day", 0) < day(System.currentTimeMillis() / 1000) - 1) return "";
        int count = prefs().getInt(key + "_count", 0);
        return count > 0 ? " \uD83D\uDD25" + count : "";
    }

    /** Opens the player when music starts from silence (not on every next track). */
    public static void onMusicStarted() {
        if (!prefs().getBoolean("flouram_player_auto", true)) return;
        AndroidUtilities.runOnUIThread(() -> {
            BaseFragment fragment = LaunchActivity.getSafeLastFragment();
            if (fragment != null && fragment.getParentActivity() != null && !(fragment instanceof FlouramPlayerActivity)) {
                fragment.presentFragment(new FlouramPlayerActivity());
            }
        }, 150);
    }
}
