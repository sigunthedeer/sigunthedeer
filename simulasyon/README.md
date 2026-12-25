# KANIT

**[Filmi izle: kanit.mp4](kanit.mp4)** (1920x1080, 24 kare/sn, sesli)

Üç dakika on iki saniyelik kısa film. Kırmızı atkılı bir adama, bir simülasyonun içinde yaşadığı kanıtlanıyor. Sonra sıra izleyiciye geliyor.

Görüntünün tamamı three.js ile kodla çizildi. Kamera, hazır model, doku ya da video dosyası yok. Müzik, deniz, rüzgâr ve efektler numpy ile hesaplandı.

## Kanıt mı?

Hayır, bilimsel anlamda değil. Filmdeki fizik doğru (ışığın Güneş'ten sekiz dakika on dokuz saniyede gelmesi, çift yarık deneyi, Planck uzunluğu, bilinen fiziğin tek satırlık etki denklemi), ama bunların hiçbiri evrenin simülasyon olduğunu göstermez. "Milyarlarca kopya" bölümü Nick Bostrom'un 2003 tarihli olasılık argümanına dayanır, o da bir varsayım zinciridir. Filmin gerçekten kanıtladığı tek şey kendi dünyasının simülasyon olduğudur.

## Yapı

| Yer | İş |
| --- | --- |
| `src/engine.js` | Alt örnekleri biriktiren film motoru: kenar yumuşatma, hareket bulanıklığı, alan derinliği, ışıma, renk |
| `src/sculpt.js` | Adam, izleyici, geyik ve tişört: uzaklık fonksiyonlarından örülen heykeller |
| `src/coast.js` | Burun, deniz, gökyüzü, ay, çimen, ağaç, atkı |
| `src/sahneler/` | On üç çekim |
| `src/cue.js` | Zaman çizelgesi, seslendirme sürelerinden kurulur |
| `ses/metin.json` | Anlatıcının metni |
| `ses/uret.py`, `ses/miks.py` | Müzik, efekt ve miks |

Anlatıcının sesi yerelde çalışan açık bir konuşma modelinden (Supertonic 3, OpenRAIL-M) geliyor. Ekrandaki "ses kaydı 0" satırı bu film için kimsenin mikrofona konuşmadığını söyler. Modelin kendisi elbette insan sesleriyle eğitilmiştir. Yazı tipleri: Archivo ve JetBrains Mono (OFL).

## Yeniden üretmek

```bash
npm install                                      # three, esbuild, yazı tipleri (Playwright ve ffmpeg ayrıca gerekir)
node still.mjs "9,49,158.5" --s 8 --scale .5     # tek kareler
node render.mjs --dir final --w 1920 --samples 14 --workers 4
node cues.mjs                                    # olay zamanlarını sese aktarır
python ses/uret.py SES_KLASORU KANALLAR && python ses/miks.py KANALLAR cikti/ses.wav
./birlestir.sh cikti/final cikti/ses.wav kanit.mp4
```

`SES_KLASORU`, `ses/seslendir.py` ile üretilen cümle kayıtlarını içerir.
