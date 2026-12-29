# flouram

Неофициальный клиент Telegram для Android. Использует Telegram API и является частью экосистемы Telegram.
Разработчик: Ymewou (Telegram: Ymewou).

Основан на исходном коде [Telegram для Android](https://github.com/DrKLO/Telegram), лицензия GNU GPL v2 или новее.
Изменения flouram: `flouram_patch.py`.

## Что добавлено

- Снег по всему приложению: Настройки чатов → «Снег flouram» (не работает, если анимация фона чата выключена в энергосбережении).
- Анимация логотипа при запуске (Android 12+).
- Подарки-пузыри вокруг аватарки: выключены по умолчанию, переключатель в Настройках чатов (действует на заново открытые профили).
- Сливовая тема: Настройки чатов → «Сливовая тема flouram».

## Как собрать

1. Создайте репозиторий на GitHub и загрузите в корень: README.md, flouram_patch.py, avatar.png,
   icon_background.png, icon_foreground.png, icon_mono.png, splash.png, notification.png.
2. Add file → Create new file, имя `.github/workflows/build.yml`, вставьте содержимое build.yml.
3. На my.telegram.org → API development tools получите api_id и api_hash.
4. В репозитории: Settings → Secrets and variables → Actions → New repository secret.
   Создайте `TG_API_ID` и `TG_API_HASH`. Не пишите их в файлах.
5. Actions → Build flouram → Run workflow. Сборка долгая.
6. Скачайте артефакт flouram-apk, распакуйте, установите APK (только arm64).

## Ограничения тестовой сборки

- Подписана открытым тестовым ключом Telegram из репозитория. Не раздавайте её другим:
  для релиза нужен свой ключ.
- Push-уведомления требуют своего google-services.json из Firebase.
- Экран приветствия, запасные значки пока от Telegram, их надо заменить до публикации.
