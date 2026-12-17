# Katana Diagnostics V01

Windows ve Python 3.11 için Türkçe, salt okunur Neuronics Katana günlük görüntüleyicisi. Python kurulumunda Tkinter bulunmalıdır. Ek pip paketi gerekmez.

## Çevrimdışı deneme

Proje klasöründe PowerShell açıp `python Katana_V01.py` çalıştırın. **Dosya aç** ile `examples/axis1.txt` dosyasını seçin. Bu örnek R-02 ekranındaki satırlardan derlendi. Birinci eksende heartbeat hatası ve kontrol kartında V2.2.0 görünmelidir.

## R-02 günlüğü

Wi-Fi ve fabrika ağından ayrılmış bilgisayarın Ethernet adresi 192.168.1.100/24, robotun Ethernet A adresi 192.168.1.9 olmalıdır. **Robot günlüğünü oku** her basışta yalnızca bir GET /general_log.txt isteği gönderir. Program ağ ayarlarını değiştirmez. TCP 5566 kullanmaz, motor etkinleştirme ve kalibrasyon komutu içermez.

Tablo günlükteki son başlangıç bölümünü özetler. Okuma saati bilgisayarın saatidir. Sıfır sürüm değerleri ve kayıtlı hatalar tek başına donanım arızasını kanıtlamaz. Canlı heartbeat, enkoder değerleri veya hareket güvenliği bu ekrandan doğrulanamaz.

## Test

`python -m unittest -v` komutu örnek kayıt ve taklit HTTP bağlantısı kullanır. Robot gerekmez. Gerçek robot günlüklerini ve ağ yakalamalarını depoya eklemeyin.

[V02 tek seferlik KNI okuması](V02/README.md) için `python V02/Katana_V02.py` çalıştırın.

## V03 • Beş ölçümlük izleme

Proje kökünde `python V03/Katana_V03.py` çalıştırın. V02 klasörünü koruyun. V02.1 ile aynı bağlantı ve okuma işlevi kullanılır. Program açılışta bağlantı kurmaz. **5 ölçüm başlat** her başarılı okumadan 5 saniye sonra bir sonraki örneği alır. İlk iletişim hatasında durur. Okumayı durdur düğmesi bekleyen okumayı iptal eder, devam eden sorguyu tamamlar. Bu düğme robotu durdurmaz.

Tablodaki fark en yüksek ve en düşük ham sayım arasındadır. Kod değişimi ardışık örnekler arasındaki geçiş sayısıdır. Grafik her eksende ilk örneği sıfır alır. Sayaç taşması düzeltilmez. Oturumlar yerel kayitlar klasörüne CSV olarak kaydedilir. Eksen 1 uyarısı geçmiş günlükten gelir. Canlı heartbeat veya fiziksel konum doğrulaması yapılmaz.

[KNI durum kodları](https://github.com/uos/katana_driver/blob/kinetic/kni/KNI_4.3.0/include/KNI/kmlMotBase.h) sürüme göre farklı yorumlanabilir. Uygulamada motor veya kalibrasyon komutu yoktur.

## V04 • R-02 eksen sürümü karşılaştırması

V02 ve V03 kapalıyken proje kökünde `python V04/eksen.py` çalıştırın. R-02 doğrudan Ethernet A üzerinden bağlı, Wi-Fi kapalı olmalı. Program TCP 5566 üzerinden bir yankı kontrolü yapar ve kartın eksen 2 için bildirdiği sürüm 2.0.2 ise eksen 1 sürümünü ister. Hata olursa durur. V02'nin CRC kontrolünü ve hata ayrıntısı okumasını kullanır. Durum değiştirme ve hareket komutu içermez.

Kaynaklar [KNI recvSFW](https://github.com/uos/katana_driver/blob/kinetic/kni/KNI_4.3.0/src/Base/kmlMotBase.cpp) ve [400 6M180 örnek sürücü adresleri](https://github.com/uos/katana_driver/blob/kinetic/kni/KNI_4.3.0/configfiles400/katana6M180.cfg). 1 ve 2 adresleri örnek profilden alınmıştır. R-02 üzerinde henüz doğrulanmamıştır. Sürüm, ana kartın önbelleğinden gelebilir. Eksenin anlık haberleşmesini veya harekete hazır olduğunu kanıtlamaz. Beklenen küçük v yanıt başlığı uyuşmazsa program ham veriyi göstererek durur.

## V05 • R-02 eksen raporu

Diğer istemcileri kapatın. V01 ile aynı doğrudan Ethernet bağlantısında proje kökünden `python V05/rapor.py` çalıştırın. Rapor yerel kayitlar klasörüne yazılır. Önce açılış günlüğü, sonra KNI yankısı, her eksen için sürüm ve durum okunur. İlk hatada otomatik tekrar yapılmaz. Hata ayrıntısı için tek C1 isteği yapılabilir. V01 ve V02 modülleri gereklidir.

[KNI recvSFW ve recvPVP](https://github.com/uos/katana_driver/blob/kinetic/kni/KNI_4.3.0/src/Base/kmlMotBase.cpp) temel alınmıştır. V yanıtında R-02 örneğindeki adres ve alt komut kontrol edilir. D yanıtında küçük d başlığı varsayımı henüz donanımda sınanmadı. Tip ve PWM ham değerlerdir. Günlük ve kart yanıtları farklı zamanlardan olabilir. Eksen haberleşmesi, gerçek akım, korumalar ve mekanik durum bu raporla doğrulanamaz. Hareket, reset, kalibrasyon veya limit yazma işlevi yoktur.
