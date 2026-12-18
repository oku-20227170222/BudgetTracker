# main.py
# Programin baslangic noktasi. Calistirmak icin:  python main.py
import tkinter as tk
from tkinter import ttk, messagebox

from storage import JsonStorage
from auth_service import AuthService
from transaction_service import TransactionService
from budget_service import BudgetService
from badge_service import BadgeService
from goal_service import GoalService
from ui import LoginScreen, MainScreen, TransactionScreen, BudgetScreen, GoalScreen, ProfileScreen


class App(tk.Tk):
    """Ana pencere. Servisleri olusturur ve ekranlar arasinda gecis yapar."""

    def __init__(self):
        super().__init__()
        self.title("Budget Tracker")
        self.geometry("900x520")

        # Veri ve servis katmani
        self.storage = JsonStorage("data.json")
        self.auth = AuthService(self.storage)
        self.transactions = TransactionService(self.storage)
        self.budgets = BudgetService(self.storage, self.transactions)
        self.badges = BadgeService(self.storage, self.transactions, self.budgets)
        self.goals = GoalService(self.storage, self.transactions, self.badges)

        self.current = None          # o an ekranda olan cerceve
        self.showLogin()
        # Veri dosyasi bozuksa kullanici bilgilendirilir (NFR Test 2)
        if self.storage.loadError:
            messagebox.showwarning("Veri Dosyası", self.storage.loadError)

    def _show(self, frame):
        # Eski ekrani kaldirip yenisini gosterir
        if self.current is not None:
            self.current.destroy()
        self.current = frame
        self.current.pack(fill="both", expand=True)

    def showLogin(self):
        self.title("Budget Tracker - Giriş")
        self._show(LoginScreen(self, self))

    def showMain(self):
        # Giristen sonra sekmeli ana pencere acilir
        self.title("Budget Tracker")
        notebook = ttk.Notebook(self)
        self.screens = [
            (MainScreen(notebook, self), "Ana Sayfa"),
            (TransactionScreen(notebook, self), "İşlemler"),
            (BudgetScreen(notebook, self), "Bütçe ve Limitler"),
            (GoalScreen(notebook, self), "Hedefler"),
            (ProfileScreen(notebook, self), "Profil"),
        ]
        for screen, title in self.screens:
            notebook.add(screen, text=title)
        # Sekme degistikce o sekmenin bilgileri yenilenir
        notebook.bind("<<NotebookTabChanged>>", lambda event: self.screens[notebook.index("current")][0].refresh())
        self._show(notebook)

        # Giris sonrasi rozet kontrolu: onceki ay limit asilmadiysa rozet verilir
        if self.badges.checkMonthlyBadge(self.auth.currentUser.id):
            messagebox.showinfo("Rozet", 'Tebrikler! "Disiplinli Bütçeci" rozetini kazandın.')

    def logout(self):
        self.auth.logout()
        self.showLogin()


if __name__ == "__main__":
    App().mainloop()
