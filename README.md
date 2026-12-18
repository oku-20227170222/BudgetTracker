# Budget Tracker

Kişisel Bütçe ve Harcama Takip Uygulaması – Yazılım Mühendisliği Dönem Projesi (Grup 13)

## Çalıştırma

1. Bilgisayarda Python 3 kurulu olmalıdır (Tkinter Python ile birlikte gelir, ek kurulum gerekmez).
2. Bu klasörde bir terminal açın.
3. `python main.py` komutunu çalıştırın.

İlk açılışta "Kayıt Ol" bölümünden hesap oluşturun, sonra giriş yapın.
Veriler aynı klasörde oluşan `data.json` dosyasında saklanır.

## Testler

`python tests.py` komutu iş kurallarını test eder (33 test, sınır değer testleri dahil).
`python test_senaryolari.py . sonuc.json` komutu Test Dokümanındaki otomatik test durumlarını (46 test) çalıştırır.

Testler geçici dosyalar kullanır, `data.json` dosyasına dokunmaz.

## Dosyalar

| Dosya | Görevi |
|---|---|
| `main.py` | Programı başlatır, ana pencereyi ve servisleri oluşturur |
| `ui.py` | Ekranlar: LoginScreen, MainScreen, TransactionScreen, BudgetScreen, GoalScreen, ProfileScreen |
| `auth_service.py` | Kayıt olma, giriş, çıkış |
| `transaction_service.py` | İşlem ekleme, düzenleme, silme, listeleme, filtreleme, bakiye |
| `budget_service.py` | Limit, limit uyarısı, aylık özet, kategori dağılımı |
| `goal_service.py` | Tasarruf hedefi, hedefe para ayırma, ilerleme |
| `badge_service.py` | Rozet koşulları ve rozet verme |
| `models.py` | User, Transaction, Category, BudgetLimit, SavingsGoal, Badge sınıfları |
| `storage.py` | JsonStorage: verileri `data.json` dosyasına yazar ve okur |
| `validator.py` | E-posta, tutar ve tarih doğrulama |
| `tests.py` | Temel iş kuralı testleri |
| `test_senaryolari.py` | Test Dokümanındaki test durumları |

## Kullanım notları

- Tutar `450`, `450,50` veya `450.50` şeklinde girilebilir. Sıfır, negatif ve 2'den fazla ondalık basamak kabul edilmez.
- Tarih `GG.AA.YYYY`, ay seçimi `AA.YYYY` biçimindedir.
- Bir kategorideki aylık gider limitin %80'ine ulaşınca sarı, limiti aşınca kırmızı uyarı gösterilir.
- Rozetler Profil sekmesinde listelenir.
