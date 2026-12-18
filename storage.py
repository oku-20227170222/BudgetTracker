# storage.py
# Veri katmani: Tum veriler tek bir JSON dosyasinda (data.json) saklanir.
import json
import os
from datetime import datetime


class JsonStorage:
    """Verileri JSON dosyasindan okur ve dosyaya yazar."""

    def __init__(self, filePath="data.json"):
        self.filePath = filePath
        self.data = {}
        self.loadError = ""      # dosya okunamazsa kullaniciya gosterilecek mesaj
        self.load()

    def load(self):
        # Dosya varsa oku, yoksa bos bir yapi olustur.
        if os.path.exists(self.filePath):
            try:
                with open(self.filePath, "r", encoding="utf-8") as f:
                    self.data = json.load(f)
            except (json.JSONDecodeError, UnicodeDecodeError):
                # Dosya bozuksa program cokmez: bozuk dosya yedeklenir, bos veriyle devam edilir.
                # (NFR Test 2'de bulunan hata uzerine eklendi.)
                backup = self.filePath + ".bozuk_" + datetime.now().strftime("%Y%m%d_%H%M%S")
                os.rename(self.filePath, backup)
                self.loadError = ("Veri dosyası okunamadı. Bozuk dosya '" + os.path.basename(backup)
                                  + "' adıyla yedeklendi, uygulama boş veriyle açıldı.")
                self.data = {}
        else:
            self.data = {}
        # Eksik bolum varsa bos liste olarak ekle.
        for key in ["users", "transactions", "categories", "limits", "goals", "badges"]:
            if key not in self.data:
                self.data[key] = []

    def save(self):
        # Verileri dosyaya yaz (Turkce karakterler bozulmasin diye ensure_ascii=False).
        with open(self.filePath, "w", encoding="utf-8") as f:
            json.dump(self.data, f, ensure_ascii=False, indent=2)

    def nextId(self, listName):
        # Listedeki en buyuk id'nin bir fazlasini dondurur.
        ids = [item["id"] for item in self.data[listName]]
        if len(ids) == 0:
            return 1
        return max(ids) + 1
