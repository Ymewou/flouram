package org.telegram.ui;

import android.content.Context;
import android.content.SharedPreferences;
import android.graphics.Bitmap;
import android.graphics.drawable.GradientDrawable;
import android.text.InputType;
import android.view.Gravity;
import android.view.View;
import android.widget.EditText;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.SeekBar;
import android.widget.TextView;

import org.telegram.messenger.AndroidUtilities;
import org.telegram.messenger.MediaController;
import org.telegram.messenger.MessageObject;
import org.telegram.messenger.MessagesController;
import org.telegram.messenger.R;
import org.telegram.messenger.audioinfo.AudioInfo;
import org.telegram.ui.ActionBar.ActionBar;
import org.telegram.ui.ActionBar.AlertDialog;
import org.telegram.ui.ActionBar.BaseFragment;
import org.telegram.ui.ActionBar.Theme;

import java.util.ArrayList;
import java.util.List;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** Player with lyrics. Lyrics are what the user pastes (plain text or LRC), kept on the device. */
public class FlouramPlayerActivity extends BaseFragment {
    private static final Pattern LRC = Pattern.compile("^\\[(\\d{1,3}):(\\d{2})(?:[.:](\\d{1,3}))?](.*)$");

    private ImageView cover;
    private TextView title, author, time, playButton;
    private SeekBar seek;
    private LinearLayout lines;
    private ScrollView lyricsScroll;
    private final List<Float> times = new ArrayList<>();
    private String shownKey;
    private Bitmap shownCover;
    private int active = -1;
    private boolean dragging, resumed;

    private final Runnable tick = new Runnable() {
        @Override
        public void run() {
            if (!resumed) return;
            update();
            AndroidUtilities.runOnUIThread(this, 300);
        }
    };

    private static int dp(float v) {
        return AndroidUtilities.dp(v);
    }

    private static SharedPreferences prefs() {
        return MessagesController.getGlobalMainSettings();
    }

    @Override
    public View createView(Context context) {
        actionBar.setBackButtonImage(R.drawable.ic_ab_back);
        actionBar.setTitle("Плеер");
        actionBar.setActionBarMenuOnItemClick(new ActionBar.ActionBarMenuOnItemClick() {
            @Override
            public void onItemClick(int id) {
                if (id == -1) finishFragment();
            }
        });
        int text = Theme.getColor(Theme.key_windowBackgroundWhiteBlackText);
        int gray = Theme.getColor(Theme.key_windowBackgroundWhiteGrayText);
        int accent = Theme.getColor(Theme.key_windowBackgroundWhiteBlueHeader);

        LinearLayout root = new LinearLayout(context);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setGravity(Gravity.CENTER_HORIZONTAL);
        root.setPadding(dp(20), dp(16), dp(20), dp(20));
        root.setBackground(new GradientDrawable(GradientDrawable.Orientation.TOP_BOTTOM,
                new int[]{(accent & 0x00FFFFFF) | 0x55000000, 0x00000000}));
        FrameLayout frame = new FrameLayout(context);
        frame.setBackgroundColor(Theme.getColor(Theme.key_windowBackgroundWhite));
        frame.addView(root, new FrameLayout.LayoutParams(-1, -1));

        cover = new ImageView(context);
        cover.setScaleType(ImageView.ScaleType.CENTER_CROP);
        GradientDrawable round = new GradientDrawable(GradientDrawable.Orientation.TL_BR, new int[]{0xFF9D6FE0, 0xFF3A1F59});
        round.setCornerRadius(dp(28));
        cover.setBackground(round);
        cover.setClipToOutline(true);
        root.addView(cover, new LinearLayout.LayoutParams(dp(180), dp(180)));

        title = label(context, 20, text);
        title.setTypeface(AndroidUtilities.bold());
        root.addView(title, new LinearLayout.LayoutParams(-1, -2));
        author = label(context, 14, gray);
        root.addView(author, new LinearLayout.LayoutParams(-1, -2));

        lines = new LinearLayout(context);
        lines.setOrientation(LinearLayout.VERTICAL);
        lyricsScroll = new ScrollView(context);
        lyricsScroll.addView(lines, new FrameLayout.LayoutParams(-1, -2));
        root.addView(lyricsScroll, new LinearLayout.LayoutParams(-1, 0, 1f));

        seek = new SeekBar(context);
        seek.setMax(1000);
        seek.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener() {
            @Override
            public void onProgressChanged(SeekBar bar, int progress, boolean fromUser) {
            }

            @Override
            public void onStartTrackingTouch(SeekBar bar) {
                dragging = true;
            }

            @Override
            public void onStopTrackingTouch(SeekBar bar) {
                dragging = false;
                MessageObject track = MediaController.getInstance().getPlayingMessageObject();
                if (track != null) MediaController.getInstance().seekToProgress(track, bar.getProgress() / 1000f);
            }
        });
        root.addView(seek, new LinearLayout.LayoutParams(-1, -2));
        time = label(context, 12, gray);
        root.addView(time, new LinearLayout.LayoutParams(-1, -2));

        LinearLayout controls = new LinearLayout(context);
        controls.setGravity(Gravity.CENTER);
        controls.addView(button(context, "⏮", text, v -> MediaController.getInstance().playPreviousMessage()));
        playButton = button(context, "▶", accent, v -> {
            MediaController player = MediaController.getInstance();
            MessageObject track = player.getPlayingMessageObject();
            if (track == null) return;
            if (player.isMessagePaused()) player.playMessage(track);
            else player.pauseMessage(track);
            update();
        });
        controls.addView(playButton);
        controls.addView(button(context, "⏭", text, v -> MediaController.getInstance().playNextMessage()));
        root.addView(controls, new LinearLayout.LayoutParams(-1, -2));

        TextView edit = label(context, 14, accent);
        edit.setText("Добавить или изменить текст песни");
        edit.setPadding(0, dp(10), 0, 0);
        edit.setOnClickListener(v -> editLyrics(context));
        root.addView(edit, new LinearLayout.LayoutParams(-1, -2));

        fragmentView = frame;
        shownKey = null;
        update();
        return fragmentView;
    }

    private static TextView label(Context context, int size, int color) {
        TextView view = new TextView(context);
        view.setTextSize(size);
        view.setTextColor(color);
        view.setGravity(Gravity.CENTER);
        return view;
    }

    private static TextView button(Context context, String icon, int color, View.OnClickListener click) {
        TextView view = label(context, 30, color);
        view.setText(icon);
        view.setPadding(dp(24), dp(6), dp(24), dp(6));
        view.setOnClickListener(v -> {
            v.animate().scaleX(0.8f).scaleY(0.8f).setDuration(70)
                    .withEndAction(() -> v.animate().scaleX(1f).scaleY(1f).setDuration(130).start()).start();
            click.onClick(v);
        });
        return view;
    }

    private static String key(MessageObject track) {
        return "flouram_lyrics_" + track.getMusicAuthor() + " - " + track.getMusicTitle();
    }

    private void update() {
        if (fragmentView == null) return;
        MediaController player = MediaController.getInstance();
        MessageObject track = player.getPlayingMessageObject();
        if (track == null || !track.isMusic()) {
            title.setText("Ничего не играет");
            author.setText("Включите музыку в любом чате");
            lines.removeAllViews();
            shownKey = null;
            cover.setImageDrawable(null);
            shownCover = null;
            return;
        }
        String key = key(track);
        if (!key.equals(shownKey)) {
            shownKey = key;
            title.setText(track.getMusicTitle());
            author.setText(track.getMusicAuthor());
            showLyrics(prefs().getString(key, ""));
            cover.setAlpha(0f);
            cover.animate().alpha(1f).setDuration(300).start();
        }
        // the cover is read in the background, so it may arrive a moment later
        AudioInfo info = player.getAudioInfo();
        Bitmap bitmap = info == null ? null : info.getCover();
        if (bitmap != shownCover) {
            shownCover = bitmap;
            cover.setImageBitmap(bitmap);
        }
        playButton.setText(player.isMessagePaused() ? "▶" : "❚❚");
        double duration = track.getDuration();
        float progress = track.audioProgress;
        if (!dragging) seek.setProgress((int) (progress * 1000));
        time.setText(format((int) (progress * duration)) + " / " + format((int) duration));
        highlight((float) (progress * duration));
    }

    private static String format(int seconds) {
        return String.format(java.util.Locale.US, "%d:%02d", seconds / 60, seconds % 60);
    }

    private void showLyrics(String lyrics) {
        lines.removeAllViews();
        times.clear();
        active = -1;
        if (lyrics.trim().isEmpty()) lyrics = "Текста пока нет";
        for (String raw : lyrics.split("\n")) {
            String line = raw.trim();
            float at = -1;
            Matcher m = LRC.matcher(line);
            if (m.matches()) {
                at = Integer.parseInt(m.group(1)) * 60 + Integer.parseInt(m.group(2));
                if (m.group(3) != null) at += Float.parseFloat("0." + m.group(3));
                line = m.group(4).trim();
            }
            TextView view = label(getParentActivity(), 17, Theme.getColor(Theme.key_windowBackgroundWhiteGrayText));
            view.setText(line);
            view.setPadding(0, dp(7), 0, dp(7));
            lines.addView(view, new LinearLayout.LayoutParams(-1, -2));
            times.add(at);
        }
        lyricsScroll.scrollTo(0, 0);
    }

    private void highlight(float position) {
        int now = -1;
        for (int i = 0; i < times.size(); i++) {
            if (times.get(i) >= 0 && times.get(i) <= position) now = i;
        }
        if (now == active) return;
        if (active >= 0 && active < lines.getChildCount()) {
            TextView old = (TextView) lines.getChildAt(active);
            old.setTextColor(Theme.getColor(Theme.key_windowBackgroundWhiteGrayText));
            old.animate().scaleX(1f).scaleY(1f).setDuration(200).start();
        }
        active = now;
        if (now >= 0 && now < lines.getChildCount()) {
            TextView line = (TextView) lines.getChildAt(now);
            line.setTextColor(Theme.getColor(Theme.key_windowBackgroundWhiteBlackText));
            line.animate().scaleX(1.12f).scaleY(1.12f).setDuration(200).start();
            lyricsScroll.smoothScrollTo(0, Math.max(0, line.getTop() - lyricsScroll.getHeight() / 2));
        }
    }

    private void editLyrics(Context context) {
        MessageObject track = MediaController.getInstance().getPlayingMessageObject();
        if (track == null || getParentActivity() == null) return;
        String key = key(track);
        EditText input = new EditText(context);
        input.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_FLAG_MULTI_LINE);
        input.setMaxLines(10);
        input.setTextColor(Theme.getColor(Theme.key_dialogTextBlack));
        input.setHint("Вставьте текст. С метками [01:23.45] строки будут подсвечиваться");
        input.setHintTextColor(Theme.getColor(Theme.key_dialogTextGray));
        input.setText(prefs().getString(key, ""));
        input.setPadding(dp(24), dp(8), dp(24), dp(8));
        AlertDialog.Builder builder = new AlertDialog.Builder(getParentActivity());
        builder.setTitle("Текст песни");
        builder.setView(input);
        builder.setPositiveButton("Сохранить", (dialog, which) -> {
            prefs().edit().putString(key, input.getText().toString()).apply();
            shownKey = null;
            update();
        });
        builder.setNegativeButton("Отмена", null);
        showDialog(builder.create());
    }

    @Override
    public void onResume() {
        super.onResume();
        resumed = true;
        AndroidUtilities.cancelRunOnUIThread(tick);
        tick.run();
    }

    @Override
    public void onPause() {
        super.onPause();
        resumed = false;
        AndroidUtilities.cancelRunOnUIThread(tick);
    }
}
