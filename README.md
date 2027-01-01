# Kediyi İçeri Almayın

![Önde pembe fiyonklu bir kedi, arkasında Mina ile kızgın Pamuk Nine](docs/tanitim/kapak-tr.png)

Meraklı bir kedinin gözünden oynanan, tamamen ücretsiz bir yaramazlık oyunu. Şeker renkli, kawaii bir evi odadan odaya birbirine katıyor, "KEDİ GİREMEZ" yazan kapının ardında ne olduğunu bulmaya çalışıyorsun.

**[Tarayıcıda oyna](https://skoc10.github.io/game-cat/)** · Bilgisayar, klavye ve fare ister; ilk açılışta 108 MB indirir.

- Yedi mekân, 65 oda görevi, 12 mini oyun ve bir final
- Görevleri duvarda yaşayan fare Fındık verir: nasıl yapılacağını adım adım anlatır, aranan şeyin yerini gösterir
- Seçtiğin görev, sen yapana ya da değiştirene kadar ekranda kalır; bütün görevler tek ekranda dizilidir
- Kedi her yere tırmanır: duvara, dolaba, perdeye, kedi ağacına; bir kez zıplaman yeter, tırnakları tutar
- Ev arkadaşını sen seçersin: dalgın Pamuk Nine ya da 15 yaşındaki neşeli Mina; ikisinin de onar kawaii takımı var
- Kediye özel bir oda: tırmalama direği, tırmanma rafları, asma köprü, top havuzu, koşu tekeri, trambolin, karaoke sahnesi
- Yeni görev kol saatine düşer: titrer, "dıt" der, sonra ekranın üstünde belirir
- 118 parçalık kıyafet dolabı: tüy, göz rengi, şapka, boyunluk, kıyafet, gözlük, sırt, kuyruk, pati
- Fındık'ın da dolabı var: 12 kıyafet, 8 tüy rengi
- Türkçe ve İngilizce; klavye ve fare, dokunmatik yüzey ya da gamepad
- Reklam yok, satın alma yok

| | |
|---|---|
| ![Turuncu kedi, evinin kapısına çıkan fare Fındık'la konuşuyor](docs/tanitim/ekran/14-findik.jpg) | ![Turuncu kedi duvardaki uğur böceğine tırmanıyor, Mina'nın elleri yanaklarında](docs/tanitim/ekran/16-tirman.jpg) |
| ![Fındık'ın dolabı: fare makaranın üstünde sihirbaz kılığında, yanında on iki kıyafetin kartları](docs/tanitim/ekran/18-findik-dolabi-tr.jpg) | ![Bütün görevlerin resimli kartlarla dizildiği ekran](docs/tanitim/ekran/15-gorevler-tr.jpg) |

Şimdiki sürüm 1.2.0. Evin ilk hâli `surum-0.9.0` dalında duruyor. Ayrıntılar [oyun planında](docs/oyun-plani.md), tanıtım videosu ve itch.io metni [docs/tanitim](docs/tanitim/) klasöründe.

## Çalıştırma

Oyun Mac'te ve tarayıcıda deneniyor. Önce [Godot 4.7.2](https://godotengine.org/download) ve [Git LFS](https://git-lfs.com) kur, sonra repoyu indir. `godot` komutu terminalde çalışıyor olmalı.

| İş | Komut |
|---|---|
| Bütün kontroller; ilk indirmeden sonra bir kez çalıştır | `tools/kontrol.sh` |
| Oyunu aç | `godot --path .` |
| Yalnızca adı uyan testler | `tools/testler.sh test_nine` |
| Testler Pamuk Nine yerine Mina ile | `EV_ARKADASI=mina tools/testler.sh` |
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
| Kedinin gövdesi ve ilk kostümler | `make_cat_body.py` | `assets/cat` |
| Kawaii kıyafetler (tarifleri `cat_*.py`) | `make_cat_costumes.py` | `assets/cat` |
| Pamuk Nine | `make_nine.py` | `assets/nine` |
| Mina | `make_girl.py` | `assets/nine` |
| Fare Fındık ve kalpli kapısı | `make_findik.py` | `assets/house`, `assets/props` |
| Dokular | `make_textures.py` | `assets/textures` |
| Pati izi, kalp, tüy gibi küçük resimler | `make_marks.py` | `assets/textures` |
| Yuvarlak yazı tipi | `make_font.py` | `assets/fonts` |
| Sesler | `make_sounds.py`, `make_more_sounds.py`, `make_toy_sounds.py` | `assets/audio` |
| Müzikler | `make_music.py`, `make_karaoke.py` | `assets/music` |

- Odalardaki eşyaların yeri `tools/odalar.py` dosyasında yazar. Değiştirince `python3 tools/oda_diz.py` sahneleri, `python3 tools/kat_plani.py` kat planını yeniden kurar.
- Odaların ölçüleri `tools/blender/house_plan.py` dosyasında yazar. Değiştirince önce `make_house.py`, sonra `python3 tools/ev_sahne.py` çalıştırılır.
- Kawaii stilin kuralları (renkler, biçimler, yüzler) [kawaii rehberinde](docs/kawaii-rehberi.md) yazar.
- Tanıtım videosu iki adımda çıkar: `tools/fragman/cek.sh` çekimleri oyunun içinden kaydeder, `tools/fragman/kur.sh` Türkçe ve İngilizce videoyu kurar.

## Tarayıcı sürümü

Tarayıcıdaki çizim motoru daha basittir: seken ışığı ve yumuşak gölgeyi hesaplayamaz. Aynı görüntü şöyle elde edilir:

- **Işık:** Evin ışığı Mac sürümünde ölçülür ve kayıttan okunur (`assets/web`). Lamba, pencere, duvar ya da büyük mobilya değişirse `tools/web_isik.sh` ile yeniden ölçülür.
- **Yüzeyler:** Modeller, tarayıcı sürümü çıkarılırken `addons/web_surumu` eklentisiyle uyarlanır. Mac sürümü bundan etkilenmez.
- **İlk açılış:** Ekran kartı her malzemeyi ilk gördüğünde hazırlar ve oyun takılır. Sayfa bu işe oyuncu fareyi ilk kımıldattığında başlar, oyun inerken sürdürür (`web/isit.js`). Malzemelerin listesi eskiyince `tools/web_surum.sh` onu yeniler; bunun için Chrome gerekir.
- **Sonraki açılışlar:** Sayfa indirdiklerini tarayıcıda saklar, yeni sürüm çıkana dek yeniden indirmez.

## Dosya eklemek

Repo herkese açık. `assets/` altına giren her dosyanın kaynağı ve lisansı [KAYNAKLAR.csv](assets/KAYNAKLAR.csv) dosyasına yazılır; listeyi `python3 tools/kaynaklar.py` yeniler. Yalnızca kendi ürettiklerimiz ile CC0 ve CC-BY lisanslı dosyalar kabul edilir; kaydı olmayanı kontrol reddeder.
