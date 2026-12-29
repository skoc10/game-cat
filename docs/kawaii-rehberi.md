# Kawaii ev rehberi

Evdeki her eşya aynı elden çıkmış gibi dursun diye uyulan kurallar. Eşyalar `tools/blender/items_*.py` dosyalarında tarif edilir.

## Bakınca ne görmeliyiz?

- **Tombul ve yuvarlak.** Keskin kenar yok. Dolap, masa, sandalye bile şişirilmiş gibi: geniş pahlı kenarlar, kalın kısa ayaklar, bombeli kapaklar. Düz kutu ya da çıplak silindir gibi görünen hiçbir şey kalmaz.
- **Şeker renkleri.** Sakura pembesi, süt beyazı, lila, bebek mavisi, nane, limonata, şeftali; ahşaplar açık ve hafif pembe. Bir eşyada en çok üç dört renk olur: bir ana renk, bir açık renk, bir vurgu.
- **Küçük sürprizler.** Kulp yerine kalp, ayak yerine pati, köşede fiyonk, kenarda fırfır, tepede kedi kulağı.
- **Yüzler ölçülü.** Her odada beş altı eşyanın gülümseyen küçük bir yüzü olur (tost makinesi, saksı, bulut lamba...). Hepsinin yüzü olursa sıradanlaşır.
- **Malzeme belli olur.** Peluş mat ve yumuşak, sır parlak, ahşap yarı mat, metal gül altını. Oyuncak plastiği gibi tek tip durmaz.
- **Yazı da yuvarlak.** Başlıklar, düğmeler ve kırmızı kapının tabelası Pamuk yazı tipiyle (`assets/fonts`) yazılır. Uzun açıklamalar düz yazıda kalır; küçük boyda daha rahat okunur.
- **Ölçüler gerçek.** Kedi 28 cm boyunda, Nine 1.5 m. Eşya sevimli diye küçülmez, büyümez.

## Renkler

Hepsi `shapes.PALETTE` içindedir. Yeni renk eklemek yerine bunlardan seçilir.

| İş | Adlar |
|---|---|
| Ana şekerler | `seker` (koyu pembe), `pembe`, `pudra`, `lila`, `lavanta`, `bebek_mavi`, `gok`, `mavi`, `nane`, `turkuaz`, `fistik`, `limonata`, `hardal`, `seftali`, `turuncu` |
| Açıklar | `sut`, `beyaz`, `vanilya`, `krem`, `emaye` (parlak), `boya_beyaz`, `boya_krem` |
| Vurgular | `cilek` (kırmızı), `elma`, `ordek` (sarı), `kakao`, `cikolata` |
| Ahşap | `ahsap_acik` (huş), `ahsap_orta` (bal), `ahsap_koyu` (gül ağacı) |
| Boyalı mobilya | `boya_beyaz`, `boya_krem`, `boya_mavi`, `boya_yesil` (nane), `pudra`, `lila` |
| Kumaş, peluş | `kumas`, `gul`, `pelus_pembe`, `pelus_beyaz`, `pelus_mavi`, `pelus_lila`, `pelus_nane`, `pelus_sari`, `pelus_kahve`, `ayi` |
| Metal | `pirinc` (gül altını), `krom`, `metal`, `demir` |
| Doğa | `yaprak`, `yaprak_acik`, `toprak`, `kaktus` |
| Örgü, ip | `hasir`, `hasir_koyu`, `sisal`, `sisal_koyu` |
| Yüz | `goz_siyah`, `yanak` |
| Işık verenler | `isik`, `kor`, `neon_pembe`, `neon_mavi`, `neon_sari` |
| Rengi yerleşimde seçilen | `renkli` (parlak), `renkli_mat` (kumaş): aynı model her odada başka renkte durur |

## Ortak süsler

`tools/blender/kawaii.py`: `kalp`, `yildiz`, `bulut`, `kedi_basi`, `cicek`, `pati`, `fiyonk`, `kulak`, `kulaklar`, `yuz`, `cilek`, `firfir`, `noktalar`; dış hatlar için `*_cizgisi`, bunlardan yastık ya da levha yapmak için `sisir` ve `levha`.

## Bakmak

```bash
blender --background --factory-startup --python tools/blender/make_items.py -- /tmp/deneme --modul items_cat
blender --background --factory-startup --python tools/blender/onizle.py -- /tmp/deneme.png /tmp/deneme kedi_agaci top_havuzu
```

`onizle.py` bütün modelleri tek sayfada gösterir; `ad:180` arkadan, `ad@0.7,0.86,0.98` başka renkte çeker.
