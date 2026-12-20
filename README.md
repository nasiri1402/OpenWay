# OpenWay · Ташкент

[**Открыть карту**](https://204.12.199.208/) · [Скачать OpenWay.html](https://github.com/nasiri1402/OpenWay/releases/latest/download/OpenWay.html) · [История изменений](https://github.com/nasiri1402/OpenWay/commits/main/) · [English](#english)

## Описание

OpenWay помогает жителям Ташкента найти двор на карте и посмотреть, что мешает проезду или доступу к парковке. Выберите район, введите адрес или откройте точку из списка. В карточке можно сравнить фотографии, прочитать описание и перейти к первоисточнику.

В [данных за 20 декабря 2026 года](web/data/points.geojson) **36 карточек**. Кругами отмечены 19 парковочных ограждений, красными квадратами — 17 шлагбаумов. Цвет круга зависит от района. На карте есть границы всех 12 районов.

- Откройте № 9 на Ц-2 и перейдите в «Фото». Три снимка показывают двор с разных сторон.
- Сравните № 8 и № 22. Координаты совпадают, но один источник описывает парковочные рамки, другой — шлагбаум. При увеличении масштаба значки раздвигаются.
- У № 36 в Сергели известен только ориентир. Такие ограничения указаны в карточках.

Метка показывает, где заметили препятствие. Для вывода о законности установки нужно отдельно проверить права на землю и разрешения.

## Детали реализации

| Этап | Что происходит |
| --- | --- |
| [Сбор сообщений](monitor/listen.py) | Python и Telethon читают публичные источники. SQLite хранит сообщения и правки. Фотографии одного альбома объединяются. |
| [Распознавание текста](monitor/ocr.py) | Tesseract читает надписи на фото и обложках видео. Фильтры ищут упоминания преград на русском и узбекском языках. |
| [Проверка адреса](monitor/locate.py) | Shapely сверяет координаты с границами районов. Для текстового адреса нужен единственный подходящий дом в справочнике OpenStreetMap. |
| [Публикация](monitor/publish.py) | В 08:00 по Ташкенту сервер проверяет новые сообщения с фото или видео. Возможные повторы и неоднозначные адреса остаются на ручной проверке. Если новых точек нет, обновляется только журнал. |
| [Карта](web/map.js) и [галерея](web/gallery.js) | JavaScript и Leaflet показывают границы, карточки и фотографии. [Обновление слоя](web/openway-monitor.js) откладывается, пока открыта карточка. |

[Серверная часть](monitor/README.md) работает отдельно от карты. В примере для сравнения используются 36 опубликованных карточек. На сервере проверка повторов учитывает 181 запись. Панорамы Яндекса можно открыть из карточек для визуальной проверки. Автоматический поиск новых панорам не подключён.

## Установка

[Скачайте OpenWay.html](https://github.com/nasiri1402/OpenWay/releases/latest/download/OpenWay.html) и откройте его в браузере. Файл содержит снимок данных на дату выпуска. Для подложки и фотографий нужен интернет. Новые точки появляются на [сайте](https://204.12.199.208/).

Для запуска из исходников нужен Python 3.9 или новее.

```sh
git clone https://github.com/nasiri1402/OpenWay.git
cd OpenWay
python3 build.py
python3 -m http.server 8080 --bind 127.0.0.1 --directory dist
```

Откройте [localhost:8080](http://127.0.0.1:8080/). Команда `python3 build.py --standalone` дополнительно создаёт `dist/OpenWay.html`.

<details>
<summary>Как запустить проверки</summary>

Для карты нужны Python и Node.js. Серверные тесты используют временную базу и обходятся без подключения к Telegram.

```sh
python3 -m unittest discover -s tests
node tests/test_live.js
python3 -m venv .venv
.venv/bin/python -m pip install -r monitor/requirements.txt
.venv/bin/python monitor/test_monitor.py
```

Для дополнительной проверки распознавания на Linux нужны Tesseract с языковыми пакетами rus, uzb, uzb_cyrl и eng, а также шрифт DejaVu Sans.

</details>

Авторский код OpenWay доступен по [лицензии MIT](LICENSE). На [данные, фотографии, шрифты и сторонние компоненты](THIRD_PARTY.md) действуют отдельные условия.

---

## English

[**Open the map**](https://204.12.199.208/) · [Download OpenWay.html](https://github.com/nasiri1402/OpenWay/releases/latest/download/OpenWay.html) · [Commit history](https://github.com/nasiri1402/OpenWay/commits/main/)

### Description

OpenWay maps reported parking barriers and restricted entrances in Tashkent. Choose a district, search for an address or browse the list. Each entry links to its source. Open entry 9 and select **Фото** to compare three views of the same courtyard.

The [December 20, 2026 snapshot](web/data/points.geojson) contains **36 entries** and district boundaries for all 12 districts. Circles in district colors mark 19 parking barriers. Red squares mark 17 gates. Entries 8 and 22 share a location but describe different structures. Some pins mark an approximate address. Land ownership and installation permits require separate verification.

### Implementation

The [web client](web/) uses JavaScript and Leaflet. It keeps the selected entry open when new data arrives. The [Python service](monitor/) uses Telethon and SQLite to track public posts, edits and albums. Tesseract reads text in images. Shapely checks district boundaries, and an OpenStreetMap index helps match addresses to buildings.

At 08:00 Tashkent time, the server checks reports with photos or video. Potential duplicates and ambiguous locations stay in a review queue. When nothing qualifies, only the private log changes. The public example includes 36 entries for comparison. The server checks against 181 records. Yandex panoramas are available for manual review where linked.

### Installation

Open the [downloaded HTML file](https://github.com/nasiri1402/OpenWay/releases/latest/download/OpenWay.html) in a browser. The file contains a fixed snapshot. Map tiles and photos require internet access. Visit the [live site](https://204.12.199.208/) for updates.

To build from source, use Python 3.9 or later.

```sh
git clone https://github.com/nasiri1402/OpenWay.git
cd OpenWay
python3 build.py --standalone
python3 -m http.server 8080 --bind 127.0.0.1 --directory dist
```

Open [localhost:8080](http://127.0.0.1:8080/) or use `dist/OpenWay.html` directly. Viewing the map requires no Telegram account or API key.

The [MIT license](LICENSE) covers original OpenWay code. [Separate terms](THIRD_PARTY.md) apply to data, photos, fonts and third-party components.
