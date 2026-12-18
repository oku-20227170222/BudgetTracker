# test_senaryolari.py
# Budget Tracker - Test Durumu Tanimlari
# Calistirmak icin:  python test_senaryolari.py <kod_klasoru> <sonuc.json>
# Ornek (proje klasorunde):  python test_senaryolari.py . sonuc.json
# Her test kendi gecici veri dosyasini kullanir, gercek data.json dosyasina dokunmaz.
import sys, os, json, tempfile, shutil, csv, traceback
from datetime import date, timedelta

sys.path.insert(0, os.path.abspath(sys.argv[1]))
OUT = sys.argv[2]

from storage import JsonStorage
from auth_service import AuthService
from transaction_service import TransactionService
from budget_service import BudgetService
from badge_service import BadgeService, BADGE_GOAL, BADGE_STREAK
from goal_service import GoalService

TMP = tempfile.mkdtemp()


class Ortam:
    """Her test icin bos bir veri dosyasi ve servisler olusturur."""
    sayac = 0

    def __init__(self):
        Ortam.sayac += 1
        self.yol = os.path.join(TMP, f"data_{Ortam.sayac}.json")
        self.st = JsonStorage(self.yol)
        self.auth = AuthService(self.st)
        self.tr = TransactionService(self.st)
        self.bud = BudgetService(self.st, self.tr)
        self.badge = BadgeService(self.st, self.tr, self.bud)
        self.goal = GoalService(self.st, self.tr, self.badge)

    def kullanici(self, ad="kaan", eposta="kaan@ornek.com", sifre="sifre1234"):
        self.auth.register(ad, eposta, sifre)
        return self.auth.login(eposta, sifre)[0].id


def tl(x):
    return f"{x:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".") + " TL"


TESTLER = []


def test(uc, aciklama, girdi, beklenen):
    # Test fonksiyonunu listeye ekler. Fonksiyon (gercek_sonuc, gecti_mi) dondurur.
    def ekle(fonk):
        TESTLER.append(dict(uc=uc, desc=aciklama, inp=girdi, exp=beklenen, fn=fonk))
        return fonk
    return ekle


# ===================== UC1 - Kayit Ol / Giris Yap / Cikis Yap =====================
@test("UC1", "Geçerli bilgilerle kayıt olma", "kaan / kaan@ornek.com / sifre1234", "Kayıt tamamlanır, “Kayıt başarılı” mesajı")
def t():
    o = Ortam(); ok, m = o.auth.register("kaan", "kaan@ornek.com", "sifre1234")
    return m, ok

@test("UC1", "Aynı e-posta ile ikinci kez kayıt", "KAAN@ornek.com (büyük harfle)", "Kayıt yapılmaz, “Bu e-posta zaten kayıtlı”")
def t():
    o = Ortam(); o.auth.register("kaan", "kaan@ornek.com", "sifre1234")
    ok, m = o.auth.register("kaan2", "KAAN@ornek.com", "sifre1234")
    return m, not ok

@test("UC1", "7 karakterli şifre ile kayıt (sınır değer)", "Şifre: abc1234", "Kayıt yapılmaz, şifre uzunluğu hatası")
def t():
    o = Ortam(); ok, m = o.auth.register("kaan", "kaan@ornek.com", "abc1234")
    return m, not ok

@test("UC1", "Sadece boşluktan oluşan şifre ile kayıt", "Şifre: 8 adet boşluk", "Kayıt yapılmaz, boş alan mesajı")
def t():
    o = Ortam(); ok, m = o.auth.register("kaan", "kaan@ornek.com", "        ")
    return (m if not ok else f"Kayıt yapıldı (“{m}”)"), not ok

@test("UC1", "Doğru bilgilerle giriş", "kaan@ornek.com / sifre1234", "Giriş yapılır")
def t():
    o = Ortam(); o.auth.register("kaan", "kaan@ornek.com", "sifre1234")
    u, m = o.auth.login("kaan@ornek.com", "sifre1234")
    return (f"Giriş yapıldı, kullanıcı: {u.username}" if u else m), u is not None

@test("UC1", "Yanlış şifre ile giriş", "kaan@ornek.com / yanlis123", "Giriş yapılmaz, “E-posta veya şifre hatalı”")
def t():
    o = Ortam(); o.auth.register("kaan", "kaan@ornek.com", "sifre1234")
    u, m = o.auth.login("kaan@ornek.com", "yanlis123")
    return m, u is None

@test("UC1", "Çıkış yapıp tekrar giriş yapma", "Gelir ekle, çıkış yap, tekrar giriş yap", "Veriler kaybolmaz")
def t():
    o = Ortam(); uid = o.kullanici(); o.tr.addTransaction(uid, "Gelir", "8000", "Burs/Maaş", "01.11.2026")
    o.auth.logout()
    st2 = JsonStorage(o.yol); u, m = AuthService(st2).login("kaan@ornek.com", "sifre1234")
    n = len(TransactionService(st2).listTransactions(u.id))
    return f"Tekrar girişte {n} işlem var", n == 1

# ===================== UC2 - Gelir ve Gider Islemi Ekle / Duzenle / Sil =====================
@test("UC2", "Gelir ve virgüllü gider ekleme", "Gelir 8000, gider 450,50 (Market)", "Bakiye 7.549,50 TL olur")
def t():
    o = Ortam(); uid = o.kullanici(); o.tr.addTransaction(uid, "Gelir", "8000", "Burs/Maaş", "01.11.2026")
    ok, m = o.tr.addTransaction(uid, "Gider", "450,50", "Market", "12.11.2026")
    return f"{m}, bakiye {tl(o.tr.getBalance(uid))}", o.tr.getBalance(uid) == 7549.50

@test("UC2", "Sıfır tutarlı işlem", "Tutar: 0", "İşlem eklenmez, tutar hata mesajı")
def t():
    o = Ortam(); uid = o.kullanici(); ok, m = o.tr.addTransaction(uid, "Gider", "0", "Market", "12.11.2026")
    return m, not ok

@test("UC2", "Üç ondalık basamaklı tutar (sınır değer)", "Tutar: 12,345", "İşlem eklenmez")
def t():
    o = Ortam(); uid = o.kullanici(); ok, m = o.tr.addTransaction(uid, "Gider", "12,345", "Market", "12.11.2026")
    return m, not ok

@test("UC2", "Binlik ayraçlı tutar", "Tutar: 1.000", "1.000,00 TL olarak kaydedilir")
def t():
    o = Ortam(); uid = o.kullanici(); ok, m = o.tr.addTransaction(uid, "Gelir", "1.000", "Burs/Maaş", "12.11.2026")
    if not ok:
        return m, False
    a = o.tr.listTransactions(uid)[0].amount
    return f"{tl(a)} olarak kaydedildi", a == 1000

@test("UC2", "Geçersiz tarih", "Tarih: 30.02.2026", "İşlem eklenmez, tarih hata mesajı")
def t():
    o = Ortam(); uid = o.kullanici(); ok, m = o.tr.addTransaction(uid, "Gider", "10", "Market", "30.02.2026")
    return m, not ok

@test("UC2", "İşlem düzenleme", "450 TL’lik gider 500 TL yapılır", "Bakiye 7.500,00 TL olur")
def t():
    o = Ortam(); uid = o.kullanici(); o.tr.addTransaction(uid, "Gelir", "8000", "Burs/Maaş", "01.11.2026")
    o.tr.addTransaction(uid, "Gider", "450", "Market", "12.11.2026")
    tid = o.tr.filterTransactions(uid, "Market", None)[0].id
    ok, m = o.tr.editTransaction(tid, "Gider", "500", "Market", "12.11.2026")
    return f"{m}, bakiye {tl(o.tr.getBalance(uid))}", o.tr.getBalance(uid) == 7500

@test("UC2", "İşlem silme", "450 TL’lik gider silinir", "Listeden kalkar, bakiye 8.000,00 TL olur")
def t():
    o = Ortam(); uid = o.kullanici(); o.tr.addTransaction(uid, "Gelir", "8000", "Burs/Maaş", "01.11.2026")
    o.tr.addTransaction(uid, "Gider", "450", "Market", "12.11.2026")
    tid = o.tr.filterTransactions(uid, "Market", None)[0].id
    ok, m = o.tr.deleteTransaction(tid)
    return f"{m}, bakiye {tl(o.tr.getBalance(uid))}", ok and o.tr.getBalance(uid) == 8000

# ===================== UC3 - Islemleri Listele ve Filtrele =====================
def ornek_veri(o):
    uid = o.kullanici()
    o.tr.addTransaction(uid, "Gelir", "8000", "Burs/Maaş", "01.11.2026")
    o.tr.addTransaction(uid, "Gider", "450", "Market", "12.11.2026")
    o.tr.addTransaction(uid, "Gider", "120", "Ulaşım", "10.11.2026")
    o.tr.addTransaction(uid, "Gider", "300", "Market", "15.10.2026")
    return uid

@test("UC3", "İşlemlerin tarih sırası", "Farklı tarihli 4 işlem", "En yeni işlem en üstte")
def t():
    o = Ortam(); uid = ornek_veri(o); ds = [x.date for x in o.tr.listTransactions(uid)]
    return "Sıra: " + ", ".join(ds), ds == ["12.11.2026", "10.11.2026", "01.11.2026", "15.10.2026"]

@test("UC3", "Kategoriye göre filtreleme", "Kategori: Market", "Sadece 2 Market işlemi listelenir")
def t():
    o = Ortam(); uid = ornek_veri(o); r = o.tr.filterTransactions(uid, "Market", None)
    return f"{len(r)} işlem listelendi", len(r) == 2

@test("UC3", "Aya göre filtreleme", "Ay: 11.2026", "Sadece Kasım işlemleri (3 adet) listelenir")
def t():
    o = Ortam(); uid = ornek_veri(o); r = o.tr.filterTransactions(uid, None, "11.2026")
    return f"{len(r)} işlem listelendi", len(r) == 3

@test("UC3", "Başka kullanıcının işlemleri", "İki kullanıcı, her birinin 1 işlemi var", "Herkes sadece kendi işlemini görür")
def t():
    o = Ortam(); a = o.kullanici("kaan", "kaan@ornek.com"); b = o.kullanici("bilal", "bilal@ornek.com")
    o.tr.addTransaction(a, "Gelir", "100", "Diğer", "01.11.2026"); o.tr.addTransaction(b, "Gelir", "200", "Diğer", "01.11.2026")
    la = o.tr.listTransactions(a); lb = o.tr.listTransactions(b)
    return f"kaan {len(la)} işlem, bilal {len(lb)} işlem görüyor", len(la) == 1 and len(lb) == 1

# ===================== UC4 - Ozel Kategori ve Aylik Limit Belirle =====================
@test("UC4", "Özel kategori ekleme", "Kategori: Kira", "Kategori listede görünür")
def t():
    o = Ortam(); uid = o.kullanici(); ok, m = o.tr.addCategory(uid, "Kira")
    return m, "Kira" in [c.name for c in o.tr.getCategories(uid)]

@test("UC4", "Var olan kategoriyi tekrar ekleme", "Kategori: market (küçük harfle)", "Eklenmez, “Bu kategori zaten var”")
def t():
    o = Ortam(); uid = o.kullanici(); ok, m = o.tr.addCategory(uid, "market")
    return m, not ok

@test("UC4", "Aylık limit belirleme", "Eğlence: 1000", "Limit kaydedilir")
def t():
    o = Ortam(); uid = o.kullanici(); ok, m = o.bud.setLimit(uid, "Eğlence", "1000")
    return m, ok and o.bud.getLimits(uid)[0].monthlyLimit == 1000

@test("UC4", "Sıfır limit girme", "Eğlence: 0", "Limit kaydedilmez")
def t():
    o = Ortam(); uid = o.kullanici(); ok, m = o.bud.setLimit(uid, "Eğlence", "0")
    return m, not ok

# ===================== UC5 - Limit %80 Sari / %100 Kirmizi Uyari =====================
ADI = {"yok": "uyarı yok", "sari": "sarı uyarı", "kirmizi": "kırmızı uyarı"}

def limit_testi(harcama):
    o = Ortam(); uid = o.kullanici(); o.bud.setLimit(uid, "Eğlence", "1000")
    o.tr.addTransaction(uid, "Gider", harcama, "Eğlence", "05.11.2026")
    return o.bud.checkWarning(uid, "Eğlence", "11.2026")

@test("UC5", "Limitin %80’inin hemen altı (sınır değer)", "Limit 1000, harcama 799,99", "Uyarı verilmez")
def t():
    lv, r, a = limit_testi("799,99"); return ADI[lv], lv == "yok"

@test("UC5", "Limitin tam %80’i (sınır değer)", "Limit 1000, harcama 800", "Sarı uyarı")
def t():
    lv, r, a = limit_testi("800"); return ADI[lv], lv == "sari"

@test("UC5", "Limitin 1 kuruş üstü (sınır değer)", "Limit 1000, harcama 1000,01", "Kırmızı uyarı, aşım 0,01 TL")
def t():
    lv, r, a = limit_testi("1000,01"); return f"{ADI[lv]}, aşım {tl(a)}", lv == "kirmizi" and a == 0.01

@test("UC5", "Limiti olmayan kategori", "Market’e limit yok, harcama 5000", "Uyarı verilmez")
def t():
    o = Ortam(); uid = o.kullanici(); o.tr.addTransaction(uid, "Gider", "5000", "Market", "05.11.2026")
    lv = o.bud.checkWarning(uid, "Market", "11.2026")[0]; return ADI[lv], lv == "yok"

# ===================== UC6 - Aylik Ozet ve Kategori Dagilimi =====================
@test("UC6", "Aylık özet", "Kasım: gelir 8000, gider 570", "Kalan bakiye 7.430,00 TL")
def t():
    o = Ortam(); uid = ornek_veri(o); g, d, k = o.bud.getMonthlySummary(uid, "11.2026")
    return f"Gelir {tl(g)}, gider {tl(d)}, kalan {tl(k)}", k == 7430

@test("UC6", "Gideri gelirinden fazla olan ay", "Ekim: gelir 0, gider 300", "Kalan bakiye -300,00 TL")
def t():
    o = Ortam(); uid = ornek_veri(o); k = o.bud.getMonthlySummary(uid, "10.2026")[2]
    return f"Kalan {tl(k)}", k == -300

@test("UC6", "İşlem olmayan ay", "Ay: 01.2020", "Gelir, gider ve kalan 0,00 TL")
def t():
    o = Ortam(); uid = ornek_veri(o); r = o.bud.getMonthlySummary(uid, "01.2020")
    return ", ".join(tl(x) for x in r), r == (0, 0, 0)

@test("UC6", "Kategori yüzdelerinin toplamı", "3 kategoride 333,33’er TL gider", "Toplam %100")
def t():
    o = Ortam(); uid = o.kullanici()
    for k in ("Market", "Ulaşım", "Fatura"):
        o.tr.addTransaction(uid, "Gider", "333,33", k, "07.11.2026")
    s = round(sum(x[2] for x in o.bud.getCategoryDistribution(uid, "11.2026")), 2)
    return f"Toplam %{s}", s == 100

# ===================== UC7 - Tasarruf Hedefi Olustur ve Para Ayir =====================
def hedef_ortami(hedef="25000"):
    o = Ortam(); uid = o.kullanici(); o.tr.addTransaction(uid, "Gelir", "30000", "Burs/Maaş", "01.11.2026")
    o.goal.createGoal(uid, "Yeni laptop", hedef)
    return o, uid, o.goal.listGoals(uid)[0].id

@test("UC7", "Tasarruf hedefi oluşturma", "Yeni laptop, 25000 TL", "Hedef oluşur, birikmiş 0,00 TL")
def t():
    o = Ortam(); uid = o.kullanici(); ok, m = o.goal.createGoal(uid, "Yeni laptop", "25000")
    return f"{m}, birikmiş {tl(o.goal.listGoals(uid)[0].savedAmount)}", ok

@test("UC7", "Hedefe para ayırma", "25000 TL’lik hedefe 6250 TL", "İlerleme %25 olur")
def t():
    o, uid, gid = hedef_ortami(); ok, m = o.goal.addMoneyToGoal(uid, gid, "6250")
    p = o.goal.getProgress(o.goal.listGoals(uid)[0]); return f"{m}, ilerleme %{p}", p == 25

@test("UC7", "Bakiyeden fazla para ayırma", "Bakiye 30000, ayrılan 40000", "Ayrılmaz, “Yetersiz bakiye”")
def t():
    o, uid, gid = hedef_ortami("50000"); ok, m = o.goal.addMoneyToGoal(uid, gid, "40000")
    return m, not ok

@test("UC7", "Hedefin kalan tutarından fazla para ayırma", "Hedef 2000, birikmiş 1500, ayrılan 1000", "Ayrılmaz, en fazla 500 TL ayrılabilir")
def t():
    o, uid, gid = hedef_ortami("2000"); o.goal.addMoneyToGoal(uid, gid, "1500")
    ok, m = o.goal.addMoneyToGoal(uid, gid, "1000"); g = o.goal.listGoals(uid)[0]
    if ok:
        return f"Para ayrıldı, birikmiş {tl(g.savedAmount)} / hedef {tl(g.targetAmount)}", False
    return m, True

# ===================== UC8 - Rozet Kosullarini Kontrol Et =====================
@test("UC8", "İlk hedef tamamlanınca rozet", "2000 TL’lik hedefe 2000 TL ayrılır", "“Hedef Avcısı” rozeti verilir")
def t():
    o, uid, gid = hedef_ortami("2000"); ok, m = o.goal.addMoneyToGoal(uid, gid, "2000")
    return m, o.badge.hasBadge(uid, BADGE_GOAL)

@test("UC8", "Limit aşılmayan ay", "Ekim: limit 1000, harcama 1000 (tam eşit)", "“Disiplinli Bütçeci” rozeti verilir")
def t():
    o = Ortam(); uid = o.kullanici(); o.bud.setLimit(uid, "Market", "1000")
    o.tr.addTransaction(uid, "Gider", "1000", "Market", "10.10.2026")
    r = o.badge.checkMonthlyBadge(uid, date(2026, 11, 3)); return "Rozet verildi" if r else "Rozet verilmedi", r

@test("UC8", "Limit aşılan ay", "Ekim: limit 1000, harcama 1000,01", "Rozet verilmez")
def t():
    o = Ortam(); uid = o.kullanici(); o.bud.setLimit(uid, "Market", "1000")
    o.tr.addTransaction(uid, "Gider", "1000,01", "Market", "10.10.2026")
    r = o.badge.checkMonthlyBadge(uid, date(2026, 11, 3)); return "Rozet verildi" if r else "Rozet verilmedi", not r

def gun_testi(gun):
    o = Ortam(); uid = o.kullanici(); bas = date(2026, 9, 1)
    for i in range(gun):
        o.tr.addTransaction(uid, "Gider", "10", "Market", (bas + timedelta(days=i)).strftime("%d.%m.%Y"))
    return o.badge.checkStreakBadge(uid)

@test("UC8", "29 gün üst üste işlem (sınır değer)", "29 gün her gün 1 işlem", "“Düzenli Kayıtçı” rozeti verilmez")
def t():
    r = gun_testi(29); return "Rozet verildi" if r else "Rozet verilmedi", not r

@test("UC8", "30 gün üst üste işlem (sınır değer)", "30 gün her gün 1 işlem", "“Düzenli Kayıtçı” rozeti verilir")
def t():
    r = gun_testi(30); return "Rozet verildi" if r else "Rozet verilmedi", r

# ===================== UC9 - Kazanilan Rozetleri Goruntule =====================
@test("UC9", "Hiç rozet yokken rozet listesi", "Yeni kullanıcı", "Kazanılan rozet listesi boş")
def t():
    o = Ortam(); uid = o.kullanici(); n = len(o.badge.getBadges(uid))
    return f"{n} rozet", n == 0

@test("UC9", "Kazanılan rozetin listelenmesi", "Hedef tamamlanır", "Rozet adı ve bugünün tarihiyle listelenir")
def t():
    o, uid, gid = hedef_ortami("2000"); o.goal.addMoneyToGoal(uid, gid, "2000")
    b = o.badge.getBadges(uid)
    return (f"{b[0].name} – {b[0].earnedDate}" if b else "Rozet yok"), len(b) == 1 and b[0].earnedDate == date.today().strftime("%d.%m.%Y")

# ===================== UC10 - Aylik Raporu Disa Aktar =====================
@test("UC10", "Aylık raporu CSV olarak kaydetme", "Ay: 11.2026", "Dosya oluşur, işlemler ve aylık özet yazılır")
def t():
    o = Ortam(); uid = ornek_veri(o)
    if not hasattr(o.bud, "exportReport"):
        return "Uygulamada rapor dışa aktarma özelliği yok", False
    p = os.path.join(TMP, "rapor1.csv"); ok, m = o.bud.exportReport(uid, "11.2026", p)
    satirlar = list(csv.reader(open(p, encoding="utf-8-sig"), delimiter=";")) if ok else []
    islem = [s for s in satirlar if s and s[0][:2].isdigit()]
    return f"{m}, dosyada {len(islem)} işlem satırı", len(islem) == 3

@test("UC10", "Türkçe karakterli rapor", "Kategori: Ulaşım, açıklama: Öğle yemeği", "Karakterler dosyada bozulmaz")
def t():
    o = Ortam(); uid = o.kullanici(); o.tr.addTransaction(uid, "Gider", "120", "Ulaşım", "10.11.2026", "Öğle yemeği")
    if not hasattr(o.bud, "exportReport"):
        return "Uygulamada rapor dışa aktarma özelliği yok", False
    p = os.path.join(TMP, "rapor2.csv"); o.bud.exportReport(uid, "11.2026", p)
    yazi = open(p, encoding="utf-8-sig").read()
    return ("Karakterler doğru" if "Ulaşım" in yazi and "Öğle" in yazi else "Karakterler bozuk"), "Öğle" in yazi

@test("UC10", "İşlem olmayan ay için rapor", "Ay: 01.2020", "Dosya oluşturulmaz, kullanıcıya bilgi verilir")
def t():
    o = Ortam(); uid = ornek_veri(o)
    if not hasattr(o.bud, "exportReport"):
        return "Uygulamada rapor dışa aktarma özelliği yok", False
    p = os.path.join(TMP, "rapor3.csv"); ok, m = o.bud.exportReport(uid, "01.2020", p)
    return m, not ok and not os.path.exists(p)

# ===================== NFR - Veri Saklama ve Hata Toleransi =====================
@test("NFR", "Verilerin dosyada saklanması", "Kullanıcı, 4 işlem, limit ve hedef kaydedilir; dosya yeniden okunur", "Tüm veriler aynen yüklenir")
def t():
    o = Ortam(); uid = ornek_veri(o); o.bud.setLimit(uid, "Market", "1000"); o.goal.createGoal(uid, "Tatil", "3000")
    d = JsonStorage(o.yol).data
    return f"{len(d['users'])} kullanıcı, {len(d['transactions'])} işlem, {len(d['limits'])} limit, {len(d['goals'])} hedef", len(d["transactions"]) == 4

@test("NFR", "Bozuk veri dosyası ile açılış", "data.json içeriği bozuk", "Program çökmez, kullanıcıya uyarı verilir")
def t():
    k = tempfile.mkdtemp(); p = os.path.join(k, "data.json")
    open(p, "w", encoding="utf-8").write("{bozuk")
    st = JsonStorage(p)
    return f"Program açıldı, uyarı: “{getattr(st, 'loadError', '')}”", bool(getattr(st, "loadError", ""))

# ----------------------------------------------------------------------------------------
# Testler calistirilir. Numaralar her kullanim senaryosunda 1'den baslar (ornek: UC2-4).
sayilar = {}
sonuclar = []
for c in TESTLER:
    sayilar[c["uc"]] = sayilar.get(c["uc"], 0) + 1
    c["local"] = sayilar[c["uc"]]
    try:
        gercek, gecti = c["fn"]()
    except Exception as hata:
        satir = traceback.extract_tb(hata.__traceback__)[-1]
        gercek, gecti = f"Program hata verdi: {type(hata).__name__} ({os.path.basename(satir.filename)}, satır {satir.lineno})", False
    sonuclar.append(dict(uc=c["uc"], local=c["local"], desc=c["desc"], inp=c["inp"], exp=c["exp"],
                         actual=gercek, ok=bool(gecti)))
    print(f"{c['uc']}-{c['local']:<4} {'GEÇTİ' if gecti else 'GEÇMEDİ'}  {c['desc']}  ->  {gercek}")

json.dump(sonuclar, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
shutil.rmtree(TMP, ignore_errors=True)
print(f"\nToplam {len(sonuclar)}, geçen {sum(s['ok'] for s in sonuclar)}, geçmeyen {sum(not s['ok'] for s in sonuclar)}")
