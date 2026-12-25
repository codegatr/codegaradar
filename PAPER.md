# CODEGA RADAR | Fırsat simülasyonu ve maliyet denetimi

25 Aralık 2026 • Yerel arşiv çalışması • USDT • Gerçek hesap sonucu değildir.

## Sonuç

Her 30 günlük blokta ilk 20 günün toplam K/Z'si en yüksek olan modeli seçtik. En iyi sonuç sıfırı aşmıyorsa sanal nakitte kaldık. Seçimi sonraki 10 günde değiştirmedik. Altı seçimin altısı nakit oldu. Faizsiz nakit ölçütü 0 USDT. Bu seçimle işlem yapan bir stratejinin üstünlüğü gösterilemedi.

Aşağıdaki karşılaştırma, seçilmese bile her modeli ayrı ayrı çalıştırır. Her kesit 30 USDT ile sıfırdan başlar. Tabloda altı ayrı 10 günlük sonucun toplamı vardır. Düşüş, tek bir kesitte görülen en yüksek kapanıştan kapanışa özsermaye düşüşüdür. Sonuçlar tek bir kesintisiz portföy getirisi olarak yorumlanamaz.

| Model | Kazanan / kapanan | Kapalı net | Açık tahmin | Toplam | En yüksek düşüş | 2× kayma toplam | 15 dk gecikme toplam |
|---|---:|---:|---:|---:|---:|---:|---:|
| Tek 7 | 154 / 254 | −11,410 | 0 | −11,410 | %7,46 | −11,773 | −8,152 |
| Çift 7 | 207 / 325 | −12,751 | −0,072 | −12,823 | %7,86 | −13,698 | −7,925 |
| Tek 14 | 154 / 254 | −22,820 | 0 | −22,820 | %14,91 | −23,545 | −16,303 |
| Çift dinamik | 142 / 266 | −6,381 | −0,190 | −6,571 | %8,60 | −7,981 | −5,072 |

Dinamik model sadece bir kesitte pozitifti. Kapalı işlemlerde orta fiyat hareketi +1,062, makas 1,861, kayma 1,861 ve komisyon 3,721 USDT. Toplam maliyet brüt avantajı aştı. Önceki gözlenmiş net zirvelerden çıkışa kadar geri verilen pozitif kâr 9,215 USDT. Bu tutar zirvede satılabileceği varsayımına dayalı bir kazanç değildir ve netten tekrar düşülmez. İki düşüş kuralı yalnız bir kapanışı tetikledi.

Tek 7'nin yeri dolu, paritesi farklı, nakdi yeterli ve kayıp kilidi açık değilken Çift 7'nin açıp kapattığı 80 işlemde kazançlar 1,406 ve kayıplar 4,719 USDT. Bu alt grubun neti −3,313 USDT. Portföylerin toplam farkı −1,413 USDT. Çünkü daha sonraki boş yerler ve risk kilitleri de farklılaşıyor. Her elenen sinyalin alınabileceği veya farkın tümünün ikinci yerden kaynaklandığı varsayılmıyor.

## Yöntem ve sınırlar

- Yerel arşivde 28 Haziran–25 Aralık 2026 arasında 35–36 USDT paritesi, blok başına 120 ısınma ve 2.880 değerlendirme mumu var. Zamanlar arşivden gelir. Kaynağın doğruluğu bağımsız teyit edilmedi. Evren seçimi ve hayatta kalma yanlılığı mümkün.
- Arayüzün sanal radarı 40–85 saniyedeki hareketi değerlendirir. Arşiv karşılaştırması 15 dakikalık vekil sinyal kullanır. Kapanış artışı en az %0,30, işlem adedi en az 30 ve önceki 96 mum ortalamasının en az 3 katı olmalı. Hız, artış ve parite sırasıyla öncelik belirler. Bu deney saniyelik hareket yakalama başarısını doğrulamaz. Emir bekleme modeline geçmiş hesap durumu uydurulmadı.
- Ana senaryoda bir sonraki açılış, gecikmede bir mum sonraki açılış kullanılır. Referanstan %0,30 üstü sapmada giriş reddedilir. İki stres senaryosu ayrı yürütülür. Aynı örnek içindeki çıkış, giriş için yer açmaz. 24 saatte iki negatif kapanış yeni girişleri sınırlar.
- Her yönde %0,10 komisyon ve %0,05 kayma, toplam %0,10 sentetik makas. Orta fiyat farkı × miktar eksi iki yönlü makas maliyeti, kayma ve komisyon kapalı netle eşleşmelidir. Açık pozisyonlar tahmini satış maliyetiyle değerlenir. Kısmi dolum, derinlik, sıra, minimum emir ve indirimler modellenmez.
- Sabit hedefte maliyetler üstüne %0,10 ve mevcut 0,997 güven payı çarpanı kullanılır. Stop girişten %2 aşağıda. Açılış önce değerlendirilir. Mum içinde iki seviye de görülürse stop önce kabul edilir. Aşağı boşlukta daha düşük açılış geçerlidir. Dinamik model önceki zirveden %0,4 geri çekilme veya iki ardışık düşüş kullanır. Aynı mumun yeni zirvesiyle geçmişe dönük stop kurulmaz. Mum içi yol bilinmediği için düşüş ve zirve tahminleri sınırlıdır.
- Veriler önceki çalışmalarda incelendi. Kronolojik ayırma yapılsa da bağımsız yeni örneklem yoktur. Sonraki doğrulama için parametreleri sabitleyip önceden görülmemiş zaman damgalı alış/satış örnekleriyle yalnız sanal ileri test gerekir. Çok sayıda denemeden en iyisini seçmek aşırı uyum yaratabilir.

## Araştırma ve tasarıma etkisi

Kapsam, erişilebilen resmî ürün belgeleri ve yöntem araştırmasıyla sınırlı. Türkiye ve dünya piyasalarının tamamı taranmadı. Ürün beyanları getiri kanıtı olarak kullanılmadı.

| Kaynak | Karşılaştırma ve karar |
|---|---|
| [ZAOG Türkiye](https://www.zaog.com.tr/hizmetlerimiz/trade-bot/) ve [MatriksIQ](https://www.matriksdata.com/website/urunlerimiz/kullanici-platformlari/matriksiq-veri-terminali) | Pozisyon ve portföy sınırlarını ayrı izledik. MatriksIQ burada BIST/VİOP için komşu piyasa optimizasyon örneğidir. |
| [Binance Grid](https://www.binance.com/en/blog/markets/2674297546823454599) ve [3Commas DCA](https://help.3commas.io/en/articles/16281102-how-the-dca-bot-works-strategy-setup-guide) | Bant işlemi ve kademeli alım farklı riskler taşır. İkisini de eklemedik. 30 günlük geriye dönük optimizasyon yerine seçimi ve değerlendirmeyi ayırdık. |
| [Hummingbot sanal işlem](https://hummingbot.org/client/global-configs/paper-trade/), [performans eşiği](https://hummingbot.org/client/global-configs/kill-switch/) ve [pozisyon yönetimi](https://hummingbot.org/strategies/v2-strategies/executors/positionexecutor/) | Sanal defterler, risk kilidi ve takip eden çıkışı ayrı ölçtük. Mevcut kayıp sayacı performans yüzdesiyle aynı mekanizma değildir. |
| [Freqtrade yanlılık kontrolü](https://www.freqtrade.io/en/stable/lookahead-analysis/), [mum varsayımları](https://www.freqtrade.io/en/stable/backtesting/#assumptions-made-by-backtesting) ve [korumalar](https://www.freqtrade.io/en/latest/plugins/) | Gelecek veriyi değiştirerek sinyali sınadık. Mum sırasını açıkça belirledik. Kilitli hesapları fırsat ölçümünden ayırdık. |
| [Bitsgap](https://bitsgap.com/helpdesk/article/10023850035612-Backtest-bot-efficiency-analysis) ve [QuantConnect](https://www.quantconnect.com/docs/v2/writing-algorithms/reality-modeling/slippage/supported-models) | Ücret ve kayma ayrı. Hesap tarifesi okunmadı, hacme bağlı dolum yerine sabit maliyet stresi kullanıldı. |
| [Bybit](https://www.bybit.com/en/help-center/article/FAQ-Spot-Grid-Bot) ve [OKX](https://www.okx.com/en-us/help/how-do-total-profit-and-loss-pnl-and-grid-profits-work) | Kapanan kazançlar tek başına yanıltıcı olabileceğinden açık tahmin ve toplam ayrı tutuldu. |
| [Bailey ve diğerleri](https://scholarworks.wmich.edu/math_pubs/42/) | Önceden incelenmiş dönemleri gerçek ileri test olarak değerlendirmedik. Aşırı uyum olasılığı için istatistiksel tahmin yapılmadı. |

## Tekrarlanabilirlik

Yerel arşivler depoya eklenmez. Proje dizininde mevcut Python ve standart kütüphane ile yeni bir CSV adına çalıştırılır.

    python -B -X utf8 -m unittest test_replay
    python -B -X utf8 replay.py sonuc.csv ../public47-5.json.gz ../public47-4.json.gz ../public47-3.json.gz ../public47-2.json.gz ../public47-1.json.gz ../public47-0.json.gz

CSV'de start_utc blok başlangıcıdır. 10g satırları bu zamandan 20 gün sonra başlar. choice ilk 20 günden seçilen kıyastır. matched, missed ve avoided yalnız Çift 7 için hesaplanır. giveback pozitif kârın geri verilen kısmı, slow iki düşüşle yapılan çıkış sayısıdır. Yeni sanal durum firsat-v2.json kullanır. Önceki sanal kayıtlar yeni sonuçlara karıştırılmaz.

## İkinci deney • Maliyet ve kapanış gücü

Sabit kural, çift dinamik modelin adaylarını giriş öncesi süzer. Son bitmiş mum bir önceki kapanışa göre %0,5012 üzerinde artmış, pozitif ve kendi aralığının üst dörtte birinde kapanmış olmalı. Eşik, alış ve satıştaki ücret, yarım makas ve kayma çarpanlarıyla harcanan nakit üzerinden %0,10 net artış gereksiniminden türetildi. Fiyatın bunu yeniden yapacağı varsayılmıyor. Stres testlerinde sinyal eşiği değişmiyor.

Altı kesitte 3.928 adayın 1.963'ü geçti. Normal toplam −6,5711'den −2,9469 USDT'ye geldi. Beş kesitte iyileşme var, ikisi pozitif. İki kat kaymada işlemleri yeniden oynatmak −1,5069 USDT verdi. Bu senaryoda işlemler değişti. Aynı miktar ve ham fiyatlarla 248 kapalı işlemin kayması iki katına çıkarıldığında komisyon farkı dahil net −4,6832 USDT oldu. Bir mum gecikmeyle altı kesitin tamamı negatifti. Bu sonuçlardan canlı kullanım kararı çıkmaz.

    python -B -X utf8 paper_filter.py analiz.html ../public47-5.json.gz ../public47-4.json.gz ../public47-3.json.gz ../public47-2.json.gz ../public47-1.json.gz ../public47-0.json.gz

İleri değerlendirme için --forward seçeneği eski altı blokla çakışan değerlendirme dönemlerini reddeder. 120 ısınma mumu sonrasında 25 Aralık 2026 03.30 UTC veya daha geç başlayan 30 günlük blokların tamamını değerlendirir. İlk yeni arşivden önce kural ve maliyetler sabit tutulmalıdır. Bu tarih denetimi arşivin gerçekten yeni olduğunu tek başına doğrulayamaz. Yeni piyasa verisi alınmadı, ileri değerlendirme henüz yapılmadı.

## 4.9.0 • Ayrı geçmiş dönem kontrolü

Filtre değiştirilmeden daha önceki altı arşivin dışında kalan 1 Ocak–31 Mart 2025 UTC aralığı için [Binance Spot mumları](https://developers.binance.com/docs/binance-spot-api-docs/rest-api/market-data-endpoints) alındı. BTC, ETH, BNB, SOL, XRP, ADA, DOGE ve LTC / USDT, üç bağımsız 30 günlük blok, her blok için ayrıca 120 mum ısınma. Bu veri geriye dönük bir dış örneklem. Tarihleri eğitim arşivinden önce, pariteleri farklı. İleri test veya tüm altcoin piyasası hakkında kanıt sağlamaz.

    python -B -X utf8 paper_filter.py --historical Dogrulama.html ../blind49-0.json.gz ../blind49-1.json.gz ../blind49-2.json.gz

Normal koşullarda filtresiz −3,1956 ve filtreli −3,1285 USDT. Filtreli üç sonuç da negatif. Kayma iki katına çıkınca filtresiz −3,2158 ve filtreli −5,0419 USDT. Bir mum gecikmeyle −4,5182 ve −2,2461 USDT. Marjinal fark ve stres kaybı nedeniyle filtreyi gerçek işlem kararına taşımadık. Bu dönemlere göre kural değiştirilirse yeni değerlendirme verisi gerekir.

Sinyal önbelleği yalnız tek karşılaştırma boyunca paylaşılır. public47-0 son 10 gün, altı koşu, üç tekrar medyanı 0,526 saniyeden 0,170 saniyeye indi. Aynı veride sonuç sözlüklerinin tamamı eşleşti. Ölçüm dosya okumayı ve masaüstü uygulamasını içermez.
