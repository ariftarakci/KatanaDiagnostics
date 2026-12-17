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
