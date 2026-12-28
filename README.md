# CODEGA RADAR - BOT

Windows için Binance Spot terminali. Piyasa taraması ve mum grafikleri anahtarsız çalışır. Gerçek emir gönderebilir. Kâr garantisi yoktur. İşlem tutarının tamamı kaybedilebilir.

## 4.18.1 • Windows güncelleme bağlantısı

Python sertifika doğrulamasında hata alırsa güncelleyici GitHub bağlantısını Windows'un HTTPS doğrulamasıyla yeniden dener. İndirme boyutu ve proje imzası kontrol edilir. Sürekli oturum açıkken geçiş bekler. Canlı işlem kuralları değişmedi.

## 4.18.0 • Tarama neden bekliyor?

- Tarama panelinde **Neden?** ile son 24 saatte uygulamanın gözlediği 15 dakikalık mumların dağılımını görün. Aynı mumun son geçerli ekran taraması sayılır. Pencere yeniden açıldığında sayaç sıfırlanır. İşlem motoru ayrıca tarama yapar.
- Yetersiz parite, düşük yükseliş oranı ve sinyal yokluğu ayrılır. Bir aday bulunması emir gönderildiği anlamına gelmez.
- Çevrimdışı dinamik çıkış deneyinde kapanışta belirlenen ivme kaybı sonraki mum açılışından fiyatlanır. Canlı emirler ve alım kuralları değişmedi.

## 4.17.0 • Okunabilir işlem menüleri

- İşlem, Ayarlar ve API sekmelerinde anahtarlar Açık veya Kapalı durumunu metinle gösterir.
- Oturum sürerken Göster ve Gizle ile alım ayrıntıları incelenebilir. İşlem ayarları kilitli kalır. Sürekli modda geçerli olmayan alım adedi alanı gizlenir.
- Devamı düğmesi menüyü aşağı kaydırır. En altta Başa dön görünür.
- Zarar koruması, piyasa filtresi ve emir kuralları değişmedi.

## 4.16.0 • İki stop sonrası alım molası tercihi

İşlem sekmesindeki **Zarar koruması • 2 stop / 24 sa** kutusu varsayılan olarak işaretlidir. Bu kural, son 24 saatte en az iki stop kaydı varsa yeni alımları bekletir.

- Bir sonraki oturum için kutuyu kaldırıp uyarıyı onaylayabilirsiniz. Mevcut bekleme süresi dolmadan gerçek işlem başlatılabilir. Yeni kayıp riski vardır. Kutuyu kaldırmak tek başına emir göndermez. Başlatmadan önce kutuyu yeniden işaretleyebilirsiniz.
- Tercih hem standart hem sürekli oturumda kullanılabilir. Oturum bitince, hesap kaydı değişince veya uygulama yeniden açılınca mola kuralı tekrar etkinleşir. Geçmiş stop kayıtları silinmez.
- Açık emir takibinde ve işlem sürerken tercih değiştirilemez. Pozisyon stopu, ilk stopta oturumun bitmesi, emir doğrulaması, bakiye ve komisyon kontrolleri değişmez. Okunamayan işlem günlüğünde yeni alım engellenir.

## 4.15.0 • Bağlı satış kontrolü

Açık emir sayacı tüm Spot hesabını gösterir. Yeni satır, yerel plandaki hedef ve stop emirlerinin gelen açık emir yanıtıyla eşleşip eşleşmediğini gösterir. Aynı paritedeki ilgisiz bir satış tek başına eşleşme sayılmaz.

- Emir kimlikleri yerel gönderim ve hemen arkasındaki yanıt kaydından alınır. Parite, ortak grup, satış türleri, hedef fiyatı, stop tetikleyicisi ve miktarlar karşılaştırılır. Kısmi gerçekleşme ayrıca belirtilir.
- Son açık emir yanıtı 40 saniyeden eskiyse veya kayıt eksikse eşleşme onaylanmaz. İki çıkışın görünmemesi tek başına satış ya da iptal kanıtı değildir. Binance Spot emirleri ve işlem geçmişini kontrol edin.
- Eşleşme bir anlık görüntüdür. Bakiyenin tamamının korunacağını, stopun belirli bir fiyattan gerçekleşeceğini veya zararın önleneceğini garanti etmez.
- Fırsat radarındaki “Emir beklerken” sanal hesabı yalnızca bu eşleşme güncel olduğunda yeni sanal giriş değerlendirir. Gerçek emir kuralları değişmedi. Yeni API sorgusu eklenmedi.

## 4.14.0 • Yeni alımdan önce net nakit kontrolü

Standart veya sürekli oturumda hedef satış tamamlandığında, otomatik devam için kalan alım hakkı varsa bot önce ilgili emir grubunu ve iki emrin gerçekleşmelerini denetler. Ücretler dahil satıştan dönen USDT, harcanan toplam USDT'nin en az 1,001 katı olmalıdır. Kalan küçük coin bakiyesi nakit kazanca eklenmez. Gerçekleşme fiyatı kaymayı zaten içerir.

- Alış ve satış için birer salt okunur [Binance Spot işlem geçmişi](https://developers.binance.com/docs/binance-spot-api-docs/rest-api/account-endpoints) sorgusu yapılır. Kimlik, yön, gerçekleşen miktar ve tutarlar karşılaştırılır.
- USDT ve işlem gören coin cinsinden ücretler desteklenir. BNB gibi üçüncü varlık ücretleri, eksik veya çelişen kayıtlar, bağlantı hatası ya da eşik altı sonuç oturumu sonlandırır. Daha sonra elle başlatılan yeni oturum ayrı değerlendirilir.
- Bu denetim ilk alıma, açık pozisyonlara, satış emirlerine veya yalnızca takibe müdahale etmez. Stop ve diğer risk kontrolleri korunur. Kontrol tüm portföyün kârını göstermez ve bir sonraki işlemde kaybı önleyemez.

## 4.13.0 • Tekrarlanan sinyaller ve veri güncelliği

- Sürekli oturumda bir parite için emir gönderilmişse aynı veya daha eski 15 dakikalık mumla aynı pariteye yeniden emir gönderilmez. Arada başka pariteye geçilse bile bu kural geçerlidir. Hiç dolmayan gönderimler de sayılır. Yeni adaylar taranmaya devam eder. Kayıt yalnızca mevcut oturum boyunca tutulur. Standart mod değişmez.
- İşlem paneli bekleme sırasında atlanan eski sinyalleri sayar. Beklenen kontrolden 30 saniye sonra hâlâ yanıt gelmemişse veya zamanlayıcısız bir adım 90 saniyeyi aşmışsa uyarı gösterir. Uyarı hiçbir emri iptal etmez veya yeniden göndermez.
- İşlem sekmesindeki 24 saatlik özet iki dakikadan eskiyse veya saat beş saniyeden fazla ilerideyse tutarlar gizlenir. Açık emir listesi değiştiğinde yeni rapor beklenir.
- Bu sürüm kendiliğinden yeni gerçek işlem oturumu başlatmaz. Yeniden giriş kısıtı işlem fırsatlarını azaltabilir. Getiri etkisi ölçülmemiştir.

## 4.12.0 • Oturum takibi

İşlem sekmesindeki oturum paneli, işlem oturumu veya mevcut emir takibi başladığında görünür. Standart ve sürekli modlarda tarama sayısını, hedef satış sayısını ve son sonucu gösterir. Hedef sayısı net kâr ölçümü değildir. Yalnızca takip modunda yeni alım kapalıdır.

- Piyasa filtresi, uygun aday bulunamaması ve giriş koşullarının geçilememesi ayrı gösterilir. Kalan süre tahminidir. Süre bitince sonuç gelene kadar yanıt beklenir.
- Panelin üzerine gelerek son sekiz farklı durum kaydına bakabilirsiniz. Bilgiler bellekte tutulur. Oturum bittiğinde son neden yeni oturuma veya uygulama kapanana kadar görünür.
- Güncel emir ve fiyat verisi varsa izlenen sabit satış stoplarından en yakın olanın mesafesi başlıkta gösterilir. Gizleme açıkken veya geçerli ölçüm bulunmadığında başlığa eklenmez. Bu bilgi fiyat örneğine dayanır ve satış teyidi değildir.
- İşlem kuralları ve yetkileri değişmedi. Yeni borsa sorgusu eklenmedi. Güncelleme ile yeni gerçek işlem oturumu başlatılmaz.

## 4.11.0 • Hedef sonrası sürekli tarama ve alım

İsteğe bağlı gerçek işlem modudur. Varsayılan olarak kapalıdır. Yeni oturumda İşlem → Alım sınırı bölümünde alım başına tutarı seçin. **Her hedeften sonra otomatik devam et** kutusunu işaretleyip **Sürekli başlat • Gerçek işlem** düğmesine basın. Bu seçim sadece o oturum için geçerlidir.

- Oturum boyunca alım sayısı ve toplam hacim sınırsızdır. Her alım seçilen tutarla sınırlıdır. Ücretler ve kayıplar birikebilir. Aynı anda tek bot işlemi izlenir.
- Alış ve hedef satışının aynı emir grubunda tamamen dolduğu, stopun işlem görmeden sonlandığı doğrulandığında bot yeniden tarar. Son pariteyi atlar. Uygun başka sinyal yoksa bekler. İptal edilen, hiç dolmamış FOK alışının ve bağlı emirlerinin sona erdiği doğrulanırsa bir dakika sonra yeniden tarar.
- İlk stop, belirsiz emir durumu, yetersiz bakiye veya bağlantı hatası yeni alımları durdurur. Hedefin dolması net kazanç garantisi değildir. Piyasa ve işlem öncesi kontroller korunur.
- **Yeni alımları durdur** sonraki girişleri engeller. Gönderilmiş emirler borsada kalır. Sürekli oturum açıkken indirilen güncelleme oturum bitince uygulanır. Program yeniden açıldığında mevcut emirler yalnız izlenir, yeni sürekli oturum başlatılmaz. Önceden açık işlemler otomatik olarak sürekli moda geçirilmez.

## 4.10.0 • Süreye bağlı sanal çıkış

Tarama → Karşılaştır → Fırsat radarı → Süre • 2 sa. Bu bağımsız sanal hesap 30 USDT ile başlar ve tek paritede 7 USDT kullanır. Daha önceki beş sanal modelin geçmişi korunur. Yeni satırın başlangıcı daha geç olabilir.

İki saatten sonra güncel alış kotasyonundan tahmini satış, giriş ve çıkış maliyetlerinden sonra en az %0,10 net getiri sağlarsa sanal çıkış yapılır. Normal hedef ve stop öncelikleri korunur. Fiyat yetersizken süre tek başına satışa yol açmaz. Stop zarar yazabilir. Süre çıkışından sonra aynı parite beş dakika atlanır. Boşalan yer en erken sonraki örnekte uygun sinyale açılır. Gerçek emirler ve açık pozisyonlar bu deneye dahil değildir.

Normal maliyetlerde 22 sanal süre çıkışı toplam +0,314 USDT üretti. Buna karşın bütün portföy, süre sınırı olmayan tek pozisyonlu modelden toplam 0,248 USDT geride kaldı. Bunlar daha önce incelenen iki arşivdeki dokuz farklı kesitin toplamlarıdır. Canlı kullanım için avantaj kanıtlanmadı.

## 4.9.0 • Sanal strateji denetimi

Başlat menüsünde CODEGA RADAR - BOT → Sanal Strateji Raporu. Kurulumla gelen çevrimdışı rapor, 2025 ilk çeyreğinde sekiz paritede yapılan ayrı geçmiş testi gösterir. Gerçek hesap getirisi içermez. Filtre üç dönemin üçünde de zarar etti. Gerçek emir kararlarına eklenmedi.

Fırsat radarında komisyon, makas ve kayma yalnızca kapanan sanal işlemlere aittir. Net K/Z bu masrafları zaten içerir. Tek yer doluyken çift modelin alabildiği işlemlerde kaçan kâr ve önlenen zarar ayrı gösterilir. Eksik veya gecikmiş açık pozisyon fiyatı o sanal hesabın yeni girişini bekletir. Bozuk sanal kaydın üzerine yazılmaz. Önceki firsat-v1.json dosyası korunur ve yeni defter ayrı başlar.

## Fırsat radarı

Tarama → Karşılaştır → Fırsat radarı. Ana panelin piyasa örneklerini kullanır. Ek bağlantı açmaz, borsa hesabına veya emir gönderen fonksiyonlara erişmez. Ekran kapalı olsa da uygulama çalıştığı sürece hesaplar izlenir. Sonuçlar bu bilgisayarda firsat-v2.json dosyasına yazılır. Program kapalıyken oluşan hareketler geri doldurulmaz.

Her hesap 30 sanal USDT ile başlar. Tek • 7 tek pozisyonda 7 USDT, Çift • 7 iki ayrı paritede 7’şer USDT ve Tek • 14 tek pozisyonda 14 USDT kullanır. Çift • dinamik iki ayrı paritede 7’şer USDT ile çalışır. Emir beklerken satırı, yerel plandaki parite için güncel açık satış stopu gözlenirken başka bir paritede tek 7 USDT sanal giriş dener. Hem sinyal anında hem bir sonraki örnekte aynı paritede açık satış stopu görülmelidir. Bu satır kendi sanal çıkışını takip eder. Mevcut gerçek işlemin kârını içermez.

Taranan USDT paritelerinde 40–85 saniyelik örnekte en az %0,30 yükseliş, en az 30 işlem, 24 saatlik ortalamanın en az üç katı işlem hızı ve en fazla %0,15 makas aranır. Hız ve artış sırasıyla öncelik verilir. Aynı parite beş dakika içinde yeniden sinyal üretmez. Sonraki ölçümde satış kotasyonu sinyal fiyatından %0,3’ten fazla uzaklaşmışsa giriş atlanır. Güncel fiyat yoksa açık değer gizlenir. Örnekler arasındaki hareketler kaçabilir.

Her yönde %0,10 komisyon ve %0,05 kayma, stop −%2. Hedef fiyatı net %0,10 eşiği ve %0,3 miktar payıyla hesaplanır. Sanal değerleme tüm miktarı kapsar. Dinamik modelde hedef görülünce çıkış izlenmeye başlar. Önceden görülen zirvenin %0,4 altında ya da art arda iki düşüş gözlenince çıkış denenir. 24 saatte iki zararlı kapanıştan sonra yeni sanal girişler bekler. Açık pozisyonlar izlenmeye devam eder. Hesaplar birbirinden bağımsızdır.

Farklar tahmini açık pozisyon sonuçlarını da içerir. Sıra, pozisyon açılırken o hesapta başka bir parite tutulup tutulmadığını belirtir. İkinci sırada açılanların toplamı, iki hesap arasındaki farkla aynı olmayabilir. Bir işlemin alınması sonraki sinyallerin değerlendirilmesini etkiler. Canlı alım sınırları, çıkışlar ve yeniden başlatma kuralları değişmez.

## Yeni oturumlarda net hedef

İşlem → Alım sınırı → Yeni oturumda net %0,10 hedefle. Bu bilgisayara özel seçim mevcut emirleri değiştirmez. Yeni kurulumlarda kapalıdır. Devam Et ile başlatılan yeni bir oturumda etkinleştirilirse uygulama her uygun adayda Binance Spot hesap komisyonlarını okur. Alıcı ve satıcı ekleri, özel komisyonlar ve vergi oranları dahil edilir. Her bileşende yüksek olan maker veya taker oranı kullanılır. İndirim varsayılmaz. Komisyon doğrulanamazsa yeni alım yapılmaz.

Satış limiti, tüm alış tutarı ve tahmini alış masrafının %100,1’ini tahmini satış masrafından sonra karşılayan ilk geçerli fiyat adımına yukarı yuvarlanır. Satılmayan küçük bakiye gelir sayılmaz. Brüt fiyat hareketi bu nedenle %0,10’dan yüksek olmalıdır. Satış emri alışla beraber bağlı emir olarak iletilir. Hedefin gerçekleşmesi garanti edilmez. Komisyon değişebilir ve kısmi dolum olabilir.

Hedef satış tamamen dolduğunda oturumda alım hakkı varsa yaklaşık 15 saniyelik kontrol döngüsünde yeni tarama başlar. Başka uygun parite bulunmadan emir gönderilmez. Alım sayısı, bütçe, piyasa filtresi, stop ve ara verme kuralları korunur. Açık emirle yeniden başlatma yalnızca takip yapar.

## Çıkış testi

Ayarlar → Strateji laboratuvarı → Çıkış testi. Ortak Radar sinyallerinde brüt %4 hedef ile net %0,10 ve %0,50 hedeflerinin sanal karşılaştırmasıdır. Her portföy 30 USDT ile başlar ve aynı anda tek 7 USDT pozisyon taşır. Her yönde %0,10 komisyon ve %0,05 kayma kullanılır. Hızlı limit hesabında %0,3 satılmayan miktar payı varsayılır. Sanal değerleme pozisyonun tamamını çıkış fiyatında değerlendirir. Canlı miktar ve fiyat adımları, gerçek komisyonlar, oturum başına alım sayısı ve emir kuyruğu modellenmez. İki stop sonrası 24 saatlik pencere izlenir. Yüksek kazanma oranı net kârı garanti etmez.

## Kâr filtreleri

Ayarlar → Strateji laboratuvarı → Kâr filtreleri. 4.6.0 ile başlayan bu ileriye dönük sanal test, pencere kapalıyken de bot çalıştığı sürece sürer. Eski kayıtlara sonuç eklemez. Binance herkese açık fiyatlarını kullanır. Kayıtlar yerel filtre-v1.json dosyasındadır. Yeni emir göndermez ve canlı stratejiyi seçmez.

Güçlü hacim karşılaştırması, en az 30 USDT paritesinde saatlik yükselenlerin oranı en az %60 olduğunda Radar sinyalleri arasından hacim çarpanı en az 2,5 olanları mevcut tarama sırasıyla değerlendirir. İlk uygun sinyal için taramadan sonraki satış kotasyonunda sanal giriş yapılır. Sonraki alış kotasyonları çıkış koşullarını ölçer. Makas en fazla %0,15 olabilir. Dört hesap aynı anda tek bir ortak fırsatı izler.

Dar makas modeli girişte en fazla %0,05 makas ister. Fiyat sınırı modeli satış kotasyonu son kapanışı %0,10’dan fazla aşıyorsa işlemi eler. İki filtre modeli her iki koşulu arar. Bunlar test varsayımlarıdır. Filtreye takılan işlem kapanana kadar ilgili hesap nakitte kalır. Her hesap 30 USDT ile başlar ve işlem tutarı 7 USDT’dir. Hedef +%4, stop −%2. Alışta ve satışta %0,10 ücret ve %0,05 kayma varsayılır.

Net K/Z, fark, önlenen zarar, kaçırılan kâr ve ek kayma yalnızca kapanmış karşılaştırmalara aittir. Fark, filtreli hesabın netinden temel modelin neti çıkarılarak hesaplanır. Zararı azaltmak net kâr elde edildiği anlamına gelmez. Ek kayma, aynı işlem miktarları ve zamanlarında her yönde %0,10 kayma varsayımıyla net sonucu gösterir. Açık tahmin güncel fiyat olmadan gösterilmez. Aradaki fiyat sıçramaları, bağlantı kesintileri, emir defteri derinliği, gerçek emir kısıtları ve oturum sınırları sonuçları etkileyebilir.

## Satış stopu uyarısı

Sağ paneldeki açık emir sayacının altında sabit satış stopuna en yakın paritenin mesafesi gösterilir. Hesap (son fiyat / stop fiyatı − 1) × 100 şeklindedir. Binance Spot açık emirlerindeki etkin STOP_LOSS ve STOP_LOSS_LIMIT satışları taranır. İz süren emirler kapsam dışındadır. Fiyat 30 veya emir yanıtı 40 saniyeden eskiyse mesafe gösterilmez. Birden fazla stop varsa fiyatı eksik olanlar belirtilir. Fiyat ve emir sorguları eşzamanlı değildir. Aradaki hareketler kaçabilir.

Ayarlar → Satış stopuna %0,5 kala uyar. Bu seçenek varsayılan olarak açıktır. Mesafe %0,5 veya altındayken bir uyarı çıkar. Aynı emir için yeniden uyarı mesafe %0,75 üzerine çıktıktan sonra etkinleşir. Uygulama yeniden başladığında ilk ölçüm tekrar bildirim oluşturabilir. Bildirim emir göndermez, stopun gerçekleştiğini veya satış fiyatını doğrulamaz.

## 7 ve 30 günlük test

Ayarlar → Strateji laboratuvarı → 7 günlük test veya 30 günlük test. Son taramadan en az 30 ve en çok 55 USDT paritesi kullanılır. Her paritede 792 veya 3000 kesintisiz kapalı 15 dakikalık mum aranır. İlk 120 mum göstergeler içindir. Yedi gün 4 + 3, otuz gün 20 + 10 olarak bölünür. İlk dönemde en az bir işlem kapatan ve en yüksek pozitif toplamı sağlayan model liderdir. Son dönem sonuçları bu seçimi etkilemez.

Her dönemde 30 sanal USDT ile başlanır. Açık pozisyonlar tahmini çıkış değeriyle sayılır, yeni döneme taşınmaz. Ek kayma aynı miktarlar ve zamanlarda her yönde %0,05 yerine %0,10 kayma varsayar. Üstteki ek kayma özetine girmek için iki dönemde de en az bir kapanış ve pozitif stres sonucu gerekir. Düşüş, ölçülen sanal portföy değerinin önceki zirveden en yüksek yüzdelik kaybıdır. Zarar serisi, kontrol dönemindeki art arda zararla kapanan en fazla işlem sayısıdır.

Grafik için bir strateji satırı seçin. Çubuklar test başlangıcına göre 24 saatlik değişimleri gösterir. Mavi çizgide hesap sıfırlanır. CSV kaydet düğmesi günlük değişim ve dönem içi birikimli sonuçları dışa aktarır. 31 veya daha çok paritede kontrol dönemi her seferinde bir parite çıkarılarak yeniden oynatılır. %60 filtresi ve sıralama kalan paritelere göre yeniden hesaplanır. Ek kayma altındaki pozitif sonuç sayısı ve en düşük sonuç her modelin son CSV satırındadır. Bu sayı olasılık değildir.

Test geçmiş seçim yanlılığı taşır. Güncel parite kümesi değiştiğinde aynı tarih aralığı farklı sonuç verebilir. Saatlik yükseliş oranı en az %60 olduğunda hacim çarpanı sırasıyla giriş dener. Canlı emir defteri, oturum kilitleri ve kısmi dolumlar modellenmez. Tekrar tekrar aynı kontrol dönemine göre seçim yapılırsa sonuç bağımsız sayılmaz. Testler gerçek emirleri değiştirmez.

## Spot cüzdan ve güncellemeler

Üstte **Cüzdan** veya sistem tepsisinde **Spot cüzdan** ile açılır. Başlat menüsündeki Spot Cüzdan kısayolu veya --wallet seçeneği bağımsız görünümü açar. Sadece açıkken 30 saniyede bir sıfır olmayan Spot bakiyelerini okur. Serbest USDT ile tüm serbest varlıkların tahmini USDT değerleri farklıdır. Güncel doğrudan fiyat veya BTC, USDC, TRY, BNB, ETH ve EUR üzerinden tek ara dönüşüm kullanılır. Piyasada listelenmeyen LD kodları ve fiyatı olmayanlar toplam dışındadır. Filtrelerin etkisi tablo ile sınırlıdır. Ücret ve kayma tahmine dahil değildir.

Kararlı sürüm bulunduğunda ilerleme kartı açılır. Boyut biliniyorsa indirme yüzdesi gösterilir. İmza ve emir doğrulamasından sonra yeni süreç başlar. Kartı kapatmak güncellemeyi iptal etmez. Ayarlar üzerinden tekrar görüntülenebilir. Geçiş başarısız olursa eski sürüm korunur. 4.3 öncesinden geçişlerde ilk bildirim yeni sürümün emir kontrolü sırasında görünür.

## Yeni alım filtresi

4.8.0 sürümünde canlı alım oturumunda ek ön koşul uygulanır. O anki strateji taramasında en az 30 farklı USDT paritesi ve aynı döneme ait kapanmış mumlar gerekir. Son kapanışı bir saat önceki kapanıştan yüksek olanların oranı en az %60 olmalıdır. Sabit fiyat yükseliş sayılmaz. Yetersiz, geçersiz ya da eski veri yeni girişi engeller. Bu kontrol taramada ve emir hazırlığında tekrarlanır. Var olan satış emirleri, risk sınırları ve manuel başlatma korunur. Ekran taraması ile oturumun emir öncesi kontrolü farklı anlarda çalışır. Altcoin radarı ve kısa sanal kıyaslamalar bu giriş filtresinden bağımsızdır. 7 ve 30 günlük testler kendi geçmiş parite kümelerine %60 koşulunu uygular.

## Altcoin radarı

Sol üstte **Altcoin radarı** tüm işlem gören Binance Spot paritelerini gösterir. Baz varlık sayısı sabit coinleri ve BTC gibi varlıkları da içerir. Arama ve piyasa filtresini birlikte kullanabilirsiniz. Varlık başına tek satır açıkken her baz varlık için seçilen sıralamadaki ilk parite görünür. Çift tıklama grafiği açar. Takibe dahil etmek emir göndermeyi etkinleştirmez.

5 ve 15 dakikalık değişimler, uygulama açıkken biriken ve hedef zamana en fazla 30 saniye uzaklıktaki örneklerle hesaplanır. Kısa değişim 10–85 saniyelik gözleme dayanır. Hız çarpanı, en az 40 saniyede 30 işlem gözlendiğinde son işlem sıklığının günlük ortalamaya oranıdır. Ani hareket için bu oran en az 3 olmalıdır. Yeni fiyat gelmeyen pariteler bekleyenler arasındadır. Tarama ve otomatik işlem koşulları ayrıdır.

## Strateji laboratuvarı

**Tarama → Karşılaştır** ya da **Ayarlar → Strateji laboratuvarı** ile açılır. Laboratuvar canlı hesaba emir göndermez. Beş bağımsız 30 USDT sanal portföy Radar sinyalini, aynı sinyale en az 2,5 kat hacim ekleyen kuralı ve aynı sinyali 52–62 RSI aralığı ile sınırlayan kuralı karşılaştırır. Dördüncü portföy Radar sinyaliyle %2 yükseliş sonrası en yüksek gözlemin %1 altına stop yerleştirir. Geçmiş testinde yeni zirve sonraki mumdan itibaren geçerlidir. Beşinci portföy Radar sinyaliyle en geç 60 dakika dolduktan sonraki ilk gözlemde çıkmayı dener. Sabit hedef ve stop önceliklidir. Bu değerler sanal deney varsayımlarıdır. Karşılaştırmanın aynı anda başlaması için 4.0 sürümü yeni sanal kayıt kullanır. Önceki sanal kayıt korunur. Her biri aynı anda bir pozisyon açabilir. Aynı strateji aynı 15 dakikalık sinyal mumundan ikinci kez giriş yapmaz.

Her alım 7 USDT, hedef +%4, stop −%2. Alış ve satışta ayrı ayrı %0,10 ücret ve %0,05 olumsuz kayma varsayılır. Toplam, kapanmış işlemlerin net sonucu ve açık miktarın tahmini satış sonrası sonucudur. Ücret ve kayma sütunları gerçekleşmiş sanal hareketlere aittir. En kötü sütunu en büyük kapanmış zararı, düşüş ise ölçülen portföy değerinin önceki zirvesinden en büyük yüzdesel kaybını gösterir.

**Canlı deneme** yalnızca mevcut taramadan sonraki piyasa ölçümlerini kullanır. İşleme girişte satış kotasyonu, çıkışta alış kotasyonu kullanılır. Ağ kesintisi ve örnekleme araları nedeniyle eşik geçişleri kaçabilir. Son 250 hareket ve toplamlar bu bilgisayarda sanal-v4.json dosyasında tutulur. Borsa emir kuralları, gerçek işlem oturumu kısıtları, sıra ve kısmi dolum modellenmez.

**Geçmiş mumlar** bugünkü tarama listesini kullandığından seçim yanlılığı taşır. En fazla 120 kapanmış mumun ilk 50 tanesi göstergeleri hazırlar. Sinyal sadece önceki mumlardan hesaplanır. Hacim oranına göre sıralanır, sonraki açılışta %0,10 toplam makas varsayılır. Aynı mumda iki eşik de görülürse stop önceliklidir. Çıkış saati mum sonudur. Bu test her başarılı taramada yenilenir, canlı denemeye eklenmez ve otomatik strateji değişikliği yapmaz.

## Oturum ve arka planda çalışma

Üstteki Oturum K/Z alanı, bot açıldığından beri yerel bot emirlerinden gerçekleşen sonucu ve takip edilen açık miktarın maliyete göre tahmini sonucunu USDT olarak gösterir. Devralınan pozisyonda ilk geçişte başlangıç için yerel emir kaydının oluşturulma zamanı kullanılır. Fiyat yaklaşık beş saniyede bir yenilenir. Gelecekteki satış ücretleri bilinmez. Eksik veride toplam gösterilmez. 24 saatlik rapor ayrı bir kayan penceredir.

Pencereyi kapatmak uygulamayı küçültür. Ayarlar veya sistem tepsisi menüsündeki **Botu tamamen kapat** oturumu bitirir. Son doğrulanmış özetler yerel oturumlar.jsonl dosyasına kaydedilir. Güncelleme ve beklenmedik kesinti sonrasında açık oturum korunur.

Ayarlar bölümündeki **Windows ile başlat ve çökme sonrası aç** seçeneği Windows kullanıcı oturumu açıldığında programı küçültülmüş olarak başlatır. Yardımcı süreç, 20 saniyeden uzun çalışmış uygulamanın hata koduyla kapanması durumunda yeniden başlatmayı dener. Bilgisayar uyurken veya çevrimdışıyken canlı takip yapılamaz. Yeniden başlatma yeni alım yetkisi vermez.

## İşlem bildirimleri ve bakiye

Ayarlar bölümünde **Alım ve satış bildirimleri** varsayılan olarak açıktır. **Örnek bildirim göster** ile emir göndermeden deneyebilirsiniz. Bot çalışırken takip ettiği emirlerin tamamı gerçekleştiğinde sağ altta sekiz saniyelik bir bildirim gösterir. Saat, borsadaki son emir güncellemesinin yerel saatidir. Devralınan bir alım ilk kez doğrulandığında da görüntülenebilir. Son 256 bildirim için tekrar kontrolü yapılır. Tutarları gizleme seçeneği bildirimler için de geçerlidir.

**API → Emirsiz bağlantı testi** Spot ve Esnek Earn bakiyelerini ayrı gösterir. Gereken tutar seçili tek alımı ve 0,02 USDT tamponu kapsar. Test para taşımaz ve abonelik ayarlarını değiştirmez.

## Kullanım

[Son kararlı sürümden](https://github.com/codegatr/codegaradar/releases/latest) **CODEGA-RADAR-BOT-Kurulum-4.18.1.exe** dosyasını indirin. Kurulum kişisel Windows hesabınıza uygulamayı, kılavuzu ve seçtiğiniz kısayolları ekler. Windows ayarlarından kaldırmak yerel işlem kaydını ve anahtar kasasını silmez. Uygulama içi güncelleme imzası Windows Authenticode imzasından farklıdır.

- **Emirler → Tüm açık emirler** tüm Spot paritelerindeki emirleri gösterir. Açık emirler her sekmede 15 saniyede bir sorgulanır. Sayaca tıklayarak listeyi açabilirsiniz. Parite geçmişi açıkken 30 saniyede bir yenilenir. Başlıktaki emir sayısının yanında sorgu saati vardır.
- **Seçili parite geçmişi** grafikteki paritenin son 50 emrini listeler. Dolan, kalan, yüzde, durum ve tetik fiyatını kontrol edin. İptal edilmiş emrin dolmayan kısmı açık emir değildir. Aynı gruptaki bağlı satışlar tek pozisyona ait olabilir.
- **API** sekmesinde kendi HMAC bilgilerinizi kullanın. Çekim ve transfer yetkisi vermeyin. İsteğe bağlı kayıt Windows DPAPI ile kullanıcı hesabında saklanır. Bilgileri ve günlükleri depoya eklemeyin.
- **İşlem → Devam Et • Gerçek işlem** gerçek parayla otomatik alım satımı başlatır. Önce tutarı ve alım sayısını kontrol edin. Standart oturumda en fazla iki alım, alım başına 6–7,49 USDT ve ayrıca komisyon uygulanabilir. İlk stop sonrası yeni alımlar durur. Stop fiyatı ve gerçekleşme garanti edilmez.
- **Yeni alımları durdur** Binance üzerindeki emirleri iptal etmez. **Emir kontrolü** önceki kaydı sorgular. Bekleyen kayıtları silmeden önce Binance üzerinde kontrol edin.
- **Ayarlar** bölümünden görünümü ve tarama aralığını düzenleyebilirsiniz. Kişisel test raporları dağıtıma dahil değildir.

## Güncellemeler

Açılışta ve 15 dakikada bir kararlı GitHub Releases sürümü denetlenir. Ayarlar bölümünden elle denetleyebilirsiniz. EXE adı ve SHA-256 özeti uygulamaya gömülü Ed25519 açık anahtarıyla doğrulanır. Sürüm numarası artmalıdır. İndirme veya imza hatasında mevcut uygulama çalışmaya devam eder.

2.7.0 ve sonraki sürümler açık emir varken de güncelleme alır. Emir gönderimi ve yerel kayıt yazımı bitmeden devir yapılmaz. Yeni süreç Binance emir grubu ve kimliklerini salt okunur sorgularla doğrular. Hazır sinyali gelmezse eski sürüm çalışmayı sürdürür. Aynı bilgisayardaki yerel kayıt kullanılır. Başka bir bilgisayara kurulum yapmak emir kaydını taşımaz.

Uygulama açıldığında bekleyen bir kayıt varsa ek tıklama gerektirmeden mevcut satışları takip eder. Geçici doğrulama hatalarında kayıt korunur ve yeniden sorgulanır. Bu işlem yeni alım yapmaz, mevcut emirleri yeniden göndermez veya iptal etmez. İşlem sonuçlanınca yeni alım oturumu kullanıcı tarafından başlatılır. Alım molası ve bakiye kontrolleri geçerlidir.

## Windows üzerinde geliştirme

Python 3.14 x64 ve temiz bir sanal ortam kullanın.

    python -m pip install -r requirements.txt
    python -m unittest -v
    python -m PyInstaller --noconfirm radar.spec

Sürüm için updater.py içindeki CURRENT ve radar.spec içindeki EXE adını, version.txt içindeki sürümü birlikte değiştirin. Yayıncı bilgisayarında python sign_release.py dist/CODEGA-RADAR-BOT-4.18.1.exe komutunu yeni sürüm adına uyarlayın. GitHub üzerinde vX.Y.Z etiketiyle CODEGA-RADAR-BOT-X.Y.Z.exe ve CODEGA-RADAR-BOT-X.Y.Z.exe.sig dosyalarını birlikte yayımlayın. Özel imza anahtarı yayıncı bilgisayarında Windows DPAPI ile saklanır. Anahtar kaybı elle yeniden kurulum gerektirir. Fork için kendi anahtarınızı ve depo adresinizi kullanın.
 
## Hızlı hareketler

Tarama menüsündeki Hızlı hareketler ekranı, güncel veri gelen Spot paritelerini ölçüm süresine göre dakikaya çevrilmiş mutlak fiyat değişimiyle sıralar. Ölçüm en az 40 saniye gerektirir. İşlem hızı son işlem kimliklerinin farkından tahmin edilir.

Strateji, uygun USDT havuzunda günlük hacmi en yüksek 40 pariteye ek olarak en az 30 işlem ve dakikada en az %0,15 mutlak fiyat değişimi gözlenen en fazla 15 pariteyi inceler. 90 saniyeden eski hız ölçümleri kullanılmaz. Sinyal koşullarını sağlayanlar arasında yukarı yönlü ve normal hızının en az iki katına çıkmış pariteler önceliklidir. Bu sıralama kârlılık tahmini değildir.

Açık pozisyon sırasında piyasa taraması sürer. Yeni alım için önceki pozisyonun hedefle kapanması, kalan oturum hakkı ve farklı bir uygun parite gerekir. Stop veya belirsiz emir durumunda yeni alım durur.

## İşlem geçmişi ve kâr/zarar

Üstteki **Raporlar** düğmesi yerel bot geçmişini Türkiye saatiyle gösterir. Son 24 saat, 7 gün, 30 gün ve tüm kayıtlar arasından seçim yapabilirsiniz. Grafik, dönemdeki her satış gerçekleşmesini zaman sırasıyla toplar. Açık pozisyonlar grafiğe dahil edilmez. CSV seçilen dönemi içerir. Ana terminali açmadan yalnızca raporu görüntülemek için EXE dosyasını --report parametresiyle çalıştırabilirsiniz. Ekran açıkken her 60 saniyede bir yenilenir. Yerel CSV dosyaları özel finansal bilgi içerebilir.

Rapor yerel bot günlüğündeki emir kimliklerini Binance Spot gerçekleşmeleriyle eşleştirir. Manuel işlemler, yatırma ve çekmeler ile farklı botların işlemleri kapsam dışıdır. Her bağlı emir grubunda satışa düşen maliyet, komisyon sonrası alınan miktardan orantılı hesaplanır. Satılmayan miktar satış zararına eklenmez. Açık tahmin, açık gruplardaki kalan miktarın anlık fiyatı üzerinden hesaplanır. Kapalı gruplardaki küçük bakiyeler CSV sütununda yer alır. Bu değerler tüm cüzdanın günlük değişimini göstermez.

Coin cinsinden ödenen ücretler işlem fiyatından USDT karşılığıyla gösterilir. Üçüncü bir varlıkla ödenen ücretler veya parite başına 1000 gerçekleşme sınırına ulaşılması gibi durumlarda ilgili sonuç dışarıda bırakılır ve kısmi rapor uyarısı gösterilir.
Her alım öncesinde seçili tutar ve 0,02 USDT pay için yeterli serbest bakiye aranır. Bağlantı testi tek başına alım gücünü doğrulamaz.

## Grafik ve piyasa görünümü

Üst kartlar, saatlik fiyat örneklerini ve 24 saatlik değişimi gösterir. Bir karta veya radarın yanındaki dört pariteden birine tıklayarak grafiğini açın. Radar kutularındaki yüzdeler son kısa ölçümün fiyat değişimidir. Yükselen ve düşen sayıları, güncel fiyatı bulunan Spot paritelerinin 24 saatlik yönüne göre hesaplanır.

Yeni bir yerel emir planı oluştuğunda grafik ilgili pariteye geçer. Stop, alış limiti ve hedef yalnızca bu paritenin grafiğinde gösterilir. Bu seviyeler plan değerleridir. Gerçekleşmeleri Emirler sekmesinden kontrol edin. Başka bir grafiğe geçtiğinizde sağdaki düğme sizi plana döndürür. Büyüt düğmesi alt tabloyu geçici olarak gizler.

## Sade görünüm ve alım molası

Uygulama ayrıntılı görünümle başlar. Sade görünüm fiyat kartlarını, derinliği ve radarı gizler. Tercihiniz bu bilgisayarda saklanır. Alım sınırı düğmesi oturum ayarlarını açar. Bu bilgisayarda anahtar kaydı yoksa piyasa izlenebilir. Açık emirler ve kişisel rapor için bağlantı gerekir.

Son 24 saatte bu bilgisayarın yerel bot günlüğüne iki veya daha fazla stop kaydedilmişse yeni alımlar durur. En erken yeniden başlama zamanı işlem panelinde görünür. Sürenin dolması kendi başına yeni bir oturum başlatmaz. Başka bilgisayarların kayıtları ve manuel işlemler bu sayaca dahil değildir. Önceden gönderilmiş emirler iptal edilmez. Bu önlem zararları sınırlamayı amaçlar ve kayıp miktarını garanti etmez.

Özet, kayıtlı bot işlemleri için gerçekleşen net sonucu ve açık tahmini ayrı gösterir. Bağlı iki satışın miktarı bir kez sayılır. Tahminde, Spot bakiyesinin karşılayabildiği ve emirlerde doğrulanan kalan satış miktarı kullanılır. Kapsam dışında kalan küçük bakiyeler ve gelecek satış komisyonu dahil değildir. Veriler uyumsuzsa tahmin gösterilmez.

## Derinlik ve giriş koşulları

İşlem sekmesinde ayrıntılı görünüm açıkken seçilen paritenin ilk beş alış ve satış kademesi gösterilir. Fiyat ve adetler yaklaşık altı saniyede bir yenilenen anlık görüntülerdir. 20 saniyeden eski derinlik verileri gizlenir. Alış ve satış yüzdeleri görünen kademelerin toplam adet payıdır. Bu oran yön tahmini değildir.

USDT paritelerinde seçili tutarın ilk 20 satış kademesinde karşılanabildiği durumda miktar ağırlıklı ortalama fiyat ve en iyi satış fiyatından farkı gösterilir. Komisyon ve miktar yuvarlaması dahil değildir. Bu hesaplama limit emri yerleştirme biçimini değiştirmez.

Koşul kartı grafikten bağımsız olarak kapanmış 15 dakikalık mumları ve anlık makası kullanır. Tarama kapsamı ayrı kontrol edilir. Beş koşulun sağlanması işlem garantisi vermez. Bakiye, alım molası ve mevcut işlem kısıtları geçerlidir. Bu panel herhangi bir emir göndermez.

Tasarımda [Hummingbot piyasa verisi belgelerindeki](https://hummingbot.org/strategies/v2-strategies/data/) derinlik ve miktara göre fiyat sorgusu yaklaşımından yararlanıldı. Veriler doğrudan [Binance Spot API](https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market) üzerinden alınır. Hummingbot kurulumu gerekmez.

## Kurulum paketini oluşturma

Inno Setup 6.7.3 ve Türkçe dil paketini kullanın. setup.iss sürümünü EXE ile eşleştirin. Aynı dağıtım klasörüne Kilavuz.txt ve uygulama EXE dosyasını koyun. ISCC.exe /DPayload=C:\dagitim setup.iss komutunda kendi dağıtım dizininizi belirtin. Logo dosyalarını yenilemek için python setup_art.py çalıştırabilirsiniz.

## Çevrimdışı piyasa filtresi karşılaştırması

    python -B replay.py sonuc.csv --breadth arsiv.json.gz

Arşiv, en az 30 sabit USDT paritesini aynı zamanlardaki 15 dakikalık Binance mum dizilerine eşleyen gzip sıkıştırılmış JSON olmalıdır. İlk 120 mum hazırlık içindir. Sinyaller kapanmış mumlardan üretilir. Son bir saatte paritelerin en az %60’ı yükselmiş olma şartı açık ve kapalı olarak karşılaştırılır (gated=True ve False). Başlangıç 30 USDT, tek pozisyon 7 USDT. Her yönde %0,10 komisyon, %0,05 yarım makas ve %0,05 kayma varsayılır. Ek denemeler kaymayı ikiye katlar veya girişi bir mum geciktirir. Net kapalı işlem sonucu net, açık değer dahil sonuç total sütunundadır.

Bu deney mevcut sanal ani hareket sinyalini kullanır. Canlı stratejinin emir dolumlarını veya tarihsel seçim evrenini yeniden oluşturmaz. Sinyal adedi işlem adedi değildir. Deney canlı ayarları değiştirmez.

## Çevrimdışı çıkış deneyi

    python -B replay.py cikis.csv --exits arsiv.json.gz

Tarama karşılaştırmasıyla aynı arşiv biçimi ve maliyet varsayımları kullanılır. İki sanal portföy de 30 USDT ile başlar ve en çok iki eşzamanlı 7 USDT pozisyon taşır. Sabit hedef ve dinamik çıkış farklı sürelerde pozisyon taşıdığından giriş sayıları farklılaşabilir. Sonuçları toplam tahmini değer değişimi (total) ve mum kapanışlarındaki en yüksek düşüş (dd_pct) ile karşılaştırın. Yeni model seçimi veya canlı geçiş yapılmaz. Önceden incelenen dönemler bağımsız ileri test sayılmaz.
