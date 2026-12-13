# The Last Light

Интерактивный этюд шторма на Neotolis Engine для WebGL 2. Камера стоит у штурвала. Борт, вода и горизонт двигаются с разной амплитудой. Вращающийся луч дает ориентир, когда волна закрывает остров.

## Как собрать игру

Для сборки нужен публичный репозиторий [AI Studio](https://github.com/d954mas/game-67-idle). Из него берутся общие модули, CLI и подмодуль [Neotolis Engine](https://github.com/d954mas/neotolis-engine). Запускать редактор или подключать ИИ не требуется. Модели, текстуры и звук уже подготовлены. Blender не нужен.

Готовая веб-сборка работает без Studio. Достаточно раздать файлы из каталога сборки по HTTP и открыть страницу в браузере с WebGL 2. Запуск через `file://` не поддерживается.

### 1. Подготовьте окружение

Понадобятся Git, Node.js 24, Python 3.12 с поддержкой venv, CMake от 3.25, Ninja и Clang. В Windows установите также Visual Studio Build Tools с компонентами C++ и Windows SDK. Работайте из Developer PowerShell и используйте путь без пробелов. На Ubuntu установите системные зависимости.

```bash
sudo apt-get update
sudo apt-get install -y git cmake ninja-build clang python3.12-venv libwayland-bin libwayland-dev wayland-protocols libxkbcommon-dev libxrandr-dev libxinerama-dev libxcursor-dev libxi-dev libgl1-mesa-dev
```

### 2. Клонируйте Studio и игру

Начните в пустом рабочем каталоге. В примере закреплена версия Studio с подмодулем движка из `dependencies.json`.

```sh
git clone https://github.com/d954mas/game-67-idle.git studio
cd studio
git checkout 4ea4956276c3d778f343b1c687a481be4ab3e2c2
git submodule update --init --recursive
git clone https://github.com/d954mas/last-light.git games/last-light
git clone --depth 1 --branch 7.0.0 https://github.com/emscripten-core/emsdk.git .toolchains/emsdk
```

В Windows из корня Studio выполните команды в PowerShell.

```powershell
node ai_studio/dev_environment/python_setup.mjs --base-python (py -3.12 -c "import sys; print(sys.executable)")
.\.toolchains\emsdk\emsdk.bat install 7.0.0
.\.toolchains\emsdk\emsdk.bat activate 7.0.0
$env:NT_EMSDK = (Resolve-Path .toolchains/emsdk).Path
```

В Ubuntu из корня Studio выполните команды в Bash.

```bash
node ai_studio/dev_environment/python_setup.mjs --base-python "$(command -v python3.12)"
./.toolchains/emsdk/emsdk install 7.0.0
./.toolchains/emsdk/emsdk activate 7.0.0
export NT_EMSDK="$PWD/.toolchains/emsdk"
```

### 3. Соберите и запустите

В том же терминале выполните следующие команды.

```sh
cd games/last-light
node tools/build_web.mjs --preset wasm-debug
node ../../ai_studio/game_tools/serve_web.mjs --preset wasm-debug --port 8147
```

Откройте [игру на локальном сервере](http://127.0.0.1:8147/). При первом запуске сборка компилирует упаковщик и сжимает текстуры. В следующих сборках используется кеш.

Для быстрой проверки из каталога игры выполните `node tools/game.mjs test`. Полная проверка и сборка архива для itch.io запускаются командой `node tools/game.mjs verify --target itch`. Обе платформы проверяет [GitHub Actions](https://github.com/d954mas/last-light/actions).

## Управление

- W и S переключают тягу. Удерживайте W для быстрого разгона. Четыре ступени вперед, нейтраль и задний ход. Пробел сбрасывает тягу, лодка движется по инерции.
- A и D поворачивают штурвал. Для обзора тяните мышь с зажатой левой или правой кнопкой.
- На сенсорном экране слева тяните в сторону поворота, справа осматривайтесь. Кнопки + и − меняют тягу, СТОП включает нейтраль.
- Дойдите до южного причала. После остановки нажмите E или коснитесь подсказки. На берегу идите по направлению взгляда с помощью WASD. Перед первым окном поверните направо. Поворачивайте мышью с зажатой кнопкой или стрелками влево и вправо. На телефоне левый палец задает движение, правый вращает камеру.
- На верхней галерее нажмите E или коснитесь кнопки «Дать сигнал». После финала тем же действием можно начать заново.
- Щелчок или клавиша разрешает браузеру включить звук.

## Сцена

До причала 370 м. На полном ходу по прямой переход занимает около 40 секунд. Директор управляет встречами с левиафаном, скатом и кракеном, грозой и подсказками. На маленькой лодке игрок остается у штурвала. После высадки лодка покачивается у причала. После сигнала камера отъезжает, кракен обвивает башню и утаскивает остров под воду.

Лодка, руки, существо и остров используют объемные модели. Для дальнего плана острова загружается упрощенный вариант. Кисти закреплены на ободе, а шейдер рассчитывает сгиб локтей по положению плеч и запястий. На берегу у моряка отдельная модель рук для ходьбы. Щупальца в финале следуют за цепочками звеньев постоянной длины. Волны затухают локально у острова. Сцена рендерится при полном разрешении экрана. Для ореолов движок размывает отдельную карту ярких участков. Капли преломляют готовое изображение до вывода интерфейса. Поверхности используют карты Poly Haven под CC0. Происхождение записано в assets/models/origin.json и assets/sea/materials.json. Штурвал, приборная стрелка и рычаг связаны с состоянием лодки. Компас декоративный.

Графическая часть работает в браузерной сборке. Нативная сборка служит для упаковщика и тестов. Веб-сборка передает хосту Release, включает параллельное кодирование Basis Universal и кеш неизмененных ресурсов в build/sea-cache. Режим WASM задается независимо.

## Исходники

Рендер находится в src/render/storm.c и assets/shaders. Исходные сцены Blender и синтез звука находятся в tools/authoring. Файл scene.py создает отдельный постановочный эталон Cycles. Океан в игре движок рисует каждый кадр. Генератор числовых полей находится в tools/sea_spectrum.py. Сведения о происхождении и SHA-256 записаны рядом с файлами в assets/sea и assets/audio/music.

В design/knowledge лежит разбор визуальных итераций. Снимки и записи из tmp локальны и не входят в поставку.
