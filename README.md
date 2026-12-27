# Kediyi İçeri Almayın

![Önde umursamaz bir kedi, arkada süpürgesini kapmış Pamuk Nine](docs/tanitim/kapak-tr.png)

Meraklı bir kedinin gözünden oynanan, tamamen ücretsiz bir yaramazlık oyunu. Pamuk Nine'nin evini odadan odaya birbirine katıyor, "KEDİ GİREMEZ" yazan kapının ardında ne olduğunu bulmaya çalışıyorsun.

**[Tarayıcıda oyna](https://skoc10.github.io/game-cat/)** · Bilgisayar, klavye ve fare ister; ilk açılışta 70 MB indirir.

- Altı mekân, 33 oda görevi, dört mini oyun ve bir final
- Görevler kol saatine gelir: titrer, "dıt" der, sonra ekranın üstünde belirir
- 43 parçalık kıyafet dolabı: tüy, göz rengi, şapka, boyunluk, kıyafet, gözlük
- Türkçe ve İngilizce; klavye ve fare, dokunmatik yüzey ya da gamepad
- Reklam yok, satın alma yok

Bu bir deneme sürümü (0.9.0): oyun baştan sona oynanıyor, son düzeltmeler oynadıkça yapılacak. Ayrıntılar [oyun planında](docs/oyun-plani.md), tanıtım videosu ve itch.io metni [docs/tanitim](docs/tanitim/) klasöründe.

## Çalıştırma

Oyun Mac'te ve tarayıcıda deneniyor. Önce [Godot 4.7.2](https://godotengine.org/download) ve [Git LFS](https://git-lfs.com) kur, sonra repoyu indir. `godot` komutu terminalde çalışıyor olmalı.

| İş | Komut |
|---|---|
| Bütün kontroller; ilk indirmeden sonra bir kez çalıştır | `tools/kontrol.sh` |
| Oyunu aç | `godot --path .` |
| Yalnızca adı uyan testler | `tools/testler.sh test_nine` |
| Oda görüntüleri değişmiş mi? (`yenile` eklersen yenilerini saklar) | `tools/goruntu_kontrol.sh` |
| Mac sürümünü `build/mac/` altına çıkar | `tools/mac_surum.sh` |
| Tarayıcı sürümünü `build/web/` altına çıkar | `tools/web_surum.sh` |
| Tarayıcı sürümünü yayınla; `kaldir` eklersen yayından kaldır | `tools/web_yayin.sh` |

Sürüm çıkarmak için Godot'un dışa aktarma dosyaları, aşağıdaki betikler için [Blender](https://www.blender.org/download/) da kurulu olmalı.

## Her şeyi yeniden üretmek

Modeller, dokular, sesler ve müzikler `tools/blender/` altındaki betiklerden çıkar. Hepsi aynı biçimde çalışır; çoğunda sona ad yazarsan yalnızca onu üretir:

```bash
blender --background --factory-startup --python tools/blender/make_items.py -- assets/props vazo
```

| Ne | Betik | Klasör |
|---|---|---|
| Eşyalar | `make_items.py` | `assets/props` |
| Duvarlar, kapılar, pencereler | `make_house.py` | `assets/house` |
| Kedinin patileri | `make_cat.py` | `assets/cat` |
| Kedinin gövdesi ve kostümler | `make_cat_body.py` | `assets/cat` |
| Pamuk Nine | `make_nine.py` | `assets/nine` |
| Dokular | `make_textures.py` | `assets/textures` |
| Pati izi, kalp, tüy gibi küçük resimler | `make_marks.py` | `assets/textures` |
| Sesler | `make_sounds.py`, `make_more_sounds.py` | `assets/audio` |
| Müzikler | `make_music.py` | `assets/music` |

- Odalardaki eşyaların yeri `tools/odalar.py` dosyasında yazar. Değiştirince `python3 tools/oda_diz.py` sahneleri yeniden kurar.
- Tanıtım videosu iki adımda çıkar: `tools/fragman/cek.sh` çekimleri oyunun içinden kaydeder, `tools/fragman/kur.sh` Türkçe ve İngilizce videoyu kurar.

## Tarayıcı sürümü

Tarayıcıdaki çizim motoru daha basittir: seken ışığı ve yumuşak gölgeyi hesaplayamaz. Aynı görüntü şöyle elde edilir:

- **Işık:** Evin ışığı Mac sürümünde ölçülür ve kayıttan okunur (`assets/web`). Lamba, pencere, duvar ya da büyük mobilya değişirse `tools/web_isik.sh` ile yeniden ölçülür.
- **Yüzeyler:** Modeller, tarayıcı sürümü çıkarılırken `addons/web_surumu` eklentisiyle uyarlanır. Mac sürümü bundan etkilenmez.
- **İlk açılış:** Ekran kartı her malzemeyi ilk gördüğünde hazırlar ve oyun takılır. Sayfa bu işi oyun inerken yapar (`web/isit.js`). Malzemelerin listesi eskiyince `tools/web_surum.sh` onu yeniler; bunun için Chrome gerekir.
- **Sonraki açılışlar:** Sayfa indirdiklerini tarayıcıda saklar, yeni sürüm çıkana dek yeniden indirmez.

## Dosya eklemek

Repo herkese açık. `assets/` altına giren her dosyanın kaynağı ve lisansı [KAYNAKLAR.csv](assets/KAYNAKLAR.csv) dosyasına yazılır; listeyi `python3 tools/kaynaklar.py` yeniler. Yalnızca kendi ürettiklerimiz ile CC0 ve CC-BY lisanslı dosyalar kabul edilir; kaydı olmayanı kontrol reddeder.
