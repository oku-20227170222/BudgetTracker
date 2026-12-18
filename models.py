# models.py
# Model katmani: Uygulamadaki verileri tutan siniflar.
# Her sinifin toDict() metodu nesneyi JSON'a yazilabilir sozluge cevirir,
# fromDict() metodu ise sozlukten tekrar nesne olusturur.


class User:
    """Kullanici bilgilerini tutar."""

    def __init__(self, id, username, email, password):
        self.id = id
        self.username = username
        self.email = email
        self.password = password

    def checkPassword(self, password):
        # Girilen sifre kayitli sifreyle ayni mi?
        return self.password == password

    def toDict(self):
        return {"id": self.id, "username": self.username,
                "email": self.email, "password": self.password}

    @staticmethod
    def fromDict(d):
        return User(d["id"], d["username"], d["email"], d["password"])


class Transaction:
    """Tek bir gelir veya gider kaydini tutar."""

    def __init__(self, id, userId, type, amount, category, date, description=""):
        self.id = id
        self.userId = userId
        self.type = type              # "Gelir" veya "Gider"
        self.amount = amount          # iki ondalik basamakli sayi
        self.category = category
        self.date = date              # "GG.AA.YYYY" biciminde metin
        self.description = description

    def toDict(self):
        return {"id": self.id, "userId": self.userId, "type": self.type,
                "amount": self.amount, "category": self.category,
                "date": self.date, "description": self.description}

    @staticmethod
    def fromDict(d):
        return Transaction(d["id"], d["userId"], d["type"], d["amount"],
                           d["category"], d["date"], d["description"])


class Category:
    """Islem kategorisini tutar. isCustom True ise kullanici eklemistir."""

    def __init__(self, name, isCustom=False):
        self.name = name
        self.isCustom = isCustom


class BudgetLimit:
    """Bir kategori icin aylik harcama limitini tutar."""

    def __init__(self, userId, category, monthlyLimit):
        self.userId = userId
        self.category = category
        self.monthlyLimit = monthlyLimit

    def usageRatio(self, spent):
        # Doluluk orani = harcanan / limit  (ornek: 800 / 1000 = 0.80)
        return spent / self.monthlyLimit

    def toDict(self):
        return {"userId": self.userId, "category": self.category,
                "monthlyLimit": self.monthlyLimit}

    @staticmethod
    def fromDict(d):
        return BudgetLimit(d["userId"], d["category"], d["monthlyLimit"])


class SavingsGoal:
    """Tasarruf hedefini tutar."""

    def __init__(self, id, userId, name, targetAmount, savedAmount=0.0, isCompleted=False):
        self.id = id
        self.userId = userId
        self.name = name
        self.targetAmount = targetAmount
        self.savedAmount = savedAmount
        self.isCompleted = isCompleted

    def addMoney(self, amount):
        # Hedefe para ekler; hedefe ulasildiysa "Tamamlandi" olarak isaretler.
        self.savedAmount = round(self.savedAmount + amount, 2)
        if self.savedAmount >= self.targetAmount:
            self.isCompleted = True

    def progress(self):
        # Ilerleme yuzdesi (0 - 100 arasi tam sayi)
        percent = round(self.savedAmount / self.targetAmount * 100)
        return min(percent, 100)

    def toDict(self):
        return {"id": self.id, "userId": self.userId, "name": self.name,
                "targetAmount": self.targetAmount, "savedAmount": self.savedAmount,
                "isCompleted": self.isCompleted}

    @staticmethod
    def fromDict(d):
        return SavingsGoal(d["id"], d["userId"], d["name"], d["targetAmount"],
                           d["savedAmount"], d["isCompleted"])


class Badge:
    """Kazanilan rozetin adini ve tarihini tutar."""

    def __init__(self, userId, name, earnedDate):
        self.userId = userId
        self.name = name
        self.earnedDate = earnedDate

    def toDict(self):
        return {"userId": self.userId, "name": self.name, "earnedDate": self.earnedDate}

    @staticmethod
    def fromDict(d):
        return Badge(d["userId"], d["name"], d["earnedDate"])
