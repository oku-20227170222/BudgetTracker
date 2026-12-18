# budget_service.py
# Butce takibi ve raporlama: limit belirleme, limit uyarisi, aylik ozet, kategori dagilimi.
import csv
from models import BudgetLimit
from validator import Validator

WARNING_RATIO = 0.80     # limitin %80'ine ulasinca sari uyari


class BudgetService:

    def __init__(self, storage, transactionService):
        self.storage = storage
        self.transactionService = transactionService

    # ---------- limit ----------
    def setLimit(self, userId, category, amountText):
        # Kategori icin aylik limit belirler. Limit zaten varsa gunceller.
        if not Validator.isValidAmount(amountText):
            return False, "Limit sıfırdan büyük bir sayı olmalıdır"
        amount = Validator.parseAmount(amountText)
        for d in self.storage.data["limits"]:
            if d["userId"] == userId and d["category"] == category:
                d["monthlyLimit"] = amount
                self.storage.save()
                return True, "Limit güncellendi"
        limit = BudgetLimit(userId, category, amount)
        self.storage.data["limits"].append(limit.toDict())
        self.storage.save()
        return True, "Limit kaydedildi"

    def getLimits(self, userId):
        result = []
        for d in self.storage.data["limits"]:
            if d["userId"] == userId:
                result.append(BudgetLimit.fromDict(d))
        return result

    def getSpent(self, userId, category, month):
        # Bir kategoride, verilen ayda ("AA.YYYY") yapilan toplam gider
        total = 0
        for t in self.transactionService.filterTransactions(userId, category, month):
            if t.type == "Gider":
                total += t.amount
        return round(total, 2)

    # ---------- limit uyarisi ----------
    def checkWarning(self, userId, category, month):
        # Uyari seviyesini dondurur: (seviye, oran, asim_miktari)
        #   "yok"     -> limit yok ya da harcama limitin %80'inin altinda
        #   "sari"    -> harcama limitin %80'i ile %100'u arasinda
        #   "kirmizi" -> limit asildi (asim miktari da dondurulur)
        for limit in self.getLimits(userId):
            if limit.category == category:
                spent = self.getSpent(userId, category, month)
                ratio = limit.usageRatio(spent)
                if spent > limit.monthlyLimit:
                    return "kirmizi", ratio, round(spent - limit.monthlyLimit, 2)
                if ratio >= WARNING_RATIO:
                    return "sari", ratio, 0
                return "yok", ratio, 0
        return "yok", 0, 0

    def getWarnings(self, userId, month):
        # Verilen aydaki tum sari ve kirmizi uyarilarin listesi
        result = []
        for limit in self.getLimits(userId):
            level, ratio, over = self.checkWarning(userId, limit.category, month)
            if level != "yok":
                result.append((limit.category, level, ratio, over))
        return result

    # ---------- raporlar ----------
    def getMonthlySummary(self, userId, month):
        # Secilen ay icin (toplam gelir, toplam gider, kalan bakiye)
        income = 0
        expense = 0
        for t in self.transactionService.filterTransactions(userId, None, month):
            if t.type == "Gelir":
                income += t.amount
            else:
                expense += t.amount
        income = round(income, 2)
        expense = round(expense, 2)
        return income, expense, round(income - expense, 2)

    def getCategoryDistribution(self, userId, month):
        # Giderlerin kategorilere gore dagilimi: [(kategori, tutar, yuzde), ...]
        totals = {}
        for t in self.transactionService.filterTransactions(userId, None, month):
            if t.type == "Gider":
                totals[t.category] = totals.get(t.category, 0) + t.amount
        grandTotal = sum(totals.values())
        if grandTotal == 0:
            return []
        result = []
        for category, amount in totals.items():
            percent = round(amount / grandTotal * 100, 2)
            result.append([category, round(amount, 2), percent])
        result.sort(key=lambda row: row[1], reverse=True)     # en cok harcanan en ustte
        # Yuvarlama yuzunden toplam %100 olmayabilir; farki en buyuk kategoriye ekle.
        difference = round(100 - sum(row[2] for row in result), 2)
        result[0][2] = round(result[0][2] + difference, 2)
        return result

    # ---------- rapor disa aktarma ----------
    # (Kullanim durumu diyagramindaki "Aylik Raporu Disa Aktar" senaryosu.
    #  UC10 Test 1-3'te bu ozelligin eksik oldugu goruldu ve eklendi.)
    def exportReport(self, userId, month, filePath):
        # Secilen ayin islemlerini ve aylik ozeti CSV dosyasina yazar.
        items = self.transactionService.filterTransactions(userId, None, month)
        if len(items) == 0:
            return False, "Bu ay için işlem yok, rapor oluşturulmadı"
        income, expense, remaining = self.getMonthlySummary(userId, month)
        # utf-8-sig: Excel'de Turkce karakterler dogru gorunsun; ";" Turkce Excel'in ayiracidir
        with open(filePath, "w", encoding="utf-8-sig", newline="") as f:
            writer = csv.writer(f, delimiter=";")
            writer.writerow(["Tarih", "Tür", "Kategori", "Tutar", "Açıklama"])
            for t in items:
                writer.writerow([t.date, t.type, t.category, f"{t.amount:.2f}".replace(".", ","), t.description])
            writer.writerow([])
            writer.writerow(["Toplam Gelir", f"{income:.2f}".replace(".", ",")])
            writer.writerow(["Toplam Gider", f"{expense:.2f}".replace(".", ",")])
            writer.writerow(["Kalan Bakiye", f"{remaining:.2f}".replace(".", ",")])
        return True, "Rapor kaydedildi"
