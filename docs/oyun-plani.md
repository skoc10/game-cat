# Kediyi İçeri Almayın: Oyun Planı

27 Aralık 2026 · 5. taslak · İngilizce adı: *Don't Let the Cat In*

**Durum:** Bütün fazlar bitti, oyun baştan sona oynanıyor ve tarayıcıda yayında: [skoc10.github.io/game-cat](https://skoc10.github.io/game-cat/). Sıra senin denemende ([bölüm 11](#11-durum)).

> Meraklı bir kedisin. Babaannenin köy evini birbirine katıyor, kapısında "KEDİ GİREMEZ" yazan odada ne saklandığını bulmaya çalışıyorsun.

![Oyunun kapağı](tanitim/kapak-tr.png)

## 1. Kararlar

**Senin seçtiklerin**

| Konu | Karar |
|---|---|
| Görsel stil | *I Am Cat* kalitesinde stilize 3D; kutu gibi duran model yok |
| Platform ve motor | Mac ve tarayıcı, Windows kararı sonra; Godot 4.7 |
| Tarayıcı sürümü | Yalnızca görüntü Mac'teki kadar iyiyse yayınlanır, istenince geri alınabilir |
| Mac dosyası | Şimdilik indirmeye açılmıyor |
| İlk sürüm | Sadece ev, ama dopdolu: eşyalar sık ve çeşitli |
| Tema | Ülkesi belirsiz, sevimli bir köy evi |
| Hikâye | Görevler ile başı ve sonu olan küçük bir hikâye |
| Babaanne | Tatlı ve dalgın Pamuk Nine; ürkütücü değil, kızınca komik |
| Kıyafet dolabı | Tüy rengi, gözler, şapka, boyunluk, kıyafet ve gözlük oyuncunun seçimi |
| Görev saati | Görev gelince saat titrer ve "dıt" der; görev önce saatte, sonra ekranın üstünde küçük bir kutuda çıkar |
| Görev veren | Fanustaki kurnaz balık |
| Gelir | Tamamen ücretsiz: reklam yok, satın alma yok |

**Yaparken değişenler**

- **Modeller ve müzik:** Hazır model kullanmadık. Eşyaların, Nine'nin, kedinin, Lokma'nın ve yedi müziğin hepsi bu oyun için betikle üretildi. Dışarıdan gelen tek şey dokuz gerçek kayıt: kırılma ve miyav sesleri (CC0).
- **Para harcanmadı:** Satın alınan model, ses ya da araç yok.
- **Balığın adı:** Lokma. İngilizcede Lokma "Morsel", Pamuk Nine "Nana Cotton" olur.
- **Dil:** Menüler Türkçe ve İngilizce. Karakterler anlamsız mırıltılarla konuşuyor, böylece dublaj gerekmiyor.
- **Yayın yeri:** Önce GitHub Pages'te, tarayıcıda. itch.io ve Steam kararı sonra (bölüm 10).

## 2. Orijinalden neyi alıyoruz, neyi değiştiriyoruz

Oyun türü ve mekanikler serbestçe kullanılabilir. İsim, karakter, model, ses, görev metni ve arayüz çizimi ise kopyalanamaz; oyunun ücretsiz olması bunu değiştirmez. (Bu genel ilkedir, hukuki görüş değildir.)

| Aynı kalan | Bizde farklı olan |
|---|---|
| Kedinin gözünden, patilerle oynanış | Patiyi bilgisayar faresiyle yönlendirip eşyayı yavaş yavaş itebilirsin |
| Babaannenin evinde yaramazlık | Yeni ev, yeni babaanne; kedinin görünüşünü ve adını oyuncu seçer |
| Görev listesi ve sırayla açılan odalar | Bütün görevler yeni; kol saatine gelir, seviye puanı yerine anahtar toplanır |
| Kızınca kovalayan babaanne | Dalgın Nine geç fark eder, neden kovaladığını unutur; gönlü de alınabilir |
| Mini oyunlar ve kostümler | Kostümler parayla değil, evde bulunan düğmelerle açılır |
| Fizikle devrilen, kırılan eşyalar | Aynı fikir, özgün eşyalar |

Orijinalin oyuncu yorumlarında en çok geçen şikayetler bizim için birer kural oldu:

| Oyuncuların şikayeti | Bizim kuralımız |
|---|---|
| Sürekli reklam, reklam izleten görevler | Reklam ve satın alma hiç yok |
| Görev eşyası kaybolunca oyun tıkanıyor | Görev eşyası kaybolmaz; kırılır ya da düşerse yerine döner |
| Toplanan balıkların harcanacak yeri yok | Her düğme bir kostüme gider |
| Bazı görevlerde ne yapılacağı belirsiz | Fanusa pati atınca Lokma paniğe kapılıp ipucu verir |
| Yeni bölümde donma ve çökme | Her sürümden önce bütün görevler otomatik testten geçer |

## 3. Hikâye

**Açılış.** Yağmurlu bir gece Pamuk Nine, kapısındaki sırılsıklam kediyi eve alır. Aradan neredeyse bir yıl geçer, ev artık senindir. Sonra bir sabah bütün kapılar kapanır ve sana yalnızca salon ile hol kalır. Holün ucundaki kapıda "KEDİ GİREMEZ" yazar, geceleri altından ışık sızar.

**Gelişme.** Salondaki fanusta yaşayan Lokma, akşam yemeğin olmamak için bir hikâye uydurur: kilitli odada dünyanın en büyük balığı saklanıyordur. Kapının dört kilidi vardır, yedek anahtarları da dalgın Nine evin dört odasında unutmuştur. Sen ortalığı karıştırıp anahtarları ararken Nine fanusu her seferinde başka bir odada bırakır, böylece Lokma hep yanında olur. Her bölüm günün başka bir saatinde geçer: sabah salon, öğle mutfak, ikindi banyo, akşam yatak odası.

**Final.** Gece kapı açılır ve Lokma'nın yalanı beklenmedik biçimde doğru çıkar: içeride gerçekten dev bir balık vardır, ama pastadan. Nine, eve gelişinin birinci yılı için balık şeklinde bir pasta ve bir kedi evi hazırlamış, sürpriz bozulmasın diye kapıları kapatmıştır. Pastanın üstünde kedinin adı yazar. Duvar ise oyun boyunca yaptığın yaramazlıkların fotoğraflarıyla kaplıdır.

Bu fotoğraflar hazır resim değil. Oyun her görev biterken o andan gerçek bir kare çeker, finalde herkes kendi oyununu görür.

Finalden sonra ev serbest oyuna açık kalır.

## 4. Oynanış

### Döngü

1. Kol saatine bir görev gelir: saat titrer, "dıt" der, görevi gösterir. Sonra ekranın üstünde küçük bir kutu çıkar, örneğin "5 eşya kırma görevi geldi".
2. Yaramazlığı yap. Gürültü ve dağınıklık Nine'nin dikkatini çeker.
3. Kaç, saklan ya da gönlünü al.
4. Bir odada beş görevi bitirince o odanın anahtar görevi gelir. Böylece kimse tek bir zor göreve takılmaz.
5. Bulduğun anahtar hem sıradaki odayı hem kırmızı kapıdaki dört kilitten birini açar.

### Kontroller

| İş | Klavye ve fare | Gamepad |
|---|---|---|
| Yürü / koş | WASD ya da ok tuşları / Shift | Sol çubuk / sol çubuğa bas |
| Bak | Fare | Sağ çubuk |
| Sinsice yürü | C | B |
| Zıpla (basılı tut: yükseğe) | Boşluk | A |
| Pati at, tırmala | Sol tık ya da Q | RT |
| Patiyi uzat ve it | Sol tık ya da Q basılı + fare | RT basılı + sağ çubuk |
| Ağzınla tut / bırak | Sağ tık ya da E | LT |
| Fırlat | Sağ tık ya da E basılı, sonra bırak | LT basılı, sonra bırak |
| Miyavla | F | X |
| Saate bak | Tab | Y |
| Odayı topla | R | View |
| Menü | Esc | Menu |
| Menüde seç / geri | Enter / Esc | A / B |

Q ve E, MacBook'un dokunmatik yüzeyiyle oynamayı kolaylaştırır. Sinsice yürümek Ctrl'de değil, çünkü macOS Ctrl ile yapılan sol tıkı sağ tık sayıyor.

Oyunun imza hareketi patiyle itmek: bardağı masanın kenarına santim santim sürerken Nine'nin gözünün içine bakabilirsin.

### Pamuk Nine

Tatlı, dalgın ve unutkan. Yaramazlığı geç fark eder, kızınca da neden kovaladığını unutabilir. Oyunun komedisi en çok buradan gelir.

| Durum | Ne zaman | Ne yapar |
|---|---|---|
| Sakin | Ortalık sessizken | Örgü örer, yemek yapar, uyuklar, satranç düşünür |
| Meraklı | Ses duyunca ya da dağınıklık görünce | Birkaç saniye sonra fark eder, gelir, "bunu ben mi yaptım?" der gibi bakınır |
| Kızgın | Seni üst üste iş üstünde görüp siniri dolunca | Süpürgeyi, bazen de yanlışlıkla tahta kaşığı kapar ve kovalar |
| Unuttu | Seni kısa süre gözden kaybedince | Durur, ne yaptığını hatırlamaya çalışır, işine döner |
| Yakaladı | Sana yetişince | Ensenden tutup taşıma kutusuna ya da çamaşır sepetine koyar; birkaç zıplamayla çıkarsın |
| Yumuşamış | Gönlünü alınca | Seni sever, bir süre yaramazlıkları görmezden gelir |

- Oda ilerledikçe biraz daha çabuk fark eder; yoksa oyun fazla kolay kalır.
- Kızmadan önce her zaman bir işaret verir; kovalamaca adil hissettirmeli.
- Yükseklere yetişemez ama süpürgeyle dürter, yani dolap tepesi sonsuza dek güvenli değildir.
- Gözlüğü yoksa ancak burnunun dibini görür. Telefonu çaldırırsan işini bırakıp konuşmaya gider.
- Yakalanmak ilerlemeyi silmez.
- Nine yaralanmaz. Şaşırır, söylenir, sonra işine döner.

### Lokma

Küçük, tombul, mavi bir süs balığı. Dikkatini kendinden uzak tutmak için sana durmadan yaramazlık fikri verir. Takıldığında fanusa bir pati atman yeter: paniğe kapılıp ipucu verir. Fanus kırılmaz, Lokma da yenmez.

### Kıyafet dolabı

Evde 40 parlak düğme saklı: hol dahil beş mekânın her birinde sekiz tane. Dolap ana menüden, duraklatma menüsünden ya da salondaki mavi dolaba pati atınca açılır.

| Yuva | Seçenek | Baştan açık |
|---|---|---|
| Tüy | 12 | 6 |
| Göz rengi | 8 | 4 |
| Şapka | 8 | 2 |
| Boyunluk | 6 | 2 |
| Kıyafet | 6 | 2 |
| Gözlük | 3 | 2 |

Kalan 25 parça düğme buldukça açılır. Seçtiklerin patilerinde, aynalarda ve final fotoğraflarında görünür.

## 5. Ev ve görevler

![Evin kat planı](ev-plani.svg)

Ev yaklaşık 12 × 9 metre, ama 25 santimlik bir kedi için kocaman. İçinde 75 parça mobilya ve 399 hareketli eşya var. Kedi geçitleri kovalamacada köşeye sıkışmayı önler.

Toplam 33 oda görevi, dört mini oyun ve bir final var. Hedef süre 2-3 saat; gerçek süreyi senin denemen gösterecek.

### Salon (oynanışı öğretir)

1. **Şangır Şungur:** Beş eşya kır.
2. **Kadife İmza:** Üç koltuğun üçüne de tırnak izi bırak.
3. **Çarpık Galeri:** Duvardaki tabloları yamult.
4. **Kucak Nöbeti** *(gönül alma)*: Örgü ören Nine'nin kucağında mırla.
5. **Şah ve Mat:** Nine hamlesini düşünürken satranç taşlarını tek tek yere it.
6. **Yumak Felaketi:** Örgü yumağını üç sandalyeye dola.
7. **Vazo Dominosu:** Raftaki vazoları art arda devir.
8. **Sarkaç Sörfü:** Sarkacı yakala, ayaklı saati durdur.
9. **Soba Üstü** *(anahtar)*: Nine uyuklarken sobanın üstündeki saatin arkasından anahtarı al.

*Mini oyun, Yer Lav:* Yere değmeden mobilyadan mobilyaya dolaş.

### Mutfak

1. **Pasta Müfettişi:** Soğumaya bırakılan iki pastadan da birer ısırık al.
2. **Kapak Orkestrası:** Askıdaki tavaların hepsini hızla yere indir.
3. **Süt Şelalesi:** Süt sürahisini masadan aşağıdaki kâseye devir.
4. **Un Hayaleti:** Un çuvalını devir, bembeyaz ol ve Nine'yi korkut.
5. **Kaşık Servisi** *(gönül alma)*: Nine'nin düşürdüğü tahta kaşığı ona geri götür.
6. **Kruvasan Kaçakçılığı:** Üç kruvasanı Nine'ye görünmeden salondaki minderine taşı.
7. **Reçel İzi:** Reçele basıp temiz zemine pati izleri bırak.
8. **En Üst Raf** *(anahtar)*: Raflara tırmanıp içinde anahtar olan kavanozu aşağı it.

*Mini oyun, Elma Bowlingi:* Holde elma fırlatıp kedi biçimli tahta lobutları devir.

### Banyo

1. **Ördek Donanması:** Beş lastik ördeği küvete indir.
2. **Buğulu İmza:** Buğulanan aynaya pati izini bırak.
3. **Köpük Taşkını:** Şampuanları küvete devir, köpük yerlere taşsın.
4. **Gözlük Servisi** *(gönül alma)*: Nine'nin kaybettiği gözlüğü ona götür.
5. **Havlu Dağı:** Temiz havluları yere indir ve üstünde uyu.
6. **Kâğıt Maratonu:** Tuvalet kâğıdını banyodan salona kadar aç.
7. **Soğuk Duş:** Nine küveti silerken suyu aç.
8. **Lavabo Asansörü** *(anahtar)*: Gidere düşen anahtarı, lavaboyu doldurarak yüzeye çıkar.

*Mini oyun, Sabun Pisti:* Sabunlu zeminde en uzağa kay.

### Yatak odası

1. **Tüy Fırtınası:** Yastıkları parçala, odayı tüye boğ.
2. **Şapka Defilesi:** Odadaki beş şapkayı sırayla tak.
3. **Öteki Kedi:** Aynadaki yansımana meydan oku.
4. **Alarm Sabotajı:** Çalar saati yatağın altına sakla ve çalmasını bekle.
5. **Dolap Dağcısı:** Dolabın tepesine çık, oradaki kutuları aşağı it.
6. **Bavul Pususu:** Bavula saklan, Nine yaklaşınca fırla.
7. **Battaniye** *(gönül alma)*: Üşüyen Nine'nin üstünü ört.
8. **Yastık Altı** *(anahtar)*: Uyuyan Nine'yi uyandırmadan yastığının altındaki anahtarı al.

*Mini oyun, Işık Avı:* Aynadan yansıyan ışık lekesini yakala.

### Kırmızı kapı

**Kedi Giremez** *(final)*: Dört anahtarla kapıyı aç.

## 6. Görsel kaliteye nasıl ulaştık

İlk düşüncemiz ücretsiz gerçekçi modelleri tek bir stile çevirmekti. Denemeler, bütün eşyaları baştan betikle üretmenin hem daha tutarlı durduğunu hem de lisans derdi bırakmadığını gösterdi.

1. **Biçim:** Blender betikleri her eşyayı yuvarlak kenarlı ve hafif tombul üretir. Kırılabilen her eşyanın parçalı hali de aynı betikten çıkar.
2. **Doku:** Ahşap, kumaş, duvar kâğıdı ve porselen ortak bir sıcak renk paletinden gelir.
3. **Işık:** Güneş, pencereler ve lambalar günün beş ayrı saatine göre değişir. Işığın duvardan duvara yansıması oyun sırasında hesaplanır.
4. **Kürk:** Kedinin gövdesi ve patileri üst üste ince katmanlarla tüylü görünür. Una bulanınca bembeyaz olur.
5. **Pamuk Nine:** Yumuşak yüzlü, toplu saçlı, önlüklü. Örer, sever, şaşırır, kovalar, uyur; yüzü ruh haline göre değişir.
6. **Aynalar:** Banyo ve yatak odasındaki aynalarda kedini kıyafetleriyle görürsün.

### Lisans kuralı

`game-cat` reposu GitHub'da **herkese açık**. Bu yüzden:

- Repoya yalnızca kendi ürettiklerimiz ile CC0 ve CC-BY lisanslı dosyalar girer.
- Her dosyanın kaynağı, sahibi ve lisansı `assets/KAYNAKLAR.csv` dosyasına yazılır; kaydı olmayan dosyayı otomatik kontrol reddeder.

## 7. Teknik yapı

- **Temel:** Godot 4.7.2, GDScript, Forward+ görüntüleme, Jolt fizik.
- **Tek olay akışı:** Her yaramazlık tek bir olay üretir: ne oldu, nerede, ne kadar gürültülü. Görevler, Nine'nin kulakları, siniri ve fotoğraf sistemi aynı olayı dinler.
- **Odalar veri dosyası:** Mobilya ve eşyaların yeri `tools/odalar.py` içinde yazar, sahneleri `tools/oda_diz.py` kurar.
- **Otomatik testler:** 186 test her görevi baştan sona oynar; Nine'nin tepkilerini, kaydı, menüleri ve gamepad'i de dener. Rastgele tuşlara basan bir oyuncu ayrıca çökme arar.
- **Görüntü denetimi:** Yedi sabit açıdan oda resimleri kayıtlı. Bir değişiklik görüntüyü bozarsa betik gösterir.
- **Kare hızı:** Bu Mac'te bütün odalarda ve kovalamacada saniyede 60 kare. Oyun, ekran kartına göre kaliteyi kendi seçer; ağır bir uygulama araya girerse 3B görüntüyü kademe kademe küçültüp sonra geri büyütür.
- **Kayıt:** Oyun kendiliğinden kaydeder. Dosya bozulursa silinmez, `.bozuk` uzantısıyla kenara konur ve oyun yine açılır. Tarayıcıda kayıt o tarayıcıda durur.
- **Ses:** Bütün müzikler aynı yükseklikte. En gürültülü anda bile cızırtı yok.

**Tarayıcı sürümü**

Tarayıcıdaki çizim motoru seken ışığı, yumuşak güneş gölgesini ve köşe gölgesini hesaplayamıyor. İlk hâli bu yüzden Mac'tekinden belirgin biçimde kötüydü. Şimdi:

- Seken ışık altı saat için Mac sürümünde ölçülüp kayda alındı, tarayıcı onu okuyor.
- Güneşi, gölgesini ve köşe gölgesini oyunun kendi gölgelendiricileri hesaplıyor.
- Aynı sahneler iki sürümde çekilip yan yana kondu; odalar, tüyler, aynalar ve kıyafetler aynı görünüyor. Küçük farklar: fırın ve televizyon camı biraz daha yeşil, yıldızlar hafif yeşilimsi, eşyaların yere değdiği yerdeki gölge biraz daha açık.
- İlk açılışta ekran kartı 300'den çok küçük programı hazırlıyor. Sayfa bunu oyun inerken yapıyor; önceden oyun 19 saniye donuyor, sonra da her yeni şeyde takılıyordu.
- İndirilenleri sayfa saklıyor, 70 MB yalnızca ilk açılışta iniyor. İndirme yarıda koparsa sayfa söylüyor; yeniden denenince yalnızca eksik dosya iniyor.

| Ölçüm (M3 Pro) | Chrome | Safari'nin motoru |
|---|---|---|
| İlk açılışta hazırlık, indirmeyle aynı anda | 16 sn | 19 sn |
| Sonraki açılışlar | 5 sn | 6 sn |
| En ağır sahnelerde hız (sınır kaldırılınca) | Saniyede 68-80 kare | Ölçülmedi |

**Yolda öğrendiklerimiz**

- **Kırılmayı çarpmanın sertliği belirliyor.** Halıya düşen kupa sağlam kalıyor, tahtaya düşen kırılıyor. Yani oyuncu nereye ittiğini düşünmek zorunda.
- **Retina ekran pahalı.** 3B görüntü bu yüzden ekrandan biraz küçük çizilip akıllıca büyütülüyor; yazılar tam çözünürlükte kalıyor.
- **Mac imzası Türkçe harfe takılıyor.** Uygulamanın içindeki programın adında Türkçe harf varsa macOS imzayı geçersiz sayıyor. Çıkarma betiği bunu kendisi çözüyor, görünen ad değişmiyor.
- **Fragman çekmek hata da buluyor.** Kamera Nine'nin yanına gidince uçuşan tüylerin yanlış yerde doğduğu ve fanusun fazla buğulu olduğu ortaya çıktı; ikisi de düzeldi.

```text
game-cat/
├── game/
│   ├── player/      kedi, patiler, ağız, kürk, saat, kıyafetler
│   ├── nine/        Pamuk Nine'nin davranışları, duyuları ve hareketleri
│   ├── world/       ev, odalar, eşyalar, kırılma, su, ışık, aynalar
│   ├── missions/    görevler, mini oyunlar, görev metinleri
│   ├── story/       açılış, final ve fotoğraf duvarı
│   ├── audio/       sesleri ve müzikleri çalan betikler
│   └── ui/          menüler, görev kutusu, dolap, dil dosyaları
├── assets/          modeller, dokular, sesler, müzikler ve KAYNAKLAR.csv
├── addons/          modelleri tarayıcıya uyarlayan ve ışık hesabını başlatan eklentiler
├── web/             oyunun sayfası ve sayfanın yükleme betikleri
├── tools/           kontrol, sürüm, yayın ve görüntü denetimi betikleri
│   ├── blender/     modelleri, dokuları, sesleri ve müzikleri üreten betikler
│   ├── fragman/     tanıtım videosu ve kapak
│   └── web_golge/   sayfanın önceden hazırlayacağı malzemeleri toplayan tur
├── tests/           oyunun testleri ve oda resimleri
├── docs/            bu plan, kat planı
│   └── tanitim/     itch.io metni, kapak, ekran görüntüleri, videolar
└── build/           çıkan sürümler; repoya girmez
```

## 8. Yol haritası

| Faz | Ortaya çıkan | Durum |
|---|---|---|
| 0. Kurulum | Araçlar, proje iskeleti, lisans kontrolü | Bitti |
| 1. Kedi hissi | Yürüme, zıplama, itme, tutma, kırma | Bitti, sen denedin |
| 2. Görsel sınav | Son görünümde salon, tüylü patiler, yeni Nine | Bitti, görünüşü sen onaylayacaksın |
| 3. Babaanne | Duyular, sinir, kovalamaca, unutma, yakalanma ve kaçış | Bitti |
| 4. İlk bölüm | Salonun görevleri, Lokma, dolap, kayıt, fotoğraf sistemi | Bitti |
| 5. Evin kalanı | Mutfak, banyo, yatak odası | Bitti |
| 6. Final ve cila | Kilitli oda, açılış, müzik, ayarlar, gamepad, iki dil | Bitti |
| 7. Yayın | Tarayıcı sürümü, itch.io metni, tanıtım videosu, jenerik | Tarayıcıda **yayında**; itch.io dosyaları hazır, karar senin |

**Sırada:** Sen oynarsın, notlarını yazarsın, ben düzeltirim. Sen "tamam" deyince sürüm numarası 1.0 olur.

## 9. Riskler

| Risk | Durum |
|---|---|
| Oyunun eğlencesi ve zorluğu yalnızca testlerle ölçüldü | En önemli bilgi senin denemenden gelecek |
| Sesleri ben duyamıyorum | Yükseklikler ölçüldü; kulağa hoş gelip gelmediğini sen söyleyeceksin |
| Oyun tek bir Mac'te denendi (M3 Pro) | Zayıf Mac'ler için düşük ayar var ama gerçek cihazda denenmedi |
| Tarayıcı sürümü Windows'ta ve Firefox'ta denenmedi | Chrome'da ve Safari'nin motorunda baştan denendi; biri sorun bildirirse bakarız |
| Safari, yedi gün uğranmayan sitenin kaydını silebiliyor | Sayfa bunu Safari'de yazıyor; uzun ara verecek oyuncu için Chrome ya da Mac sürümü daha güvenli |
| Çok kişi oynarsa GitHub'ın aylık sınırı dolar | Sayfa için önerilen üst sınır ayda 100 GB, yani yaklaşık 1.400 ilk açılış; dolarsa itch.io'ya taşınır |
| Gerçek gamepad ile denenmedi | Tuşlar yazılımla denendi; gamepad'in varsa bir kez dene |
| Oyun *I Am Cat*'in kopyası sayılır | Bölüm 2'deki ayrım, özgün isim ve görevler, lisans kaydı |
| Yere yakın birinci şahıs kamera mide bulandırır | Görüş açısı ayarı, kapatılabilir kamera sallantısı |
| Apple onayı olmadan macOS oyunu başta engeller | Sayfa metninde açma adımları yazıyor; kalıcı çözüm Apple üyeliği |
| Kapsam büyür | Yeni mekân ve fikirler ilk sürümden sonraya yazılır |

## 10. Maliyet

Şu ana kadar harcanan: **0 $**

| Kalem | Tutar | Gerekli mi? |
|---|---|---|
| Godot, Blender, sesler ve modeller | 0 $ | Evet |
| GitHub Pages'te ve itch.io'da yayın | 0 $ | Evet |
| Apple geliştirici üyeliği | Yılda yaklaşık 99 $ | İsteğe bağlı |
| Steam başvurusu | 100 $ | İsteğe bağlı |

- **Apple:** Üyelik olmadan oyuna Apple onaylı imza atamayız. İnternetten indirilen onaysız oyunu macOS başta engeller, oyuncunun Sistem Ayarları'ndan izin vermesi gerekir.
- **Steam:** Ücret ancak oyun 1.000 $ gelire ulaşınca iade ediliyor, yani ücretsiz oyunda geri gelmez. Ödemeden sonra en az 30 gün beklemek, "yakında" sayfasını da en az iki hafta açık tutmak gerekiyor.

## 11. Durum

**Oyun tarayıcıda yayında, senin denemeni bekliyor (27 Aralık 2026, sürüm 0.9.0)**

| İş | Sonuç |
|---|---|
| Ev | Altı mekân: salon, mutfak, hol, banyo, yatak odası ve kırmızı kapının ardı |
| Görevler | 33 oda görevi, 4 mini oyun, final; hepsi otomatik testle baştan sona bitiyor |
| Karakterler | Pamuk Nine, Lokma ve 43 parçalık dolabıyla kedi |
| Ses | 165 ses, 7 müzik |
| Hız | Bu Mac'te her odada saniyede 60 kare |
| Otomatik testler | 186 test geçiyor; rastgele tuşlara basan oyuncu 20 dakikalık oyunda hata bulmadı |
| Tarayıcı sürümü | [skoc10.github.io/game-cat](https://skoc10.github.io/game-cat/); görüntüsü Mac sürümüyle aynı, ilk açılışta 70 MB iner |
| Tanıtım | Türkçe ve İngilizce video, kapak, ekran görüntüleri, itch.io metni ([tanitim](tanitim/itch-sayfasi.md)) |

**Senden beklediklerim**

1. [Tarayıcıda](https://skoc10.github.io/game-cat/) ya da `build/mac/Kediyi İçeri Almayın.app` dosyasına çift tıklayıp baştan sona oyna. Bir oturuşta bitirmen gerekmez, oyun kendisi kaydeder.
2. Oynarken şunlara bak:
   - Pamuk Nine artık sevimli mi?
   - Kovalamaca komik mi, adil mi? Nine fazla mı kör, fazla mı sert?
   - Takıldığın görev oldu mu? Lokma'nın ipucu yetti mi?
   - Saatin titremesi, "dıt" sesi ve yukarıdaki kutu istediğin gibi mi?
   - Dolapta eksik bulduğun bir şey var mı?
   - Kameradan miden bulanıyor mu?
3. Kulağına güveniyorum: Nine'nin sesi, horlaması ve mırıldanması; kedinin mırlaması; ördek, çalar saat, telefon, radyo ve soba; müziklerin yüksekliği; yağmur ve gök gürültüsü.
4. Gamepad'in varsa bir kez onunla da oyna.

**Tarayıcı sürümünü geri almak istersen**

`tools/web_yayin.sh kaldir` komutu sayfayı kapatır ve yayın dalını siler; Mac sürümüne dokunmaz. Aynı iş GitHub'da Settings → Pages → Unpublish site ile de yapılır. Tarayıcı işinden önceki hâl `surum-0.9.0` dalında duruyor.

**Senin kararını bekleyenler**

| Karar | Önerim |
|---|---|
| itch.io'da da yayınlayalım mı? | Önce sen oyna; itch.io tarayıcı oyunlarını da sunuyor, çok kişi oynarsa oraya taşınabilir |
| Mac dosyası indirmeye açılsın mı? | Tarayıcı sürümü yetiyorsa gerek yok |
| Jenerikte adın nasıl geçsin? | Şimdi "Fikir ve yönetim: oyunun sahibi" yazıyor |
| Apple üyeliği alınsın mı? | İlk yayında gerek yok; oyuncular açarken zorlanırsa düşünürüz |
| Windows sürümü yapılsın mı? | Mac sürümü oturduktan sonra; denemek için bir Windows bilgisayar gerekir |
| Steam'e çıkılsın mı? | itch.io'daki ilgiye göre |

## Kaynaklar

26 ve 27 Aralık 2026'da bakıldı.

- Oyun: [Google Play](https://play.google.com/store/apps/details?id=com.NewFolderGames.IAmCat&hl=en), [App Store](https://apps.apple.com/app/id6740168334), [Steam](https://store.steampowered.com/app/3016840/I_Am_Cat/), [AppiReview](https://appireview.pages.dev/com.NewFolderGames.IAmCat), [MP1st incelemesi](https://mp1st.com/reviews/i-am-cat-review-meowtastic), [BlueStacks rehberi](https://www.bluestacks.com/blog/game-guides/i-am-cat/iac-beginners-guide-en.html)
- Sesler: [BigSoundBank](https://bigsoundbank.com) (kırılma ve miyav kayıtları, CC0)
- Araçlar: [Godot lisansı](https://godotengine.org/license/), [Godot macOS dışa aktarma](https://docs.godotengine.org/en/stable/tutorials/export/exporting_for_macos.html), [Git LFS kotası](https://docs.github.com/en/billing/concepts/product-billing/git-lfs) (ücretsiz hesapta 10 GiB)
- Tarayıcı: [Godot web dışa aktarma](https://docs.godotengine.org/en/stable/tutorials/export/exporting_for_web.html), [GitHub Pages sınırları](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits), [Safari'nin yedi gün kuralı](https://webkit.org/blog/10218/full-third-party-cookie-blocking-and-more/)
- Yayın: [itch.io SSS](https://itch.io/docs/creators/faq), [itch.io kalite kuralları](https://itch.io/docs/creators/quality-guidelines) (yapay zekâ beyanı), [Mac'te onaysız uygulama açmak](https://support.apple.com/en-us/102445), [Steam başvuru ücreti](https://partner.steamgames.com/doc/gettingstarted/appfee), [Steam yayın süreci](https://partner.steamgames.com/doc/gettingstarted/onboarding), [Apple Developer ID](https://developer.apple.com/support/developer-id)
