# Kediyi İçeri Almayın: Oyun Planı

1 Ocak 2027 · 7. taslak · İngilizce adı: *Don't Let the Cat In*

**Durum:** Yeni sürüm (1.1.0) yayında: [skoc10.github.io/game-cat](https://skoc10.github.io/game-cat/). Görevleri artık duvarda yaşayan fare Fındık veriyor, seçtiğin görev bitene kadar ekranda kalıyor, kedi her yere tırmanıyor. Ayrıntısı [bölüm 11'de](#11-durum).

> Meraklı bir kedisin. Şeker renkli kocaman bir evi birbirine katıyor, kapısında "KEDİ GİREMEZ" yazan odada ne saklandığını bulmaya çalışıyorsun.

![Oyunun kapağı](tanitim/kapak-tr.png)

## 1. Kararlar

**Senin seçtiklerin**

| Konu | Karar |
|---|---|
| Görsel stil | *I Am Cat* kalitesinde stilize 3D, baştan aşağı kawaii; kutu gibi duran model yok |
| Platform ve motor | Mac ve tarayıcı, Windows kararı sonra; Godot 4.7 |
| Tarayıcı sürümü | Yalnızca görüntü Mac'teki kadar iyiyse yayınlanır, istenince geri alınabilir |
| Mac dosyası | Şimdilik indirmeye açılmıyor |
| İlk sürüm | Sadece ev, ama dopdolu: eşyalar sık ve çeşitli |
| Tema | Ülkesi belirsiz, büyük ve kawaii bir ev: tombul mobilyalar, şeker renkleri, gülümseyen eşyalar |
| Kedinin eşyaları | Tırmalama direği, tırmanma rafları, kedi ağacı, köprü, top havuzu, tünel, koşu tekeri… Taşıma kutusu olduğu gibi kaldı |
| Hikâye | Görevler ile başı ve sonu olan küçük bir hikâye |
| Ev arkadaşı | Oyunun başında sen seçersin: tatlı ve dalgın Pamuk Nine ya da 15 yaşında, anime tarzı Mina. İkisinin de onar kawaii takımı var |
| Görevler | Bol, ilginç ve eğlenceli; çoğu evdeki yeni eşyalarla oynanıyor |
| Kıyafet dolabı | Tüy rengi, gözler, şapka, boyunluk, kıyafet, gözlük; sırta, kuyruğa ve patilere takılanlar oyuncunun seçimi |
| Görev saati | Görev gelince saat titrer ve "dıt" der; görev önce saatte, sonra ekranın üstünde küçük bir kutuda çıkar |
| Görev veren | Duvardaki fare Fındık: her odada kalpli küçük bir kapısı var, görevi verir, nasıl yapılacağını anlatır, yerini gösterir |
| Görevin süresi | Yok: seçilen görev yapılana ya da menüden değiştirilene kadar ekranda kalır |
| Tırmanma | Kedi duvara, dolaba, perdeye, direğe; tırnağının tutunduğu her yere tırmanır |
| App Store | Hedef hem iPhone ve iPad hem Mac; yeni ekranlar dokunmaya uygun çiziliyor |
| Gelir | Tamamen ücretsiz: reklam yok, satın alma yok |

**Yaparken değişenler**

- **Modeller ve müzik:** Hazır model kullanmadık. Eşyaların, Nine'nin, Mina'nın, kedinin, Lokma'nın ve sekiz müziğin hepsi bu oyun için betikle üretildi. Dışarıdan gelen tek şey dokuz gerçek kayıt: kırılma ve miyav sesleri (CC0).
- **Para harcanmadı:** Satın alınan model, ses ya da araç yok.
- **Adlar:** Balık Lokma, fare Fındık. İngilizcede Lokma "Morsel", Fındık "Hazel", Pamuk Nine "Nana Cotton" olur; Mina her dilde Mina.
- **Dil:** Menüler Türkçe ve İngilizce. Karakterler anlamsız mırıltılarla konuşuyor, böylece dublaj gerekmiyor.
- **Yayın yeri:** Önce GitHub Pages'te, tarayıcıda. itch.io ve Steam kararı sonra (bölüm 10).

## 2. Orijinalden neyi alıyoruz, neyi değiştiriyoruz

Oyun türü ve mekanikler serbestçe kullanılabilir. İsim, karakter, model, ses, görev metni ve arayüz çizimi ise kopyalanamaz; oyunun ücretsiz olması bunu değiştirmez. (Bu genel ilkedir, hukuki görüş değildir.)

| Aynı kalan | Bizde farklı olan |
|---|---|
| Kedinin gözünden, patilerle oynanış | Patiyi bilgisayar faresiyle yönlendirip eşyayı yavaş yavaş itebilirsin |
| Babaannenin evinde yaramazlık | Yeni ev, yeni babaanne; kedinin görünüşünü ve adını oyuncu seçer |
| Görev listesi ve sırayla açılan odalar | Bütün görevler yeni; duvardaki fare Fındık verir, seviye puanı yerine anahtar toplanır |
| Kızınca kovalayan babaanne | Dalgın Nine geç fark eder, neden kovaladığını unutur; gönlü de alınabilir |
| Mini oyunlar ve kostümler | Kostümler parayla değil, evde bulunan düğmelerle açılır |
| Fizikle devrilen, kırılan eşyalar | Aynı fikir, özgün eşyalar |

Orijinalin oyuncu yorumlarında en çok geçen şikayetler bizim için birer kural oldu:

| Oyuncuların şikayeti | Bizim kuralımız |
|---|---|
| Sürekli reklam, reklam izleten görevler | Reklam ve satın alma hiç yok |
| Görev eşyası kaybolunca oyun tıkanıyor | Görev eşyası kaybolmaz; kırılır ya da düşerse yerine döner |
| Toplanan balıkların harcanacak yeri yok | Her düğme bir kostüme gider |
| Bazı görevlerde ne yapılacağı belirsiz | Her görevin adım adım anlatımı var; Fındık aranan şeyin yerini de gösterir |
| Yeni bölümde donma ve çökme | Her sürümden önce bütün görevler otomatik testten geçer |

## 3. Hikâye

**Açılış.** Yağmurlu bir gece Pamuk Nine, kapısındaki sırılsıklam kediyi eve alır. Aradan neredeyse bir yıl geçer, ev artık senindir. Sonra bir sabah bütün kapılar kapanır ve sana yalnızca salon, kedi odası ile hol kalır. Holün ucundaki kapıda "KEDİ GİREMEZ" yazar, geceleri altından ışık sızar.

**Gelişme.** Salondaki fanusta yaşayan Lokma, akşam yemeğin olmamak için bir hikâye uydurur: kilitli odada dünyanın en büyük balığı saklanıyordur. Kapının dört kilidi vardır, yedek anahtarları da dalgın Nine evin dört odasında unutmuştur. Sen ortalığı karıştırıp anahtarları ararken Nine fanusu her seferinde başka bir odada bırakır, böylece Lokma hep yanında olur. Her bölüm günün başka bir saatinde geçer: sabah salon, öğle mutfak, ikindi banyo, akşam yatak odası. Evin duvarlarında yaşayan fare Fındık da işin içindedir: her taşın altını bilir ve yaramazlık sevdiği için sana yol gösterir.

**Mina'yı seçersen** hikâye aynıdır, kahramanı değişir: seni kapıda bulan, kapıları kilitleyen ve kovalayan Mina olur. Sözleri de kendine göredir; seni kovalarken "Gel buraya, minik canavar!" diye bağırır.

**Final.** Gece kapı açılır ve Lokma'nın yalanı beklenmedik biçimde doğru çıkar: içeride gerçekten dev bir balık vardır, ama pastadan. Nine, eve gelişinin birinci yılı için balık şeklinde bir pasta ve bir kedi evi hazırlamış, sürpriz bozulmasın diye kapıları kapatmıştır. Pastanın üstünde kedinin adı yazar. Duvar ise oyun boyunca yaptığın yaramazlıkların fotoğraflarıyla kaplıdır.

Bu fotoğraflar hazır resim değil. Oyun her görev biterken o andan gerçek bir kare çeker, finalde herkes kendi oyununu görür.

Finalden sonra ev serbest oyuna açık kalır.

## 4. Oynanış

### Döngü

1. Duvardaki kalpli kapıya pati at ya da H'ye bas: Fındık sana görev verir, nasıl yapılacağını anlatır, istersen yerini gösterir. G ile açılan görevler ekranından da istediğin görevi seçebilirsin.
2. Görev kol saatine düşer: saat titrer, "dıt" der. Ekranın üstündeki kutu görev bitene ya da sen değiştirene kadar orada kalır. Yaramazlığı yap; gürültü ve dağınıklık Nine'nin dikkatini çeker.
3. Kaç, saklan ya da gönlünü al.
4. Bir odada sekiz görevi bitirince o odanın anahtar görevi gelir; kalanlar kaybolmaz, listede bekler. Böylece kimse tek bir zor göreve takılmaz. Her dört görevde bir de mini oyun açılır.
5. Bulduğun anahtar hem sıradaki odayı hem kırmızı kapıdaki dört kilitten birini açar.

### Kontroller

| İş | Klavye ve fare | Gamepad |
|---|---|---|
| Yürü / koş | WASD ya da ok tuşları / Shift | Sol çubuk / sol çubuğa bas |
| Bak | Fare | Sağ çubuk |
| Sinsice yürü | C | B |
| Zıpla (basılı tut: yükseğe) | Boşluk | A |
| Duvara, dolaba, perdeye tırman | Boşluk basılı; WASD ile gez | A basılı; sol çubukla gez |
| Pati at, tırmala | Sol tık ya da Q | RT |
| Patiyi uzat ve it | Sol tık ya da Q basılı + fare | RT basılı + sağ çubuk |
| Ağzınla tut / bırak | Sağ tık ya da E | LT |
| Fırlat | Sağ tık ya da E basılı, sonra bırak | LT basılı, sonra bırak |
| Miyavla | F | X |
| Görevler ekranı | G | Yön tuşu yukarı |
| Fındık'ı çağır | H | Yön tuşu aşağı |
| Saate bak | Tab | Y |
| Odayı topla | R | View |
| Menü | Esc | Menu |
| Menüde seç / geri | Enter / Esc | A / B |

Q ve E, MacBook'un dokunmatik yüzeyiyle oynamayı kolaylaştırır. Sinsice yürümek Ctrl'de değil, çünkü macOS Ctrl ile yapılan sol tıkı sağ tık sayıyor.

Oyunun imza hareketi patiyle itmek: bardağı masanın kenarına santim santim sürerken Nine'nin gözünün içine bakabilirsin.

### Ev arkadaşını seçmek

Yeni oyunda iki ekran çıkar. İlkinde Pamuk Nine ile Mina yan yana durur, birini seçersin. İkincisinde ona on takımdan birini giydirirsin; her takımın kendi başlığı, deseni ve sözü var. Fareyle ya da parmağınla sürükleyince döner, böylece arkasını da görürsün.

- **Pamuk Nine:** Çilek, Lavanta, Papatya, Kedi Nine, Tavşan Nine, Bal Arısı, Bahçıvan, Pastacı, Kar Nine, İyi Geceler
- **Mina:** Kedi, Uykucu, Çilek, Ayıcık, Tavşan, Kurbağa, Arı, Gökkuşağı, Tekboynuz, Kar Tanesi

İkisi de aynı kurallarla oynar, yalnızca yüzü, saçı, sesi ve sözleri değişir. Fikrini değiştirirsen ana menüdeki "Ev arkadaşı" düğmesi iki ekranı yeniden açar. İlk sürümden kaydın varsa "Devam et"e ilk basışında da sorulur.

### Pamuk Nine ve Mina

Tatlı, dalgın ve unutkan. Aşağıdakiler Mina için de geçerli. Yaramazlığı geç fark eder, kızınca da neden kovaladığını unutabilir. Oyunun komedisi en çok buradan gelir.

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
- Yükseklere yetişemez ama süpürgeyle dürter, yani dolap tepesi de duvar da sonsuza dek güvenli değildir.
- Gözlüğü yoksa ancak burnunun dibini görür. Telefonu çaldırırsan işini bırakıp konuşmaya gider.
- Yakalanmak ilerlemeyi silmez.
- Nine yaralanmaz. Şaşırır, söylenir, sonra işine döner.

### Fındık

Evin duvarlarında yaşayan, fındık şapkalı minik bir fare. Yedi mekânın hepsinde duvar dibinde pembe çatılı, kalpli küçük bir kapısı vardır. Yaklaşınca kapıyı aralayıp bakar, pati atınca dışarı çıkar. Uzaktaysan H'ye basman ya da köşedeki yüzüne tıklaman yeter.

- **Görev verir:** Elinde görev yoksa üç tane önerir, beğenmezsen başkalarını getirir.
- **Nasıl yapılacağını anlatır:** 73 görevin hepsi kısa adımlarla yazılı; basılacak tuş klavyeye ya da gamepad'e göre değişir.
- **Yerini gösterir:** Aranan şeyin üstünde bir işaret belirir, yere oraya giden pati izleri dizilir. Hedef arkanda ya da tepende kalırsa ekranın kenarındaki ok ne yana bakacağını söyler.

### Görevler ekranı

G tuşu, köşedeki düğme, üstteki görev kutusu ya da duraklatma menüsü açar. Bütün görevler odalara göre kart kart dizilidir: bitenler, yarım kalanlar, seçili olan ve henüz kilitli olanlar ayrı görünür. Bir karta tıklayınca adımları okunur; oradan görev başlatılır, değiştirilir ya da yeri gösterilir.

Seçtiğin görevin süresi yoktur. Yarım bırakıp başka göreve geçersen saydıkların silinmez, dönünce kaldığın yerden sürer.

### Tırmanma

Zıplama tuşunu basılı tutup bir yüzeye değen kedi oraya tutunur, yön tuşlarıyla gezer, bırakınca atlar. Duvarlar, kapılar, dolaplar, perdeler, kedi ağacının direkleri hep tutar; yolun üstüne raf ya da sepet çıkarsa kedi kenarından dolanıp tepesine geçer. Tırnak izleri geride kalır. Nine süpürgeyle dürterse düşersin.

### Lokma

Küçük, tombul, mavi bir süs balığı. Dikkatini kendinden uzak tutmak için sana durmadan yaramazlık fikri verir ve seni Fındık'a yollar. Fanusa bir pati atarsan paniğe kapılıp ipucu verir. Fanus kırılmaz, Lokma da yenmez.

### Kıyafet dolabı

Evde 48 parlak düğme saklı: finale kadar gezilen altı mekânın her birinde sekiz tane. Dolap ana menüden, duraklatma menüsünden ya da salondaki mavi dolaba pati atınca açılır.

| Yuva | Seçenek | Baştan açık |
|---|---|---|
| Tüy | 24 | 15 |
| Göz rengi | 14 | 8 |
| Şapka | 23 | 13 |
| Boyunluk | 14 | 9 |
| Kıyafet | 19 | 11 |
| Gözlük | 9 | 7 |
| Sırt | 6 | 3 |
| Kuyruk | 4 | 3 |
| Pati | 5 | 4 |

Kalan 45 parçanın 33'ü düğme buldukça, 12'si görev bitirdikçe açılır; neyle açılacağı kartının üstünde yazar. Seçtiklerin patilerinde, aynalarda ve final fotoğraflarında görünür.

Birbirinin içinden geçecek parçalar birlikte takılmaz (pelerinle kanat, dinozorla kuyruk süsü): yenisini takınca eskisi çıkar, ekranda söylenir. Beğendiğin üç takımı kaydedip tek tıkla geri giyebilirsin. "Rastgele" yalnızca açık parçalardan seçer.

## 5. Ev ve görevler

![Evin kat planı](ev-plani.svg)

Ev yaklaşık 20 × 11 metre; ilk sürümdekinin iki katına yakın. İçinde 167 parça mobilya ve kedi eşyası, 485 hareketli eşya var. Kedi geçitleri ve duvardaki yuvarlak delik kovalamacada köşeye sıkışmayı önler. Pencerelerden gülen güneş, gökkuşağı, mantar evcikler, gece de uyuyan ay görünür.

Toplam **61 oda görevi, 11 mini oyun ve bir final** var (ilk sürümde 33 ve 4). Hedef süre 4-5 saat; gerçek süreyi senin denemen gösterecek.

### Kedi odası

Salona kemerli bir geçitle bağlı, baştan açık yeni oda. Kedi ağacı, tavana kadar çıkan raflar ve asma köprü, top havuzu, tünel, koşu tekeri, trambolin, hamak, piyano, karaoke sahnesi ve dev kazı kazan panosu burada. Görevleri salonun bölümünde gelir.

### Salon ve kedi odası

1. **Şangır Şungur:** Beş eşya kır.
2. **Kazı Kazan:** Dev panoyu tırnaklarınla kazı, altındaki resmi çıkar.
3. **Sığarsam Otururum:** Dört kutunun içine girip otur.
4. **Çarpık Galeri:** Duvardaki tabloları yamult.
5. **Top Havuzu Şampiyonu:** Kedi ağacının tepesinden havuza atla.
6. **Kucak Nöbeti** *(gönül alma)*: Örgü ören Nine'nin kucağında mırla.
7. **Pati Konçertosu:** Kedi piyanosunun çaldığını patinle tekrarla.
8. **Kadife İmza:** Üç koltuğun üçüne de tırnak izi bırak.
9. **Üç Çan Zirvesi:** Raflardan ve köprüden geçip tavanın yanındaki çanları çal.
10. **Toz Tavşanı Avı:** Robot süpürgeye bin, kaçan toz tavşanlarını topla.
11. **Şah ve Mat:** Nine hamlesini düşünürken satranç taşlarını tek tek yere it.
12. **Domino Yılanı:** Evin içinde kıvrılan domino sırasını tek patide devir.
13. **Yumak Felaketi:** Örgü yumağını üç sandalyeye dola.
14. **Pat Pat Balon:** Süzülen balonları patlat.
15. **Vazo Dominosu:** Raftaki vazoları art arda devir.
16. **Ekrandaki Balık:** Televizyondan geçen balıkları yakala; Lokma akrabalarını tanır.
17. **Sarkaç Sörfü:** Sarkacı yakala, ayaklı saati durdur.
18. **Soba Üstü** *(anahtar)*: Nine uyuklarken sobanın üstündeki saatin arkasından anahtarı al.

*Mini oyunlar:* **Yer Lav** (yere değmeden dolaş), **Sonsuz Koşu** (koşu tekerinde salatalıkların üstünden atla), **Miyavoke** (sahneye çık, ritme göre miyavla).

### Mutfak

1. **Pasta Müfettişi:** Soğumaya bırakılan iki pastadan da birer ısırık al.
2. **Mısır Yağmuru:** Makineyi çalıştır, uçuşan mısırları havada kap.
3. **Buzdolabı Soygunu:** Kapı kapanmadan içindekileri dışarı at.
4. **Un Hayaleti:** Un çuvalını devir, bembeyaz ol ve Nine'yi korkut.
5. **Patili Kurabiye:** Tepsideki hamurlara patini bas.
6. **Süt Şelalesi:** Süt sürahisini masadan aşağıdaki kâseye devir.
7. **Hapşu Fırtınası:** Karabiberle Nine'yi hapşırt.
8. **Kapak Orkestrası:** Askıdaki tavaların hepsini hızla yere indir.
9. **Havada Posta:** Tavşan kulaklı kutudan süzülen mektupları yere değmeden yakala.
10. **Kedi Smoothie'si:** Blendere üç meyve at, kapaksız çalıştır.
11. **Kaşık Servisi** *(gönül alma)*: Nine'nin düşürdüğü tahta kaşığı ona geri götür.
12. **Kruvasan Kaçakçılığı:** Üç kruvasanı Nine'ye görünmeden salondaki minderine taşı.
13. **Reçel İzi:** Reçele basıp temiz zemine pati izleri bırak.
14. **En Üst Raf** *(anahtar)*: Raflara tırmanıp içinde anahtar olan kavanozu aşağı it.

*Mini oyunlar:* **Elma Bowlingi** (holdeki lobutları devir), **Pati Ninjası** (havadaki meyveleri kes, acı bibere dokunma), **Kedi Parkuru** (bütün evi dolaşan bayrak yarışı).

### Banyo

1. **Ördek Donanması:** Beş lastik ördeği küvete indir.
2. **Macun Topu:** Yerdeki dev diş macununun üstüne zıpla, fışkırt.
3. **Kabarık Kedi:** Fön makinesinin önünde top gibi kabar.
4. **Buğulu İmza:** Buğulanan aynaya pati izini bırak.
5. **Kaç Miyav Eder?:** Kedi suratlı teraziye eşya yığ.
6. **Köpük Taşkını:** Şampuanları küvete devir, köpük yerlere taşsın.
7. **Çamaşır Rodeosu:** Sıkan çamaşır makinesinin tepesinde ayakta kal.
8. **Gözlük Servisi** *(gönül alma)*: Nine'nin kaybettiği gözlüğü ona götür. Mina gözlük takmaz; o, tokasını arar.
9. **Terlik Kaçakçısı:** Dört terliği holdeki kutuya sakla.
10. **Havlu Dağı:** Temiz havluları yere indir ve üstünde uyu.
11. **Uçan Şemsiye:** Şemsiyenin sapını ağzına al, yüksekten süzülerek in.
12. **Kâğıt Maratonu:** Tuvalet kâğıdını banyodan salona kadar aç.
13. **Gökkuşağı Patiler:** Üç renk ojeyle yere pati izleri bırak.
14. **Soğuk Duş:** Nine küveti silerken suyu aç.
15. **Lavabo Asansörü** *(anahtar)*: Gidere düşen anahtarı, lavaboyu doldurarak yüzeye çıkar.

*Mini oyunlar:* **Sabun Pisti** (sabunlu zeminde en uzağa kay), **Köpük Partisi** (balina makinesinin balonlarını patlat).

### Yatak odası

1. **Tüy Fırtınası:** Yastıkları parçala, odayı tüye boğ.
2. **Yıldızlara Zıpla:** Yatakta zıplaya zıplaya yıldızları yak.
3. **Şapka Defilesi:** Odadaki beş şapkayı sırayla tak.
4. **İnternetten Alışveriş:** Klavyenin üstünde dolaş, gelen kargoyu aç.
5. **Öteki Kedi:** Aynadaki yansımana meydan oku.
6. **Yedinci Peluş:** Peluşların arasında donakal; Nine peluşlarını saymaya geliyor.
7. **Büyük Ressam:** Tuvale üç renkle pati izi bas, tablon duvara asılsın.
8. **Alarm Sabotajı:** Çalar saati yatağın altına sakla ve çalmasını bekle.
9. **Pijama Partisi:** Üç peluşu çadıra taşı, sonra sen de gir.
10. **Dolap Dağcısı:** Dolabın tepesine çık, oradaki kutuları aşağı it.
11. **Eski Ninni:** Müzik kutusunu kur.
12. **Bavul Pususu:** Bavula saklan, Nine yaklaşınca fırla.
13. **Battaniye** *(gönül alma)*: Üşüyen Nine'nin üstünü ört.
14. **Yastık Altı** *(anahtar)*: Uyuyan Nine'yi uyandırmadan yastığının altındaki anahtarı al.

*Mini oyunlar:* **Işık Avı** (aynadan yansıyan lekeyi yakala), **Oyuncak Kapmaca** (holdeki kıskaçlı makine), **Zıp Zıp Yıldız** (trambolinde yıldız topla).

### Kırmızı kapı

**Kedi Giremez** *(final)*: Dört anahtarla kapıyı aç.

## 6. Görsel kaliteye nasıl ulaştık

İlk düşüncemiz ücretsiz gerçekçi modelleri tek bir stile çevirmekti. Denemeler, bütün eşyaları baştan betikle üretmenin hem daha tutarlı durduğunu hem de lisans derdi bırakmadığını gösterdi.

1. **Biçim:** Blender betikleri her eşyayı tombul ve yuvarlak üretir; kulp yerine kalp, ayak yerine pati, tepede kedi kulağı. Kuralları [kawaii rehberinde](kawaii-rehberi.md) yazıyor. Kırılabilen her eşyanın parçalı hali de aynı betikten çıkar.
2. **Doku:** Ahşap, kumaş, duvar kâğıdı ve porselen ortak bir şeker renkleri paletinden gelir.
3. **Işık:** Güneş, pencereler ve lambalar günün beş ayrı saatine göre değişir. Işığın duvardan duvara yansıması oyun sırasında hesaplanır.
4. **Kürk:** Kedinin gövdesi ve patileri üst üste ince katmanlarla tüylü görünür. Una bulanınca bembeyaz olur.
5. **Pamuk Nine ve Mina:** Nine yumuşak yüzlü ve toplu saçlı; Mina iri gözlü, iki yandan toplu saçlı, anime tarzında. İkisi de örer, sever, şaşırır, kovalar, uyur; yüzleri ruh hallerine göre değişir.
6. **Aynalar:** Banyo ve yatak odasındaki aynalarda kedini kıyafetleriyle görürsün.

### Lisans kuralı

`game-cat` reposu GitHub'da **herkese açık**. Bu yüzden:

- Repoya yalnızca kendi ürettiklerimiz ile CC0 ve CC-BY lisanslı dosyalar girer.
- Her dosyanın kaynağı, sahibi ve lisansı `assets/KAYNAKLAR.csv` dosyasına yazılır; kaydı olmayan dosyayı otomatik kontrol reddeder.

## 7. Teknik yapı

- **Temel:** Godot 4.7.2, GDScript, Forward+ görüntüleme, Jolt fizik.
- **Tek olay akışı:** Her yaramazlık tek bir olay üretir: ne oldu, nerede, ne kadar gürültülü. Görevler, Nine'nin kulakları, siniri ve fotoğraf sistemi aynı olayı dinler.
- **Odalar veri dosyası:** Mobilya ve eşyaların yeri `tools/odalar.py` içinde, evin ölçüleri `tools/blender/house_plan.py` içinde yazar; sahneleri ve kat planını betikler kurar.
- **Otomatik testler:** 344 test her görevi baştan sona oynar; ev arkadaşının tepkilerini, kaydı, menüleri ve gamepad'i de dener. Hepsi bir kez Nine ile, bir kez Mina ile koşar. Rastgele tuşlara basan bir oyuncu ayrıca çökme arar.
- **Görüntü denetimi:** Sekiz sabit açıdan oda resimleri kayıtlı. Bir değişiklik görüntüyü bozarsa betik gösterir.
- **Kare hızı:** Bu Mac'te bütün odalarda ve kovalamacada saniyede 60 kare. Oyun, ekran kartına göre kaliteyi kendi seçer. Bilgisayar ısınıp yavaşlarsa ya da ağır bir uygulama araya girerse 3B görüntüyü kademe kademe küçültür, sonra geri büyütür.
- **Kayıt:** Oyun kendiliğinden kaydeder. Dosya bozulursa silinmez, `.bozuk` uzantısıyla kenara konur ve oyun yine açılır. Tarayıcıda kayıt o tarayıcıda durur.
- **Ses:** Bütün müzikler aynı yükseklikte. En gürültülü anda bile cızırtı yok.

**Tarayıcı sürümü**

Tarayıcıdaki çizim motoru seken ışığı, yumuşak güneş gölgesini ve köşe gölgesini hesaplayamıyor. İlk hâli bu yüzden Mac'tekinden belirgin biçimde kötüydü. Şimdi:

- Seken ışık altı saat için Mac sürümünde ölçülüp kayda alındı, tarayıcı onu okuyor.
- Güneşi, gölgesini ve köşe gölgesini oyunun kendi gölgelendiricileri hesaplıyor.
- Tarayıcı bilgisayardaki yazı tiplerine ulaşamıyor. Başlıklar ve düğmeler için oyunun kendi yuvarlak yazı tipi üretildi; iki sürümde de aynı.
- Aynı sahneler iki sürümde çekilip yan yana kondu; odalar, tüyler, aynalar ve kıyafetler aynı görünüyor. Küçük farklar: fırın ve televizyon camı biraz daha yeşil, yıldızlar hafif yeşilimsi, eşyaların yere değdiği yerdeki gölge biraz daha açık.
- İlk açılışta ekran kartı yaklaşık 550 küçük programı hazırlıyor. Sayfa buna oyuncu fareyi ilk kımıldattığında başlıyor, oyun inerken sürdürüyor. Yoksa oyun açılırken donar, sonra da her yeni şeyde takılır.
- İndirilenleri sayfa saklıyor, 105 MB yalnızca ilk açılışta iniyor. İndirme yarıda koparsa sayfa söylüyor; yeniden denenince yalnızca eksik dosya iniyor.

| Ölçüm (M3 Pro) | Chrome | Safari'nin motoru |
|---|---|---|
| İlk açılışta hazırlık, indirmeyle aynı anda | 26 sn | 30 sn |
| Sonraki açılışlar | 4 sn | 5 sn |
| Bütün odalarda hız (sınır kaldırılınca) | Saniyede 61-81 kare | Ölçülmedi |

**Yolda öğrendiklerimiz**

- **Kırılmayı çarpmanın sertliği belirliyor.** Halıya düşen kupa sağlam kalıyor, tahtaya düşen kırılıyor. Yani oyuncu nereye ittiğini düşünmek zorunda.
- **Retina ekran pahalı.** 3B görüntü bu yüzden ekrandan biraz küçük çizilip akıllıca büyütülüyor; yazılar tam çözünürlükte kalıyor.
- **Mac imzası Türkçe harfe takılıyor.** Uygulamanın içindeki programın adında Türkçe harf varsa macOS imzayı geçersiz sayıyor. Çıkarma betiği bunu kendisi çözüyor, görünen ad değişmiyor.
- **Tarayıcı bir eşyayı sessizce çizmeyebiliyor.** Menülerin deseni toplu çizilince evdeki birkaç eşya görünmez oldu. Desen artık başka yolla çiziliyor; sürüm betiği de reddedilen bir çizim görürse duruyor.
- **Fragman çekmek hata da buluyor.** Kamera Nine'nin yanına gidince uçuşan tüylerin yanlış yerde doğduğu ve fanusun fazla buğulu olduğu ortaya çıktı; ikisi de düzeldi.

```text
game-cat/
├── game/
│   ├── player/      kedi, patiler, ağız, kürk, saat, kıyafetler
│   ├── nine/        Pamuk Nine ile Mina'nın davranışları, duyuları, takımları ve seçim ekranı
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
│   ├── fragman/     tanıtım videosu, kapak ve ekran görüntüleri
│   └── web_golge/   sayfanın önceden hazırlayacağı malzemeleri toplayan tur
├── tests/           oyunun testleri ve oda resimleri
├── docs/            bu plan, kat planı, kawaii rehberi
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
| 8. Kawaii ev | Büyük ve kawaii ev, kedi odası, Mina, 28 yeni görev, 7 yeni mini oyun, yeni kıyafetler | Bitti, **yayında** |
| 9. Fındık ve tırmanma | Görev veren fare, görevler ekranı, adım adım anlatım, yer gösterme, tırmanma, Nine ile Mina'ya 12 yeni takım | Bitti, **yayında** |
| 10. App Store | Dokunmatik kontroller, iPhone ve iPad sürümü, mağaza sayfası | Başlamadı |

**Sırada:** Sen oynarsın, notlarını yazarsın, ben düzeltirim. Sonra App Store.

### App Store'a giden yol

Bu sürümde açılan yeni ekranların düğmeleri parmakla basılacak büyüklükte çizildi. Geriye kalanlar:

| Adım | Kim yapar |
|---|---|
| Apple geliştirici üyeliği (yılda 99 $) | Sen; hesap ve ödeme senin adına olmalı |
| Xcode'u kurmak (ücretsiz, Mac App Store'da) | Sen; sonrasını ben hallederim |
| Dokunmatik kontroller: solda yürüme çubuğu, sağda bakış, zıpla ve tırman, pati, ağız, miyav düğmeleri | Ben |
| iPhone ve iPad'de akıcı çalışması: tarayıcı için ölçülen hafif ışık burada da işe yarar | Ben; denemek için bir iPhone ya da iPad gerekir |
| Mac sürümünü App Store kurallarına uydurmak: kum havuzu, imza | Ben; üyelik açılınca |
| Mağaza sayfası: ekran görüntüleri, açıklama, yaş sınırı, "veri toplamıyor" beyanı | Birlikte |

Sıra önemli değil; dokunmatik kontrollere üyelikten önce de başlanabilir ve tarayıcıda telefonla denenebilir.

## 9. Riskler

| Risk | Durum |
|---|---|
| Oyunun eğlencesi ve zorluğu yalnızca testlerle ölçüldü | En önemli bilgi senin denemenden gelecek |
| Sesleri ben duyamıyorum | Yükseklikler ölçüldü; kulağa hoş gelip gelmediğini sen söyleyeceksin |
| Oyun tek bir Mac'te denendi (M3 Pro) | Zayıf Mac'ler için düşük ayar var ama gerçek cihazda denenmedi |
| Tarayıcı sürümü Windows'ta ve Firefox'ta denenmedi | Chrome'da ve Safari'nin motorunda baştan denendi; biri sorun bildirirse bakarız |
| Safari, yedi gün uğranmayan sitenin kaydını silebiliyor | Sayfa bunu Safari'de yazıyor; uzun ara verecek oyuncu için Chrome ya da Mac sürümü daha güvenli |
| Çok kişi oynarsa GitHub'ın aylık sınırı dolar | Sayfa için önerilen üst sınır ayda 100 GB, yani yaklaşık 950 ilk açılış; dolarsa itch.io'ya taşınır |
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
| Apple geliştirici üyeliği | Yılda yaklaşık 99 $ | App Store için evet |
| Steam başvurusu | 100 $ | İsteğe bağlı |

- **Apple:** App Store'a çıkmak için üyelik şart. App Store dışında da işe yarıyor: üyelik olmadan oyuna Apple onaylı imza atamayız. İnternetten indirilen onaysız oyunu macOS başta engeller, oyuncunun Sistem Ayarları'ndan izin vermesi gerekir.
- **Steam:** Ücret ancak oyun 1.000 $ gelire ulaşınca iade ediliyor, yani ücretsiz oyunda geri gelmez. Ödemeden sonra en az 30 gün beklemek, "yakında" sayfasını da en az iki hafta açık tutmak gerekiyor.

## 11. Durum

**Yeni sürüm yayında (1 Ocak 2027, sürüm 1.1.0)**

| İş | Sonuç |
|---|---|
| Görevler | 61 oda görevi, 11 mini oyun, final; seçtiğin görev bitene ya da sen değiştirene kadar ekranda kalıyor |
| Fındık | Yedi mekânın duvarında kapısı var; görev veriyor, nasıl yapılacağını adım adım anlatıyor, yerini gösteriyor |
| Görevler ekranı | Bütün görevler resimli kartlarla, oda oda; oradan seçilip değiştiriliyor |
| Tırmanma | Duvarlar, dolaplar, perdeler, kedi ağacı; zıplama basılı tutulunca |
| Karakterler | Pamuk Nine ve Mina (onar takım), Lokma, Fındık ve 118 parçalık dolabıyla kedi |
| Ses | 296 ses, 8 müzik |
| Hız | Bu Mac'te bütün odalarda saniyede 60 kare |
| Otomatik testler | 344 test hem Nine hem Mina ile geçiyor |
| Tarayıcı sürümü | 1.1.0, [skoc10.github.io/game-cat](https://skoc10.github.io/game-cat/) adresinde |
| Tanıtım | Ekran görüntülerine Fındık, görevler ekranı ve tırmanma eklendi; **tanıtım videosu hâlâ ilk evi gösteriyor** ([tanitim](tanitim/itch-sayfasi.md)) |

**Senden beklediklerim**

1. Tarayıcıda oyna ya da `build/mac/Kediyi İçeri Almayın.app` dosyasına çift tıkla. Eski kaydın durur; Fındık'la tanışmayı baştan görmek için **Yeni oyun**'a bas.
2. Oynarken şunlara bak:
   - Fındık'ın anlattıkları yetti mi? Takıldığın bir görev kaldı mı, hangisi?
   - Pati izleri seni doğru yere götürdü mü?
   - Tırmanma kolay mı? Kedinin tutunmasını isteyip de tutunamadığı bir yer var mı?
   - Yeni takımlardan hangisi en güzeli, hangisi olmamış?
   - Kameradan miden bulanıyor mu?
3. Kulağına güveniyorum: Fındık'ın sesi ve kapısının sesi.
4. Gamepad'in varsa bir kez onunla da oyna.

**Eski sürümlere dönmek istersen**

Bir önceki sayfa (1.0.0) bu bilgisayardaki `yayin-1.0.0` dalında, ilk evin sayfası `yayin-0.9.0` dalında, ilk evin kodu `surum-0.9.0` dalında durur. "Önceki sürüme dön" demen yeter, aynı adrese geri koyarım.

Sayfayı bütünüyle kapatmak için `tools/web_yayin.sh kaldir` komutu var; Mac sürümüne dokunmaz. Aynı iş GitHub'da Settings → Pages → Unpublish site ile de yapılır.

**Senin kararını bekleyenler**

| Karar | Önerim |
|---|---|
| App Store hazırlığına başlayalım mı? | Evet; ilk iş dokunmatik kontroller, üyeliği beklemez |
| Yeni tanıtım videosu çekilsin mi? | Dokunmatik kontrollerden sonra; mağaza sayfası da video ister |
| itch.io'da da yayınlayalım mı? | Oyun hoşuna gittiyse sonra; çok kişi oynarsa oraya taşınabilir |
| Mac dosyası indirmeye açılsın mı? | Tarayıcı sürümü yetiyorsa gerek yok |
| Jenerikte adın nasıl geçsin? | Şimdi "Fikir ve yönetim: oyunun sahibi" yazıyor |
| Windows sürümü yapılsın mı? | Mac sürümü oturduktan sonra; denemek için bir Windows bilgisayar gerekir |
| Steam'e çıkılsın mı? | App Store'daki ilgiye göre |

## Kaynaklar

26 ve 27 Aralık 2026'da bakıldı.

- Oyun: [Google Play](https://play.google.com/store/apps/details?id=com.NewFolderGames.IAmCat&hl=en), [App Store](https://apps.apple.com/app/id6740168334), [Steam](https://store.steampowered.com/app/3016840/I_Am_Cat/), [AppiReview](https://appireview.pages.dev/com.NewFolderGames.IAmCat), [MP1st incelemesi](https://mp1st.com/reviews/i-am-cat-review-meowtastic), [BlueStacks rehberi](https://www.bluestacks.com/blog/game-guides/i-am-cat/iac-beginners-guide-en.html)
- Sesler: [BigSoundBank](https://bigsoundbank.com) (kırılma ve miyav kayıtları, CC0)
- Araçlar: [Godot lisansı](https://godotengine.org/license/), [Godot macOS dışa aktarma](https://docs.godotengine.org/en/stable/tutorials/export/exporting_for_macos.html), [Git LFS kotası](https://docs.github.com/en/billing/concepts/product-billing/git-lfs) (ücretsiz hesapta 10 GiB)
- Tarayıcı: [Godot web dışa aktarma](https://docs.godotengine.org/en/stable/tutorials/export/exporting_for_web.html), [GitHub Pages sınırları](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits), [Safari'nin yedi gün kuralı](https://webkit.org/blog/10218/full-third-party-cookie-blocking-and-more/)
- Yayın: [itch.io SSS](https://itch.io/docs/creators/faq), [itch.io kalite kuralları](https://itch.io/docs/creators/quality-guidelines) (yapay zekâ beyanı), [Mac'te onaysız uygulama açmak](https://support.apple.com/en-us/102445), [Steam başvuru ücreti](https://partner.steamgames.com/doc/gettingstarted/appfee), [Steam yayın süreci](https://partner.steamgames.com/doc/gettingstarted/onboarding), [Apple Developer ID](https://developer.apple.com/support/developer-id)
