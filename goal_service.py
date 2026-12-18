# goal_service.py
# Tasarruf hedefleri: hedef olusturma, hedefe para ayirma, ilerleme.
from models import SavingsGoal
from validator import Validator, formatTL


class GoalService:

    def __init__(self, storage, transactionService, badgeService):
        self.storage = storage
        self.transactionService = transactionService
        self.badgeService = badgeService

    def createGoal(self, userId, name, targetText):
        name = name.strip()
        if name == "":
            return False, "Hedef adı boş olamaz"
        if not Validator.isValidAmount(targetText):
            return False, "Hedef tutar sıfırdan büyük bir sayı olmalıdır"
        goal = SavingsGoal(self.storage.nextId("goals"), userId, name,
                           Validator.parseAmount(targetText))
        self.storage.data["goals"].append(goal.toDict())
        self.storage.save()
        return True, "Hedef oluşturuldu"

    def listGoals(self, userId):
        result = []
        for d in self.storage.data["goals"]:
            if d["userId"] == userId:
                result.append(SavingsGoal.fromDict(d))
        return result

    def getTotalSaved(self, userId):
        # Kullanicinin tum hedeflerine ayirdigi toplam para
        return round(sum(g.savedAmount for g in self.listGoals(userId)), 2)

    def addMoneyToGoal(self, userId, goalId, amountText):
        # Hedefe para ayirir. (basarili_mi, mesaj) dondurur.
        if not Validator.isValidAmount(amountText):
            return False, "Tutar sıfırdan büyük bir sayı olmalıdır"
        amount = Validator.parseAmount(amountText)
        # Ayrilabilecek para = guncel bakiye - daha once hedeflere ayrilanlar
        available = self.transactionService.getBalance(userId) - self.getTotalSaved(userId)
        if amount > round(available, 2):
            return False, "Yetersiz bakiye"
        for d in self.storage.data["goals"]:
            if d["id"] == goalId and d["userId"] == userId:
                goal = SavingsGoal.fromDict(d)
                if goal.isCompleted:
                    return False, "Bu hedef zaten tamamlandı"
                # Hedefin kalan tutarindan fazla para ayrilamaz (UC7 Test 4'te bulunan hata uzerine eklendi)
                remaining = round(goal.targetAmount - goal.savedAmount, 2)
                if amount > remaining:
                    return False, "Bu hedefe en fazla " + formatTL(remaining) + " ayrılabilir"
                goal.addMoney(amount)
                d["savedAmount"] = goal.savedAmount
                d["isCompleted"] = goal.isCompleted
                self.storage.save()
                if goal.isCompleted:
                    # Hedef tamamlandi: "Hedef Avcisi" rozeti kontrol edilir
                    if self.badgeService.checkGoalBadge(userId):
                        return True, 'Hedef tamamlandı! "Hedef Avcısı" rozetini kazandın.'
                    return True, "Hedef tamamlandı!"
                return True, "Para ayrıldı"
        return False, "Hedef bulunamadı"

    def getProgress(self, goal):
        # Ilerleme yuzdesi (0-100)
        return goal.progress()
