package org.telegram.ui;

import android.app.Activity;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.graphics.drawable.GradientDrawable;
import android.view.Gravity;
import android.view.MotionEvent;
import android.view.View;
import android.view.animation.DecelerateInterpolator;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

import org.telegram.messenger.AndroidUtilities;
import org.telegram.messenger.MessagesController;
import org.telegram.messenger.NotificationCenter;
import org.telegram.messenger.R;
import org.telegram.messenger.SharedConfig;
import org.telegram.ui.ActionBar.ActionBar;
import org.telegram.ui.ActionBar.BaseFragment;
import org.telegram.ui.ActionBar.Theme;
import org.telegram.ui.Components.FlouramSnowView;

public class FlouramSettingsActivity extends BaseFragment {
    private LinearLayout content;

    @Override
    public View createView(Context context) {
        actionBar.setBackButtonImage(R.drawable.ic_ab_back);
        actionBar.setTitle("Настройки flouram");
        actionBar.setActionBarMenuOnItemClick(new ActionBar.ActionBarMenuOnItemClick() {
            @Override
            public void onItemClick(int id) {
                if (id == -1) finishFragment();
            }
        });
        ScrollView scroll = new ScrollView(context);
        content = new LinearLayout(context);
        content.setOrientation(LinearLayout.VERTICAL);
        content.setPadding(dp(14), dp(14), dp(14), dp(40));
        scroll.addView(content, new FrameLayout.LayoutParams(-1, -2));
        fragmentView = scroll;
        render(context, true);
        return fragmentView;
    }

    private static int dp(float v) {
        return AndroidUtilities.dp(v);
    }

    private static SharedPreferences prefs() {
        return MessagesController.getGlobalMainSettings();
    }

    private void render(Context context, boolean animate) {
        fragmentView.setBackgroundColor(Theme.getColor(Theme.key_windowBackgroundGray));
        content.removeAllViews();
        content.addView(header(context), row(dp(150)));

        boolean snow = FlouramSnowView.isOn();
        boolean plum = "Flouram".equals(Theme.getActiveTheme().name);
        boolean newProfile = SharedConfig.profileNewDesign;

        LinearLayout cards = new LinearLayout(context);
        cards.addView(card(context, "❄", "Снег", snow, v -> {
            FlouramSnowView.toggle();
            render(context, false);
        }), cell());
        cards.addView(card(context, "✦", "Тема", plum, v -> {
            togglePlum();
            content.postDelayed(() -> render(context, false), 250);
        }), cell());
        cards.addView(card(context, "◎", "Профиль", newProfile, v -> {
            SharedConfig.toggleProfileNewDesign();
            render(context, false);
        }), cell());
        content.addView(cards, row(dp(120)));

        section(context, "Музыка");
        item(context, "Плеер со словами", "Обложка, управление и текст песни", v -> presentFragment(new FlouramPlayerActivity()));

        boolean auto = prefs().getBoolean("flouram_player_auto", true);
        item(context, "Открывать плеер при включении песни", auto ? "Включено" : "Выключено", v -> {
            prefs().edit().putBoolean("flouram_player_auto", !auto).apply();
            render(context, false);
        });

        section(context, "Баннер профиля");
        item(context, "Выбрать картинку", "Видна в вашем профиле только во flouram на этом устройстве", v -> {
            Intent intent = new Intent(Intent.ACTION_GET_CONTENT);
            intent.setType("image/*");
            startActivityForResult(intent, 7701);
        });
        if (FlouramExtras.hasBanner()) {
            item(context, "Убрать баннер", "Вернуть обычную шапку", v -> {
                FlouramExtras.removeBanner();
                render(context, false);
            });
        }

        section(context, "Темы");
        theme(context, "Сливовая flouram", "Тёмная фиолетовая", "Flouram");
        theme(context, "Лиловая flouram", "Светлая", "Flouram Lilac");
        theme(context, "Nothing", "Чёрно-белая с красным", "Nothing");
        theme(context, "Material 3 (цвета)", "Мягкая тёмная палитра", "Material 3");
        theme(context, "Обычный Telegram, светлая", "Классика", "Blue");
        theme(context, "Обычный Telegram, тёмная", "Классика", "Dark Blue");

        section(context, "Внешний вид");
        item(context, "Оформление", "Тема, цвета, обои, скругление", v -> presentFragment(new ThemeActivity(ThemeActivity.THEME_TYPE_BASIC)));
        item(context, "Эффекты и движение", "Анимации и энергосбережение", v -> presentFragment(new LiteModeSettingsActivity()));
        item(context, "Язык", "В том числе свои языковые файлы", v -> presentFragment(new LanguageSelectActivity()));

        section(context, "Безопасность");
        item(context, "Конфиденциальность", "Код-пароль, двухэтапная проверка", v -> presentFragment(new PrivacySettingsActivity()));
        item(context, "Устройства", "Где открыт ваш аккаунт", v -> presentFragment(new SessionsActivity(0)));

        TextView footer = text(context, "flouram · разработчик Ymewou\nНеофициальный клиент на основе Telegram API", 13, Theme.key_windowBackgroundWhiteGrayText);
        footer.setGravity(Gravity.CENTER);
        content.addView(footer, row(-2));

        if (animate) {
            for (int i = 0; i < content.getChildCount(); i++) {
                View child = content.getChildAt(i);
                child.setAlpha(0f);
                child.setTranslationY(dp(24));
                child.animate().alpha(1f).translationY(0).setStartDelay(i * 35L).setDuration(320)
                        .setInterpolator(new DecelerateInterpolator(2f)).start();
            }
        }
    }

    private void theme(Context context, String name, String info, String key) {
        boolean selected = key.equals(Theme.getActiveTheme().name);
        item(context, selected ? "✓ " + name : name, info, v -> {
            Theme.ThemeInfo next = Theme.getTheme(key);
            if (next == null) return;
            NotificationCenter.getGlobalInstance().postNotificationName(NotificationCenter.needSetDayNightTheme, next, false, null, -1);
            content.postDelayed(() -> render(context, false), 250);
        });
    }

    @Override
    public void onActivityResultFragment(int requestCode, int resultCode, Intent data) {
        if (requestCode == 7701 && resultCode == Activity.RESULT_OK && data != null && data.getData() != null) {
            FlouramExtras.saveBanner(data.getData());
            if (content != null) render(content.getContext(), false);
        }
    }

    private void togglePlum() {
        boolean on = "Flouram".equals(Theme.getActiveTheme().name);
        if (!on) prefs().edit().putString("flouram_prev_theme", Theme.getActiveTheme().getKey()).apply();
        Theme.ThemeInfo next = Theme.getTheme(on ? prefs().getString("flouram_prev_theme", "Blue") : "Flouram");
        if (next == null) next = Theme.getTheme("Blue");
        NotificationCenter.getGlobalInstance().postNotificationName(NotificationCenter.needSetDayNightTheme, next, false, null, -1);
    }

    private View header(Context context) {
        FrameLayout frame = new FrameLayout(context);
        GradientDrawable bg = new GradientDrawable(GradientDrawable.Orientation.TL_BR, new int[]{0xFF7B4BB0, 0xFF2E1745, 0xFF9A4FA8});
        bg.setCornerRadius(dp(24));
        frame.setBackground(bg);
        ImageView logo = new ImageView(context);
        logo.setImageResource(R.drawable.flouram_mono);
        logo.setAlpha(0.9f);
        frame.addView(logo, new FrameLayout.LayoutParams(dp(140), dp(140), Gravity.RIGHT | Gravity.CENTER_VERTICAL));
        TextView title = new TextView(context);
        title.setText("flouram");
        title.setTextSize(30);
        title.setTypeface(AndroidUtilities.bold());
        title.setTextColor(0xFFFFFFFF);
        FrameLayout.LayoutParams lp = new FrameLayout.LayoutParams(-2, -2, Gravity.LEFT | Gravity.BOTTOM);
        lp.setMargins(dp(20), 0, 0, dp(20));
        frame.addView(title, lp);
        press(frame);
        return frame;
    }

    private View card(Context context, String icon, String name, boolean on, View.OnClickListener click) {
        LinearLayout box = new LinearLayout(context);
        box.setOrientation(LinearLayout.VERTICAL);
        box.setPadding(dp(14), dp(10), dp(10), dp(10));
        GradientDrawable bg = new GradientDrawable();
        bg.setColor(Theme.getColor(Theme.key_windowBackgroundWhite));
        bg.setCornerRadius(dp(20));
        if (on) bg.setStroke(dp(2), 0xFF9D6FE0);
        box.setBackground(bg);
        box.addView(text(context, icon, 24, Theme.key_windowBackgroundWhiteBlueHeader));
        box.addView(text(context, name, 16, Theme.key_windowBackgroundWhiteBlackText));
        box.addView(text(context, on ? "Включено" : "Выключено", 12, Theme.key_windowBackgroundWhiteGrayText));
        box.setOnClickListener(click);
        press(box);
        return box;
    }

    private void section(Context context, String name) {
        TextView view = text(context, name, 15, Theme.key_windowBackgroundWhiteBlueHeader);
        view.setTypeface(AndroidUtilities.bold());
        view.setPadding(dp(10), dp(10), 0, 0);
        content.addView(view, row(-2));
    }

    private void item(Context context, String name, String info, View.OnClickListener click) {
        LinearLayout box = new LinearLayout(context);
        box.setOrientation(LinearLayout.VERTICAL);
        box.setPadding(dp(18), dp(12), dp(18), dp(12));
        GradientDrawable bg = new GradientDrawable();
        bg.setColor(Theme.getColor(Theme.key_windowBackgroundWhite));
        bg.setCornerRadius(dp(18));
        box.setBackground(bg);
        box.addView(text(context, name, 16, Theme.key_windowBackgroundWhiteBlackText));
        box.addView(text(context, info, 13, Theme.key_windowBackgroundWhiteGrayText));
        box.setOnClickListener(click);
        press(box);
        content.addView(box, row(-2));
    }

    private static TextView text(Context context, String value, int size, int colorKey) {
        TextView view = new TextView(context);
        view.setText(value);
        view.setTextSize(size);
        view.setTextColor(Theme.getColor(colorKey));
        return view;
    }

    private static LinearLayout.LayoutParams row(int height) {
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-1, height);
        lp.bottomMargin = dp(8);
        return lp;
    }

    private static LinearLayout.LayoutParams cell() {
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(0, -1, 1f);
        lp.setMargins(dp(3), 0, dp(3), 0);
        return lp;
    }

    private static void press(View view) {
        view.setOnTouchListener((v, e) -> {
            int action = e.getActionMasked();
            if (action == MotionEvent.ACTION_DOWN) {
                v.animate().scaleX(0.96f).scaleY(0.96f).setStartDelay(0).setDuration(90).start();
            } else if (action == MotionEvent.ACTION_UP || action == MotionEvent.ACTION_CANCEL) {
                v.animate().scaleX(1f).scaleY(1f).setStartDelay(0).setDuration(160).start();
            }
            return false;
        });
    }

    @Override
    public void onResume() {
        super.onResume();
        if (content != null) render(content.getContext(), false);
    }
}
