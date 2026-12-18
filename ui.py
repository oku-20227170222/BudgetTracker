# ui.py
# Arayuz katmani (Tkinter). Ekranlar sadece servisleri cagirir;
# hesaplama ve kurallar servis siniflarindadir.
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import date

from validator import Validator, formatTL
from badge_service import ALL_BADGES, STREAK_DAYS

YELLOW = "#FFF1B8"
RED = "#F9DADA"
GREEN = "#E3F1E3"


def currentMonth():
    # Bugunun ayi "AA.YYYY" biciminde (ornek: "11.2026")
    return date.today().strftime("%m.%Y")


def clearTable(table):
    # Tablodaki tum satirlari siler
    for row in table.get_children():
        table.delete(row)


def makeTable(parent, columns, height=8):
    # Basliklari verilen sutunlardan bir tablo (Treeview) olusturur
    table = ttk.Treeview(parent, columns=columns, show="headings", height=height)
    for col in columns:
        table.heading(col, text=col)
        table.column(col, width=120, anchor="w")
    return table


# =====================================================================
# GIRIS VE KAYIT EKRANI
# =====================================================================
class LoginScreen(ttk.Frame):

    def __init__(self, parent, app):
        super().__init__(parent, padding=30)
        self.app = app

        ttk.Label(self, text="Giriş Yap", font=("Arial", 16, "bold")).grid(row=0, column=0, columnspan=2, pady=10)
        ttk.Label(self, text="E-posta").grid(row=1, column=0, sticky="w", pady=4)
        self.loginEmail = ttk.Entry(self, width=30)
        self.loginEmail.grid(row=1, column=1, pady=4)
        ttk.Label(self, text="Şifre").grid(row=2, column=0, sticky="w", pady=4)
        self.loginPassword = ttk.Entry(self, width=30, show="*")
        self.loginPassword.grid(row=2, column=1, pady=4)
        self.loginMessage = tk.Label(self, text="", fg="red")
        self.loginMessage.grid(row=3, column=0, columnspan=2)
        ttk.Button(self, text="Giriş Yap", command=self.login).grid(row=4, column=0, columnspan=2, pady=6)

        ttk.Separator(self, orient="horizontal").grid(row=5, column=0, columnspan=2, sticky="ew", pady=15)

        ttk.Label(self, text="Kayıt Ol", font=("Arial", 13, "bold")).grid(row=6, column=0, columnspan=2, pady=6)
        ttk.Label(self, text="Kullanıcı adı").grid(row=7, column=0, sticky="w", pady=4)
        self.regUsername = ttk.Entry(self, width=30)
        self.regUsername.grid(row=7, column=1, pady=4)
        ttk.Label(self, text="E-posta").grid(row=8, column=0, sticky="w", pady=4)
        self.regEmail = ttk.Entry(self, width=30)
        self.regEmail.grid(row=8, column=1, pady=4)
        ttk.Label(self, text="Şifre").grid(row=9, column=0, sticky="w", pady=4)
        self.regPassword = ttk.Entry(self, width=30, show="*")
        self.regPassword.grid(row=9, column=1, pady=4)
        self.regMessage = tk.Label(self, text="", fg="red")
        self.regMessage.grid(row=10, column=0, columnspan=2)
        ttk.Button(self, text="Kayıt Ol", command=self.register).grid(row=11, column=0, columnspan=2, pady=6)

    def login(self):
        user, message = self.app.auth.login(self.loginEmail.get(), self.loginPassword.get())
        if user is None:
            self.loginMessage.config(text=message, fg="red")
        else:
            self.app.showMain()

    def register(self):
        ok, message = self.app.auth.register(self.regUsername.get(), self.regEmail.get(), self.regPassword.get())
        if ok:
            self.regMessage.config(text=message + ". Şimdi giriş yapabilirsiniz.", fg="green")
        else:
            self.regMessage.config(text=message, fg="red")


# =====================================================================
# ANA SAYFA
# =====================================================================
class MainScreen(ttk.Frame):

    def __init__(self, parent, app):
        super().__init__(parent, padding=12)
        self.app = app

        top = ttk.Frame(self)
        top.pack(fill="x")
        self.welcome = ttk.Label(top, text="", font=("Arial", 12, "bold"))
        self.welcome.pack(side="left")
        ttk.Button(top, text="Çıkış Yap", command=app.logout).pack(side="right")

        boxes = ttk.Frame(self)
        boxes.pack(fill="x", pady=10)
        self.balanceLabel = ttk.Label(boxes, text="", font=("Arial", 13, "bold"))
        self.balanceLabel.pack(side="left", padx=10)
        self.incomeLabel = ttk.Label(boxes, text="", font=("Arial", 11))
        self.incomeLabel.pack(side="left", padx=10)
        self.expenseLabel = ttk.Label(boxes, text="", font=("Arial", 11))
        self.expenseLabel.pack(side="left", padx=10)

        ttk.Label(self, text="Uyarılar", font=("Arial", 11, "bold")).pack(anchor="w")
        self.warningFrame = ttk.Frame(self)
        self.warningFrame.pack(fill="x", pady=4)

        ttk.Label(self, text="Son İşlemler", font=("Arial", 11, "bold")).pack(anchor="w", pady=(8, 0))
        self.table = makeTable(self, ("Tarih", "Tür", "Kategori", "Tutar"), height=6)
        self.table.pack(fill="x", pady=4)

    def refresh(self):
        user = self.app.auth.currentUser
        month = currentMonth()
        income, expense, remaining = self.app.budgets.getMonthlySummary(user.id, month)
        self.welcome.config(text="Hoş geldin, " + user.username)
        self.balanceLabel.config(text="Güncel Bakiye: " + formatTL(self.app.transactions.getBalance(user.id)))
        self.incomeLabel.config(text="Bu Ay Gelir: " + formatTL(income))
        self.expenseLabel.config(text="Bu Ay Gider: " + formatTL(expense))

        # Uyarilar: sari (limitin %80'i) ve kirmizi (limit asildi)
        for widget in self.warningFrame.winfo_children():
            widget.destroy()
        warnings = self.app.budgets.getWarnings(user.id, month)
        if len(warnings) == 0:
            ttk.Label(self.warningFrame, text="Bu ay için uyarı yok").pack(anchor="w")
        for category, level, ratio, over in warnings:
            if level == "kirmizi":
                text = category + ": limit aşıldı! Aşım miktarı: " + formatTL(over)
                color = RED
            else:
                text = category + ": limitin %" + str(round(ratio * 100)) + "'i kullanıldı"
                color = YELLOW
            tk.Label(self.warningFrame, text=text, bg=color, anchor="w", padx=8, pady=4).pack(fill="x", pady=2)

        # Son 5 islem
        clearTable(self.table)
        for t in self.app.transactions.listTransactions(user.id)[:5]:
            self.table.insert("", "end", values=(t.date, t.type, t.category, formatTL(t.amount)))


# =====================================================================
# ISLEMLER EKRANI
# =====================================================================
class TransactionScreen(ttk.Frame):

    def __init__(self, parent, app):
        super().__init__(parent, padding=12)
        self.app = app
        self.editingId = None        # duzenlenen islemin id'si (yeni islemde None)

        # ----- sol taraf: islem ekleme / duzenleme formu -----
        form = ttk.LabelFrame(self, text="İşlem Ekle / Düzenle", padding=10)
        form.pack(side="left", fill="y", padx=(0, 10))

        ttk.Label(form, text="Tür").grid(row=0, column=0, sticky="w", pady=3)
        self.typeBox = ttk.Combobox(form, values=["Gider", "Gelir"], state="readonly", width=18)
        self.typeBox.grid(row=0, column=1, pady=3)
        ttk.Label(form, text="Tutar").grid(row=1, column=0, sticky="w", pady=3)
        self.amountEntry = ttk.Entry(form, width=21)
        self.amountEntry.grid(row=1, column=1, pady=3)
        ttk.Label(form, text="Kategori").grid(row=2, column=0, sticky="w", pady=3)
        self.categoryBox = ttk.Combobox(form, state="readonly", width=18)
        self.categoryBox.grid(row=2, column=1, pady=3)
        ttk.Label(form, text="Tarih").grid(row=3, column=0, sticky="w", pady=3)
        self.dateEntry = ttk.Entry(form, width=21)
        self.dateEntry.grid(row=3, column=1, pady=3)
        ttk.Label(form, text="Açıklama").grid(row=4, column=0, sticky="w", pady=3)
        self.descEntry = ttk.Entry(form, width=21)
        self.descEntry.grid(row=4, column=1, pady=3)
        ttk.Button(form, text="Kaydet", command=self.save).grid(row=5, column=0, pady=8)
        ttk.Button(form, text="Temizle", command=self.clearForm).grid(row=5, column=1, pady=8)

        ttk.Separator(form, orient="horizontal").grid(row=6, column=0, columnspan=2, sticky="ew", pady=8)
        ttk.Label(form, text="Yeni kategori").grid(row=7, column=0, sticky="w", pady=3)
        self.newCategoryEntry = ttk.Entry(form, width=21)
        self.newCategoryEntry.grid(row=7, column=1, pady=3)
        ttk.Button(form, text="Kategori Ekle", command=self.addCategory).grid(row=8, column=0, columnspan=2, pady=4)

        # ----- sag taraf: filtre ve islem listesi -----
        right = ttk.Frame(self)
        right.pack(side="left", fill="both", expand=True)

        filters = ttk.Frame(right)
        filters.pack(fill="x")
        ttk.Label(filters, text="Kategori:").pack(side="left")
        self.filterCategory = ttk.Combobox(filters, state="readonly", width=12)
        self.filterCategory.pack(side="left", padx=4)
        ttk.Label(filters, text="Ay (AA.YYYY):").pack(side="left")
        self.filterMonth = ttk.Entry(filters, width=9)
        self.filterMonth.pack(side="left", padx=4)
        ttk.Button(filters, text="Filtrele", command=self.refreshTable).pack(side="left", padx=4)
        ttk.Button(filters, text="Filtreyi Temizle", command=self.clearFilter).pack(side="left")

        self.table = makeTable(right, ("Tarih", "Tür", "Kategori", "Tutar", "Açıklama"), height=12)
        self.table.pack(fill="both", expand=True, pady=6)
        self.emptyLabel = ttk.Label(right, text="")
        self.emptyLabel.pack(anchor="w")

        buttons = ttk.Frame(right)
        buttons.pack(fill="x")
        ttk.Button(buttons, text="Düzenle", command=self.startEdit).pack(side="left")
        ttk.Button(buttons, text="Sil", command=self.delete).pack(side="left", padx=6)

    def refresh(self):
        user = self.app.auth.currentUser
        names = [c.name for c in self.app.transactions.getCategories(user.id)]
        self.categoryBox.config(values=names)
        self.filterCategory.config(values=["Tümü"] + names)
        if self.filterCategory.get() == "":
            self.filterCategory.set("Tümü")
        if self.dateEntry.get() == "":
            self.clearForm()
        self.refreshTable()

    def refreshTable(self):
        user = self.app.auth.currentUser
        category = self.filterCategory.get()
        if category == "Tümü":
            category = None
        month = self.filterMonth.get().strip()
        if month == "":
            month = None
        elif not Validator.isValidMonth(month):
            messagebox.showerror("Hata", "Ay AA.YYYY biçiminde olmalıdır (örnek: 11.2026)")
            return
        elif len(month) == 6:
            month = "0" + month          # "1.2026" yazildiysa "01.2026" yap

        allItems = self.app.transactions.listTransactions(user.id)
        items = self.app.transactions.filterTransactions(user.id, category, month)
        clearTable(self.table)
        for t in items:
            self.table.insert("", "end", iid=str(t.id),
                              values=(t.date, t.type, t.category, formatTL(t.amount), t.description))
        if len(allItems) == 0:
            self.emptyLabel.config(text="Henüz kayıtlı işleminiz yok")
        elif len(items) == 0:
            self.emptyLabel.config(text="Seçilen kriterlere uygun işlem bulunamadı")
        else:
            self.emptyLabel.config(text="")

    def clearFilter(self):
        self.filterCategory.set("Tümü")
        self.filterMonth.delete(0, "end")
        self.refreshTable()

    def clearForm(self):
        self.editingId = None
        self.typeBox.set("Gider")
        self.amountEntry.delete(0, "end")
        self.categoryBox.set("")
        self.dateEntry.delete(0, "end")
        self.dateEntry.insert(0, date.today().strftime("%d.%m.%Y"))
        self.descEntry.delete(0, "end")

    def save(self):
        user = self.app.auth.currentUser
        type = self.typeBox.get()
        category = self.categoryBox.get()
        dateText = self.dateEntry.get()
        if self.editingId is None:
            ok, message = self.app.transactions.addTransaction(
                user.id, type, self.amountEntry.get(), category, dateText, self.descEntry.get())
        else:
            ok, message = self.app.transactions.editTransaction(
                self.editingId, type, self.amountEntry.get(), category, dateText, self.descEntry.get())
        if not ok:
            messagebox.showerror("Hata", message)
            return
        self.clearForm()
        self.refreshTable()
        self.showLimitWarning(type, category, dateText.strip()[3:])
        # 30 gun ust uste islem girildiyse rozet verilir
        if self.app.badges.checkStreakBadge(user.id):
            messagebox.showinfo("Rozet", 'Tebrikler! "Düzenli Kayıtçı" rozetini kazandın.')

    def showLimitWarning(self, type, category, month):
        # Gider eklendikten sonra limit kontrolu yapilir
        if type != "Gider":
            return
        user = self.app.auth.currentUser
        level, ratio, over = self.app.budgets.checkWarning(user.id, category, month)
        if level == "sari":
            messagebox.showwarning("Limit Uyarısı", category + " kategorisinde limitin %"
                                   + str(round(ratio * 100)) + "'i kullanıldı.")
        elif level == "kirmizi":
            messagebox.showerror("Limit Aşıldı", category + " kategorisinde limit aşıldı!\nAşım miktarı: "
                                 + formatTL(over))

    def selectedId(self):
        selection = self.table.selection()
        if len(selection) == 0:
            messagebox.showinfo("Bilgi", "Önce listeden bir işlem seçiniz")
            return None
        return int(selection[0])

    def startEdit(self):
        # Secilen islemin bilgilerini forma doldurur
        id = self.selectedId()
        if id is None:
            return
        user = self.app.auth.currentUser
        for t in self.app.transactions.listTransactions(user.id):
            if t.id == id:
                self.clearForm()
                self.editingId = id
                self.typeBox.set(t.type)
                self.amountEntry.insert(0, f"{t.amount:.2f}".replace(".", ","))
                self.categoryBox.set(t.category)
                self.dateEntry.delete(0, "end")
                self.dateEntry.insert(0, t.date)
                self.descEntry.insert(0, t.description)

    def delete(self):
        id = self.selectedId()
        if id is None:
            return
        if messagebox.askyesno("Onay", "Bu işlemi silmek istediğinize emin misiniz?"):
            self.app.transactions.deleteTransaction(id)
            self.refreshTable()

    def addCategory(self):
        user = self.app.auth.currentUser
        ok, message = self.app.transactions.addCategory(user.id, self.newCategoryEntry.get())
        if not ok:
            messagebox.showerror("Hata", message)
            return
        self.newCategoryEntry.delete(0, "end")
        self.refresh()


# =====================================================================
# BUTCE VE LIMITLER EKRANI
# =====================================================================
class BudgetScreen(ttk.Frame):

    def __init__(self, parent, app):
        super().__init__(parent, padding=12)
        self.app = app

        top = ttk.Frame(self)
        top.pack(fill="x")
        ttk.Label(top, text="Kategori:").pack(side="left")
        self.categoryBox = ttk.Combobox(top, state="readonly", width=14)
        self.categoryBox.pack(side="left", padx=4)
        ttk.Label(top, text="Aylık limit:").pack(side="left")
        self.limitEntry = ttk.Entry(top, width=10)
        self.limitEntry.pack(side="left", padx=4)
        ttk.Button(top, text="Limit Kaydet", command=self.saveLimit).pack(side="left", padx=4)
        ttk.Label(top, text="   Ay (AA.YYYY):").pack(side="left")
        self.monthEntry = ttk.Entry(top, width=9)
        self.monthEntry.insert(0, currentMonth())
        self.monthEntry.pack(side="left", padx=4)
        ttk.Button(top, text="Göster", command=self.refresh).pack(side="left")
        ttk.Button(top, text="Raporu Dışa Aktar", command=self.exportReport).pack(side="left", padx=4)

        self.limitTable = makeTable(self, ("Kategori", "Limit", "Harcanan", "Doluluk", "Durum"), height=6)
        self.limitTable.tag_configure("sari", background=YELLOW)
        self.limitTable.tag_configure("kirmizi", background=RED)
        self.limitTable.pack(fill="x", pady=8)

        bottom = ttk.Frame(self)
        bottom.pack(fill="both", expand=True)
        summaryBox = ttk.LabelFrame(bottom, text="Aylık Özet", padding=10)
        summaryBox.pack(side="left", fill="both", expand=True, padx=(0, 8))
        self.summaryLabel = ttk.Label(summaryBox, text="", justify="left", font=("Arial", 11))
        self.summaryLabel.pack(anchor="w")

        distBox = ttk.LabelFrame(bottom, text="Kategori Dağılımı", padding=10)
        distBox.pack(side="left", fill="both", expand=True)
        self.distTable = makeTable(distBox, ("Kategori", "Tutar", "Yüzde"), height=6)
        self.distTable.pack(fill="both", expand=True)
        self.distLabel = ttk.Label(distBox, text="")
        self.distLabel.pack(anchor="w")

    def getMonth(self):
        month = self.monthEntry.get().strip()
        if not Validator.isValidMonth(month):
            messagebox.showerror("Hata", "Ay AA.YYYY biçiminde olmalıdır (örnek: 11.2026)")
            return None
        if len(month) == 6:
            month = "0" + month
        return month

    def exportReport(self):
        # Secilen ayin raporunu kullanicinin sectigi CSV dosyasina kaydeder
        month = self.getMonth()
        if month is None:
            return
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV dosyası", "*.csv")],
                                            initialfile="rapor_" + month.replace(".", "_") + ".csv")
        if path == "":
            return                      # kullanici vazgecti
        ok, message = self.app.budgets.exportReport(self.app.auth.currentUser.id, month, path)
        if ok:
            messagebox.showinfo("Rapor", message + ":\n" + path)
        else:
            messagebox.showerror("Rapor", message)

    def saveLimit(self):
        user = self.app.auth.currentUser
        if self.categoryBox.get() == "":
            messagebox.showerror("Hata", "Kategori seçiniz")
            return
        ok, message = self.app.budgets.setLimit(user.id, self.categoryBox.get(), self.limitEntry.get())
        if not ok:
            messagebox.showerror("Hata", message)
            return
        self.limitEntry.delete(0, "end")
        self.refresh()

    def refresh(self):
        user = self.app.auth.currentUser
        self.categoryBox.config(values=[c.name for c in self.app.transactions.getCategories(user.id)])
        month = self.getMonth()
        if month is None:
            return

        # Limit tablosu
        clearTable(self.limitTable)
        for limit in self.app.budgets.getLimits(user.id):
            spent = self.app.budgets.getSpent(user.id, limit.category, month)
            level, ratio, over = self.app.budgets.checkWarning(user.id, limit.category, month)
            if level == "kirmizi":
                status = "Aşıldı (+" + formatTL(over) + ")"
            elif level == "sari":
                status = "Uyarı"
            else:
                status = "Normal"
            self.limitTable.insert("", "end", tags=(level,),
                                   values=(limit.category, formatTL(limit.monthlyLimit), formatTL(spent),
                                           "%" + str(round(ratio * 100)), status))

        # Aylik ozet: Toplam Gelir - Toplam Gider = Kalan Bakiye
        income, expense, remaining = self.app.budgets.getMonthlySummary(user.id, month)
        self.summaryLabel.config(text="Toplam Gelir:  " + formatTL(income)
                                 + "\nToplam Gider:  " + formatTL(expense)
                                 + "\nKalan Bakiye:  " + formatTL(remaining))

        # Kategori dagilimi (yuzdelerin toplami %100)
        clearTable(self.distTable)
        distribution = self.app.budgets.getCategoryDistribution(user.id, month)
        for category, amount, percent in distribution:
            self.distTable.insert("", "end", values=(category, formatTL(amount),
                                                     "%" + f"{percent:.2f}".replace(".", ",")))
        if len(distribution) == 0:
            self.distLabel.config(text="Bu ay için gider kaydı yok")
        else:
            self.distLabel.config(text="")


# =====================================================================
# HEDEFLER EKRANI
# =====================================================================
class GoalScreen(ttk.Frame):

    def __init__(self, parent, app):
        super().__init__(parent, padding=12)
        self.app = app

        top = ttk.Frame(self)
        top.pack(fill="x")
        ttk.Label(top, text="Hedef adı:").pack(side="left")
        self.nameEntry = ttk.Entry(top, width=18)
        self.nameEntry.pack(side="left", padx=4)
        ttk.Label(top, text="Hedef tutar:").pack(side="left")
        self.targetEntry = ttk.Entry(top, width=10)
        self.targetEntry.pack(side="left", padx=4)
        ttk.Button(top, text="Hedef Oluştur", command=self.createGoal).pack(side="left", padx=4)

        self.table = makeTable(self, ("Hedef", "Birikmiş", "Hedef Tutar", "İlerleme", "Durum"), height=6)
        self.table.tag_configure("tamam", background=GREEN)
        self.table.bind("<<TreeviewSelect>>", self.showProgress)
        self.table.pack(fill="x", pady=8)

        # Secilen hedefin ilerleme cubugu
        progressRow = ttk.Frame(self)
        progressRow.pack(fill="x", pady=4)
        self.progressLabel = ttk.Label(progressRow, text="İlerleme: bir hedef seçiniz")
        self.progressLabel.pack(side="left")
        self.progressBar = ttk.Progressbar(progressRow, length=300, maximum=100)
        self.progressBar.pack(side="left", padx=8)

        moneyRow = ttk.Frame(self)
        moneyRow.pack(fill="x", pady=8)
        ttk.Label(moneyRow, text="Seçili hedefe para ayır:").pack(side="left")
        self.moneyEntry = ttk.Entry(moneyRow, width=10)
        self.moneyEntry.pack(side="left", padx=4)
        ttk.Button(moneyRow, text="Para Ayır", command=self.addMoney).pack(side="left", padx=4)

        self.availableLabel = ttk.Label(self, text="")
        self.availableLabel.pack(anchor="w")

    def refresh(self):
        user = self.app.auth.currentUser
        clearTable(self.table)
        for g in self.app.goals.listGoals(user.id):
            if g.isCompleted:
                status, tags = "Tamamlandı", ("tamam",)
            else:
                status, tags = "Devam ediyor", ()
            self.table.insert("", "end", iid=str(g.id), tags=tags,
                              values=(g.name, formatTL(g.savedAmount), formatTL(g.targetAmount),
                                      "%" + str(self.app.goals.getProgress(g)), status))
        available = self.app.transactions.getBalance(user.id) - self.app.goals.getTotalSaved(user.id)
        self.availableLabel.config(text="Hedeflere ayrılabilecek bakiye: " + formatTL(available))
        self.progressBar["value"] = 0
        self.progressLabel.config(text="İlerleme: bir hedef seçiniz")

    def showProgress(self, event=None):
        # Listeden hedef secilince ilerleme cubugunu gunceller
        selection = self.table.selection()
        if len(selection) == 0:
            return
        user = self.app.auth.currentUser
        for g in self.app.goals.listGoals(user.id):
            if g.id == int(selection[0]):
                percent = self.app.goals.getProgress(g)
                self.progressBar["value"] = percent
                self.progressLabel.config(text=g.name + ": %" + str(percent))

    def createGoal(self):
        user = self.app.auth.currentUser
        ok, message = self.app.goals.createGoal(user.id, self.nameEntry.get(), self.targetEntry.get())
        if not ok:
            messagebox.showerror("Hata", message)
            return
        self.nameEntry.delete(0, "end")
        self.targetEntry.delete(0, "end")
        self.refresh()

    def addMoney(self):
        selection = self.table.selection()
        if len(selection) == 0:
            messagebox.showinfo("Bilgi", "Önce listeden bir hedef seçiniz")
            return
        goalId = int(selection[0])
        user = self.app.auth.currentUser
        ok, message = self.app.goals.addMoneyToGoal(user.id, goalId, self.moneyEntry.get())
        if not ok:
            messagebox.showerror("Hata", message)
            return
        self.moneyEntry.delete(0, "end")
        self.refresh()
        self.table.selection_set(str(goalId))      # ayni hedef secili kalsin, cubuk guncellensin
        if message != "Para ayrıldı":
            messagebox.showinfo("Hedef", message)


# =====================================================================
# PROFIL EKRANI (ROZETLER)
# =====================================================================
class ProfileScreen(ttk.Frame):

    def __init__(self, parent, app):
        super().__init__(parent, padding=12)
        self.app = app
        self.infoLabel = ttk.Label(self, text="", font=("Arial", 11), justify="left")
        self.infoLabel.pack(anchor="w", pady=(0, 10))
        ttk.Label(self, text="Rozetlerim", font=("Arial", 11, "bold")).pack(anchor="w")
        self.table = makeTable(self, ("Rozet", "Koşul", "Durum"), height=4)
        self.table.column("Koşul", width=260)
        self.table.column("Durum", width=180)
        self.table.tag_configure("kazanildi", background=GREEN)
        self.table.pack(fill="x", pady=6)
        self.emptyLabel = ttk.Label(self, text="")
        self.emptyLabel.pack(anchor="w")

    def refresh(self):
        user = self.app.auth.currentUser
        streak = self.app.badges.getStreak(user.id)
        self.infoLabel.config(text="Kullanıcı adı: " + user.username + "\nE-posta: " + user.email
                              + "\nÜst üste işlem girilen gün: " + str(min(streak, STREAK_DAYS))
                              + "/" + str(STREAK_DAYS))
        earned = {}
        for b in self.app.badges.getBadges(user.id):
            earned[b.name] = b.earnedDate
        clearTable(self.table)
        for name, condition in ALL_BADGES:
            if name in earned:
                self.table.insert("", "end", tags=("kazanildi",),
                                  values=(name, condition, "Kazanıldı - " + earned[name]))
            else:
                self.table.insert("", "end", values=(name, condition, "Kilitli"))
        if len(earned) == 0:
            self.emptyLabel.config(text="Henüz rozet kazanmadınız")
        else:
            self.emptyLabel.config(text="")
