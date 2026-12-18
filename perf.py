import sys, os, time, tempfile, statistics, random
sys.path.insert(0, sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__)))
from storage import JsonStorage
from auth_service import AuthService
from transaction_service import TransactionService
from budget_service import BudgetService
d = tempfile.mkdtemp(); p = os.path.join(d, "data.json")
st = JsonStorage(p); a = AuthService(st); tr = TransactionService(st); bud = BudgetService(st, tr)
a.register("kaan", "kaan@ornek.com", "sifre1234"); uid = a.login("kaan@ornek.com", "sifre1234")[0].id
cats = ["Market", "Ulaşım", "Fatura", "Eğlence", "Eğitim"]
random.seed(1)
for i in range(1000):
    t = "Gelir" if i % 10 == 0 else "Gider"
    tr.addTransaction(uid, t, f"{random.randint(10,900)},{random.randint(0,99):02d}", random.choice(cats) if t=="Gider" else "Burs/Maaş",
                      f"{random.randint(1,28):02d}.{random.randint(1,12):02d}.2026")
bud.setLimit(uid, "Market", "5000")
def m(fn, n=20):
    xs=[]
    for _ in range(n):
        t0=time.perf_counter(); fn(); xs.append(time.perf_counter()-t0)
    return max(xs)*1000, statistics.median(xs)*1000
res = {
 "Tüm işlemleri listeleme": m(lambda: tr.listTransactions(uid)),
 "Kategori + ay filtresi": m(lambda: tr.filterTransactions(uid, "Market", "11.2026")),
 "Aylık özet": m(lambda: bud.getMonthlySummary(uid, "11.2026")),
 "Kategori dağılımı": m(lambda: bud.getCategoryDistribution(uid, "11.2026")),
 "Limit uyarısı kontrolü": m(lambda: bud.checkWarning(uid, "Market", "11.2026")),
 "Yeni işlem ekleme (dosyaya kayıt dahil)": m(lambda: tr.addTransaction(uid, "Gider", "10", "Market", "05.11.2026"), 10),
 "Uygulama açılışında veri yükleme": m(lambda: JsonStorage(p), 10),
}
print("işlem sayısı:", len(tr.listTransactions(uid)), " dosya:", os.path.getsize(p)//1024, "KB")
for k,(mx,md) in res.items(): print(f"{k}: en kötü {mx:.1f} ms, ortanca {md:.1f} ms")
