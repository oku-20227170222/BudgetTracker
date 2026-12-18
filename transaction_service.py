# transaction_service.py
# Islem (gelir/gider) yonetimi: ekleme, duzenleme, silme, listeleme, filtreleme.
from datetime import datetime
from models import Transaction, Category
from validator import Validator

# Uygulamayla birlikte gelen hazir kategoriler
DEFAULT_CATEGORIES = ["Market", "Ulaşım", "Fatura", "Eğlence", "Eğitim", "Burs/Maaş", "Diğer"]


class TransactionService:

    def __init__(self, storage):
        self.storage = storage

    # ---------- yardimci metotlar ----------
    def _check(self, type, amountText, category, dateText):
        # Girisleri dogrular. Hata varsa hata mesajini, yoksa None dondurur.
        if type not in ("Gelir", "Gider"):
            return "İşlem türü seçiniz"
        if not Validator.isValidAmount(amountText):
            return "Tutar sıfırdan büyük ve en fazla 2 ondalık basamaklı bir sayı olmalıdır"
        if category.strip() == "":
            return "Kategori seçiniz"
        if not Validator.isValidDate(dateText):
            return "Tarih GG.AA.YYYY biçiminde geçerli bir tarih olmalıdır"
        return None

    def _sortKey(self, t):
        # Listeyi tarihe gore siralamak icin: once tarih, sonra id
        return (datetime.strptime(t.date, "%d.%m.%Y"), t.id)

    # ---------- islem ekleme / duzenleme / silme ----------
    def addTransaction(self, userId, type, amountText, category, dateText, description=""):
        error = self._check(type, amountText, category, dateText)
        if error:
            return False, error
        t = Transaction(self.storage.nextId("transactions"), userId, type,
                        Validator.parseAmount(amountText), category.strip(),
                        dateText.strip(), description.strip())
        self.storage.data["transactions"].append(t.toDict())
        self.storage.save()
        return True, "İşlem eklendi"

    def editTransaction(self, transactionId, type, amountText, category, dateText, description=""):
        error = self._check(type, amountText, category, dateText)
        if error:
            return False, error          # hata varsa islem eski haliyle kalir
        for d in self.storage.data["transactions"]:
            if d["id"] == transactionId:
                d["type"] = type
                d["amount"] = Validator.parseAmount(amountText)
                d["category"] = category.strip()
                d["date"] = dateText.strip()
                d["description"] = description.strip()
                self.storage.save()
                return True, "İşlem güncellendi"
        return False, "İşlem bulunamadı"

    def deleteTransaction(self, transactionId):
        items = self.storage.data["transactions"]
        for d in items:
            if d["id"] == transactionId:
                items.remove(d)
                self.storage.save()
                return True, "İşlem silindi"
        return False, "İşlem bulunamadı"

    # ---------- listeleme / filtreleme ----------
    def listTransactions(self, userId):
        # Kullanicinin tum islemleri, en yeni tarih en ustte
        result = []
        for d in self.storage.data["transactions"]:
            if d["userId"] == userId:
                result.append(Transaction.fromDict(d))
        result.sort(key=self._sortKey, reverse=True)
        return result

    def filterTransactions(self, userId, category=None, month=None):
        # category: kategori adi, month: "AA.YYYY". None verilirse o filtre uygulanmaz.
        result = []
        for t in self.listTransactions(userId):
            if category and t.category != category:
                continue
            if month and t.date[3:] != month:      # "12.11.2026"[3:] -> "11.2026"
                continue
            result.append(t)
        return result

    # ---------- bakiye ----------
    def getBalance(self, userId):
        # Guncel bakiye = tum gelirler - tum giderler
        balance = 0
        for t in self.listTransactions(userId):
            if t.type == "Gelir":
                balance += t.amount
            else:
                balance -= t.amount
        return round(balance, 2)

    # ---------- kategoriler ----------
    def getCategories(self, userId):
        # Hazir kategoriler + kullanicinin ekledigi ozel kategoriler
        result = [Category(name) for name in DEFAULT_CATEGORIES]
        for d in self.storage.data["categories"]:
            if d["userId"] == userId:
                result.append(Category(d["name"], True))
        return result

    def addCategory(self, userId, name):
        name = name.strip()
        if name == "":
            return False, "Kategori adı boş olamaz"
        for c in self.getCategories(userId):
            if c.name.lower() == name.lower():
                return False, "Bu kategori zaten var"
        self.storage.data["categories"].append({"userId": userId, "name": name})
        self.storage.save()
        return True, "Kategori eklendi"
