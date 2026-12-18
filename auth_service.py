# auth_service.py
# Kullanici yonetimi: kayit olma, giris yapma, cikis yapma.
from models import User
from validator import Validator


class AuthService:

    def __init__(self, storage):
        self.storage = storage
        self.currentUser = None      # giris yapmis kullanici

    def register(self, username, email, password):
        # Yeni kullanici kaydeder. (basarili_mi, mesaj) dondurur.
        username = username.strip()
        email = email.strip().lower()
        # Sadece bosluktan olusan sifre de bos sayilir (UC1 Test 4'te bulunan hata uzerine eklendi)
        if username == "" or email == "" or password.strip() == "":
            return False, "Kullanıcı adı, e-posta ve şifre boş bırakılamaz"
        if not Validator.isValidEmail(email):
            return False, "Geçerli bir e-posta adresi giriniz"
        if not Validator.isValidPassword(password):
            return False, "Şifre en az 8 karakter olmalıdır"
        # Ayni e-posta ile ikinci kez kayit olunamaz
        for u in self.storage.data["users"]:
            if u["email"] == email:
                return False, "Bu e-posta zaten kayıtlı"
        user = User(self.storage.nextId("users"), username, email, password)
        self.storage.data["users"].append(user.toDict())
        self.storage.save()
        return True, "Kayıt başarılı"

    def login(self, email, password):
        # E-posta ve sifre dogruysa kullaniciyi dondurur, degilse None.
        email = email.strip().lower()
        for u in self.storage.data["users"]:
            user = User.fromDict(u)
            if user.email == email and user.checkPassword(password):
                self.currentUser = user
                return user, "Giriş başarılı"
        return None, "E-posta veya şifre hatalı"

    def logout(self):
        self.currentUser = None
