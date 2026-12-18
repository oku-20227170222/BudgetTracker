# badge_service.py
# Oyunlastirma: rozet kosullarini kontrol eder ve rozetleri verir.
from datetime import date, datetime, timedelta
from models import Badge

BADGE_MONTHLY = "Disiplinli Bütçeci"    # bir ayi hicbir limiti asmadan bitirme
BADGE_GOAL = "Hedef Avcısı"             # ilk tasarruf hedefini tamamlama
BADGE_STREAK = "Düzenli Kayıtçı"        # 30 gun ust uste islem girme
STREAK_DAYS = 30

# Profilde gosterilecek rozetler ve kosullari
ALL_BADGES = [
    (BADGE_MONTHLY, "Bir ayı hiçbir limiti aşmadan bitir"),
    (BADGE_GOAL, "İlk tasarruf hedefini tamamla"),
    (BADGE_STREAK, "30 gün üst üste işlem gir"),
]


class BadgeService:

    def __init__(self, storage, transactionService, budgetService):
        self.storage = storage
        self.transactionService = transactionService
        self.budgetService = budgetService

    # ---------- yardimci metotlar ----------
    def getBadges(self, userId):
        result = []
        for d in self.storage.data["badges"]:
            if d["userId"] == userId:
                result.append(Badge.fromDict(d))
        return result

    def hasBadge(self, userId, name):
        for b in self.getBadges(userId):
            if b.name == name:
                return True
        return False

    def _give(self, userId, name):
        # Rozet daha once verilmediyse verir. Yeni verildiyse True dondurur.
        if self.hasBadge(userId, name):
            return False
        badge = Badge(userId, name, date.today().strftime("%d.%m.%Y"))
        self.storage.data["badges"].append(badge.toDict())
        self.storage.save()
        return True

    # ---------- rozet kontrolleri ----------
    def checkMonthlyBadge(self, userId, today=None):
        # Kullanici giris yaptiginda cagrilir. Biten onceki ay kontrol edilir:
        # o ayda islem girilmisse ve hicbir kategori limiti asilmamissa rozet verilir.
        if today is None:
            today = date.today()
        lastDayOfPrevMonth = today.replace(day=1) - timedelta(days=1)
        month = lastDayOfPrevMonth.strftime("%m.%Y")          # ornek: "10.2026"
        if len(self.transactionService.filterTransactions(userId, None, month)) == 0:
            return False                                       # o ay hic kullanilmamis
        for limit in self.budgetService.getLimits(userId):
            level, ratio, over = self.budgetService.checkWarning(userId, limit.category, month)
            if level == "kirmizi":
                return False                                   # bir limit asilmis
        return self._give(userId, BADGE_MONTHLY)

    def checkGoalBadge(self, userId):
        # Ilk hedef tamamlandiginda rozet verilir (sonraki hedeflerde tekrar verilmez).
        return self._give(userId, BADGE_GOAL)

    def getStreak(self, userId):
        # Ust uste islem girilen gun sayisi (en son islem tarihinden geriye dogru sayilir).
        days = set()
        for t in self.transactionService.listTransactions(userId):
            days.add(datetime.strptime(t.date, "%d.%m.%Y").date())
        if len(days) == 0:
            return 0
        current = max(days)
        streak = 0
        while current in days:          # bir gun atlandiysa dongu biter (sayac sifirlanir)
            streak += 1
            current = current - timedelta(days=1)
        return streak

    def checkStreakBadge(self, userId):
        # 30 gun ust uste islem girildiyse rozet verilir.
        if self.getStreak(userId) >= STREAK_DAYS:
            return self._give(userId, BADGE_STREAK)
        return False
