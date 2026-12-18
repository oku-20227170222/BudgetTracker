# tests.py
# Is kurallarinin testleri (arayuz olmadan). Calistirmak icin:  python tests.py
# Testler gecici bir dosya kullanir, gercek data.json dosyasina dokunmaz.
import os
from datetime import date, timedelta

from storage import JsonStorage
from auth_service import AuthService
from transaction_service import TransactionService
from budget_service import BudgetService
from badge_service import BadgeService, BADGE_MONTHLY, BADGE_GOAL, BADGE_STREAK
from goal_service import GoalService

TEST_FILE = "test_data.json"
passed = 0
failed = 0


def check(name, condition):
    # Test sonucunu ekrana yazar
    global passed, failed
    if condition:
        passed += 1
        print("GECTI  -", name)
    else:
        failed += 1
        print("KALDI  -", name)


def newServices():
    # Her test grubu icin temiz bir veri dosyasi ve servisler olusturur
    if os.path.exists(TEST_FILE):
        os.remove(TEST_FILE)
    storage = JsonStorage(TEST_FILE)
    auth = AuthService(storage)
    tr = TransactionService(storage)
    bud = BudgetService(storage, tr)
    badge = BadgeService(storage, tr, bud)
    goal = GoalService(storage, tr, badge)
    return auth, tr, bud, badge, goal


# ---------- 1. Kullanici yonetimi ----------
auth, tr, bud, badge, goal = newServices()
check("Gecerli bilgilerle kayit olunur", auth.register("kaan", "kaan@ornek.com", "sifre1234")[0])
check("Ayni e-posta ile ikinci kayit olunamaz", not auth.register("x", "kaan@ornek.com", "sifre1234")[0])
check("Gecersiz e-posta reddedilir", not auth.register("x", "kaanornek.com", "sifre1234")[0])
check("Hatali sifre ile giris yapilamaz", auth.login("kaan@ornek.com", "yanlis")[0] is None)
user, message = auth.login("kaan@ornek.com", "sifre1234")
check("Dogru bilgilerle giris yapilir", user is not None)
uid = user.id

# ---------- 2. Islem yonetimi ----------
check("Gelir eklenir", tr.addTransaction(uid, "Gelir", "8000", "Burs/Maaş", "01.11.2026")[0])
check("Gider eklenir ve bakiye guncellenir",
      tr.addTransaction(uid, "Gider", "450,50", "Market", "12.11.2026")[0] and tr.getBalance(uid) == 7549.50)
check("Sifir tutar reddedilir", not tr.addTransaction(uid, "Gider", "0", "Market", "12.11.2026")[0])
check("Negatif tutar reddedilir", not tr.addTransaction(uid, "Gider", "-5", "Market", "12.11.2026")[0])
check("3 ondalik basamak reddedilir", not tr.addTransaction(uid, "Gider", "12,345", "Market", "12.11.2026")[0])
check("Gecersiz tarih reddedilir", not tr.addTransaction(uid, "Gider", "10", "Market", "30.02.2026")[0])
check("Liste en yeni tarihten baslar", tr.listTransactions(uid)[0].date == "12.11.2026")
check("Kategoriye gore filtreleme", len(tr.filterTransactions(uid, "Market", None)) == 1)
marketId = tr.filterTransactions(uid, "Market", None)[0].id
tr.editTransaction(marketId, "Gider", "500", "Market", "12.11.2026")
check("Duzenleme bakiyeye yansir", tr.getBalance(uid) == 7500.00)
tr.deleteTransaction(marketId)
check("Silinen islem listeden kalkar ve bakiye yeniden hesaplanir",
      len(tr.listTransactions(uid)) == 1 and tr.getBalance(uid) == 8000.00)

# ---------- 3. Limit uyarisi (SINIR DEGER TESTLERI) ----------
bud.setLimit(uid, "Eğlence", "1000")
tr.addTransaction(uid, "Gider", "799,99", "Eğlence", "05.11.2026")
check("SINIR: 799,99 TL'de uyari yok", bud.checkWarning(uid, "Eğlence", "11.2026")[0] == "yok")
tr.addTransaction(uid, "Gider", "0,01", "Eğlence", "05.11.2026")
check("SINIR: tam %80'de (800,00 TL) sari uyari", bud.checkWarning(uid, "Eğlence", "11.2026")[0] == "sari")
tr.addTransaction(uid, "Gider", "200", "Eğlence", "06.11.2026")
check("SINIR: tam limitte (1000,00 TL) hala sari uyari", bud.checkWarning(uid, "Eğlence", "11.2026")[0] == "sari")
tr.addTransaction(uid, "Gider", "0,01", "Eğlence", "06.11.2026")
level, ratio, over = bud.checkWarning(uid, "Eğlence", "11.2026")
check("SINIR: 1000,01 TL'de kirmizi uyari ve asim 0,01 TL", level == "kirmizi" and over == 0.01)

# ---------- 4. Aylik ozet ve kategori dagilimi ----------
tr.addTransaction(uid, "Gider", "333,33", "Market", "07.11.2026")
tr.addTransaction(uid, "Gider", "333,33", "Ulaşım", "08.11.2026")
income, expense, remaining = bud.getMonthlySummary(uid, "11.2026")
check("Toplam Gelir - Toplam Gider = Kalan Bakiye", round(income - expense, 2) == remaining)
distribution = bud.getCategoryDistribution(uid, "11.2026")
check("Kategori yuzdelerinin toplami %100", round(sum(row[2] for row in distribution), 2) == 100.00)
check("Islem olmayan ayda ozet sifir", bud.getMonthlySummary(uid, "01.2020") == (0, 0, 0))

# ---------- 5. Tasarruf hedefi ve Hedef Avcisi rozeti ----------
goal.createGoal(uid, "Yeni laptop", "2000")
goalId = goal.listGoals(uid)[0].id
goal.addMoneyToGoal(uid, goalId, "500")
check("Ilerleme cubugu oransal guncellenir (500/2000 = %25)", goal.getProgress(goal.listGoals(uid)[0]) == 25)
check("Bakiyeden fazla para ayrilamaz", not goal.addMoneyToGoal(uid, goalId, "999999")[0])
goal.addMoneyToGoal(uid, goalId, "1500")
check("Hedef tamamlaninca 'Tamamlandi' olur", goal.listGoals(uid)[0].isCompleted)
check("'Hedef Avcisi' rozeti verilir", badge.hasBadge(uid, BADGE_GOAL))

# ---------- 6. Disiplinli Butceci rozeti ----------
# Kasim ayinda Eglence limiti asildi -> Aralik'ta giris yapinca rozet verilmemeli
check("Limit asilan ay icin rozet verilmez", not badge.checkMonthlyBadge(uid, date(2026, 12, 3)))
auth2, tr2, bud2, badge2, goal2 = newServices()
bud2.setLimit(1, "Market", "1000")
tr2.addTransaction(1, "Gider", "1000", "Market", "10.10.2026")      # tam limit: asilmis sayilmaz
check("Limit asilmayan ay icin rozet verilir", badge2.checkMonthlyBadge(1, date(2026, 11, 3)))
check("Rozet ikinci kez verilmez", not badge2.checkMonthlyBadge(1, date(2026, 11, 4)))

# ---------- 7. Duzenli Kayitci rozeti (SINIR DEGER: 29 ve 30 gun) ----------
auth3, tr3, bud3, badge3, goal3 = newServices()
start = date(2026, 9, 1)
for i in range(29):
    tr3.addTransaction(1, "Gider", "10", "Market", (start + timedelta(days=i)).strftime("%d.%m.%Y"))
check("SINIR: 29 gunde rozet verilmez", badge3.getStreak(1) == 29 and not badge3.checkStreakBadge(1))
tr3.addTransaction(1, "Gider", "10", "Market", (start + timedelta(days=29)).strftime("%d.%m.%Y"))
check("SINIR: 30. gunde rozet verilir", badge3.checkStreakBadge(1) and badge3.hasBadge(1, BADGE_STREAK))
tr3.addTransaction(1, "Gider", "10", "Market", (start + timedelta(days=31)).strftime("%d.%m.%Y"))
check("Bir gun atlaninca sayac sifirlanir", badge3.getStreak(1) == 1)

# ---------- 8. Veri saklama ----------
storage = JsonStorage(TEST_FILE)       # dosyayi yeniden oku (program kapanip acilmis gibi)
check("Veriler dosyadan geri yuklenir", len(storage.data["transactions"]) == 31)

os.remove(TEST_FILE)
print()
print("Toplam:", passed + failed, " Gecen:", passed, " Kalan:", failed)
