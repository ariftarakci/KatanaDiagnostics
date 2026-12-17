# Katana V02 • R-02

Depo kökünde `python V02/Katana_V02.py` çalıştırın. Python 3.11 ve Tkinter yeterlidir.
Wi-Fi kapalıyken yalnızca R-02 Ethernet A bağlantısıyla kullanın. Bilgisayar 192.168.1.100, kontrol kartı 192.168.1.9, Katana ID 24. Diğer kontrol istemcilerini kapatın.

Açılışta bağlantı kurulmaz. **Bir kez oku** TCP 5566 üzerinden sırayla yankı, toplu durum ve toplu konum sorgularını gönderir. Tekrar deneme yoktur. Beklenmeyen başlık, CRC hatası veya eksik yanıt durumunda okuma durur. Başarı, protokol yanıtlarının biçimini doğrular. İki sorgu aynı anda örneklenmez.

Ham enkoder değerleri açı değildir. Yanıtlar eski olabilir. Özellikle eksen 1 için kayıtlı heartbeat hatası varken sıfır konum veya durum kodu güvenilirlik göstermez. Motor etkinleştirme, hata temizleme, hareket ve kalibrasyon işlevi yoktur. Fiziksel hareket için eksen arızasının giderilmesi ve güvenlik sistemlerinin yetkin kişilerce doğrulanması gerekir.

KNI 4.3.0 kaynak referansları
- [recvECH, recvGMS, recvMPS](https://github.com/uos/katana_driver/blob/kinetic/kni/KNI_4.3.0/src/Base/kmlBase.cpp)
- [Çerçeve ve uzunluklar](https://github.com/uos/katana_driver/blob/kinetic/kni/KNI_4.3.0/src/Base/cplSerial.cpp)
- [CRC](https://github.com/uos/katana_driver/blob/kinetic/kni/KNI_4.3.0/src/Base/CRC.cpp)

Çevrimdışı testler için depo kökünde `python -m unittest -v` kullanın. Gerçek V2.2.0 kartı üzerinde doğrulama bekleniyor.

## V02.1

Geçerli C0 50 00 yanıtı alındığında aynı bağlantıda bir kez KNI hata ayrıntısı sorgulanır. C1 yanıtının 57 baytı ve CRC değeri doğrulanır. Son komut, işaretli hata kodu, cihaz numarası ve kartın açıklaması gösterilir. Ayrıntı okunamasa bile sonraki sorgulara geçilmez. Örnek C0 gerçek kayıttan, testteki C1 ise sentetik veriden gelir.
