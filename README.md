# Bloomly

**Grow with love.**

Bloomly, Arduino tabanlı akıllı bitki bakım ve otomatik sulama sistemi için geliştirilen Türkçe Flutter uygulamasıdır. Arayüz kolay kullanım, yüksek okunabilirlik ve donanım durumu hakkında şeffaf bilgi vermek üzere tasarlanmıştır.

## Özellikler

- Animasyonlu açılış ekranı ve özel çizilmiş bitki karakteri
- Sıcaklık, hava nemi, ışık ve su deposu için responsive sensör kartları
- Animasyonlu su deposu göstergesi
- Birden fazla bitki profili; fotoğraf, tür, bakım notu ve hedef değerler
- Tek fiziksel istasyonun ölçtüğü bitkiyi seçebilme
- Günlük/haftalık demo grafikler, minimum, maksimum ve ortalama değerler
- Bakım önerileri ve donanım bekleyen kontroller için güvenli pasif durumlar
- Okundu/okunmadı durumlu bildirim merkezi
- Açık/koyu tema, bildirim tercihleri ve yerel kayıt
- Bluetooth ve Wi-Fi entegrasyonu için hazır cihaz bağlantı ekranı
- Android ve web desteği

## Demo ve donanım durumu

Uygulamadaki sensör değerleri şu anda `DemoDataService` tarafından üretilir ve arayüzde açıkça **demo veri** olarak etiketlenir. Aşağıdaki özellikler ilgili donanım ve haberleşme katmanı eklenene kadar pasiftir:

- Toprak nemi ölçümü
- Su pompası ve manuel/otomatik sulama
- Uzaktan fan kontrolü ve otomatik havalandırma
- Tatil modu
- Bluetooth/Wi-Fi cihaz bağlantısı

Mevcut Arduino kodunda değişiklik yapılmamıştır.

## Proje yapısı

```text
lib/
├── models/       # SensorData, Plant, Measurement ve bildirim modelleri
├── providers/    # Uygulama durumu ve kullanıcı işlemleri
├── screens/      # Ana ekranlar ve detay akışları
├── services/     # Demo veri ve yerel kayıt servisleri
├── theme/        # Bloomly renkleri ve Material 3 temaları
├── utils/        # Gelecekteki ortak yardımcılar için ayrılmış alan
└── widgets/      # Sensör kartı, karakter, grafik ve ortak bileşenler
```

Bitki profilleri, fotoğrafları ve uygulama tercihleri `shared_preferences` ile cihazda saklanır. Donanım entegrasyonunda `DemoDataService` yerine aynı model tiplerini kullanan gerçek bir bağlantı servisi eklenebilir.

## Çalıştırma

```bash
flutter pub get
flutter run -d chrome
# veya
flutter run -d android
```

## Kalite kontrolleri

```bash
dart format .
flutter analyze
flutter test
flutter build web
```
