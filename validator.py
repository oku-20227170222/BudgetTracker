# validator.py
# Kullanicidan gelen girisleri (e-posta, tutar, tarih) dogrulayan yardimci sinif.
import re
from datetime import datetime


class Validator:

    @staticmethod
    def isValidEmail(email):
        # Basit kontrol: bir@ornek.com bicimi
        return re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email) is not None

    @staticmethod
    def isValidPassword(password):
        # Sifre en az 8 karakter olmali
        return len(password) >= 8

    @staticmethod
    def normalizeAmount(text):
        # Tutar metnini "1234.50" bicimine cevirir.
        # Turkce yazimdaki binlik ayrac kabul edilir: "1.000" -> "1000", "1.250,75" -> "1250.75"
        # (UC2 Test 4'te bulunan hata uzerine eklendi.)
        text = text.strip()
        if re.match(r"^\d{1,3}(\.\d{3})+(,\d{1,2})?$", text):
            text = text.replace(".", "")
        return text.replace(",", ".")

    @staticmethod
    def isValidAmount(text):
        # Tutar sifirdan buyuk olmali ve en fazla 2 ondalik basamak icermeli.
        # "450,50", "450.50", "1.000" ve "1.250,75" yazimlari kabul edilir.
        text = Validator.normalizeAmount(text)
        if re.match(r"^\d+(\.\d{1,2})?$", text) is None:
            return False
        return float(text) > 0

    @staticmethod
    def parseAmount(text):
        # Gecerli bir tutar metnini sayiya cevirir (iki ondalik basamak).
        return round(float(Validator.normalizeAmount(text)), 2)

    @staticmethod
    def isValidDate(text):
        # Tarih GG.AA.YYYY biciminde ve gercek bir tarih olmali (30.02.2026 gecersiz).
        try:
            datetime.strptime(text.strip(), "%d.%m.%Y")
            return True
        except ValueError:
            return False

    @staticmethod
    def isValidMonth(text):
        # Ay secimi AA.YYYY biciminde olmali (ornek: 11.2026).
        try:
            datetime.strptime(text.strip(), "%m.%Y")
            return True
        except ValueError:
            return False


def formatTL(amount):
    # 1234.5 -> "1.234,50 TL"
    text = f"{amount:,.2f}"
    text = text.replace(",", "X").replace(".", ",").replace("X", ".")
    return text + " TL"
