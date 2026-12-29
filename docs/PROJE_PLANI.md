# kararsızım: Proje Planı

> Bu dosya projenin tek doğruluk kaynağıdır. Claude Code her faza başlamadan önce bu dosyayı okur, yalnızca istenen fazı yapar ve faz sonunda durur.

## İçindekiler

1. [Nasıl kullanılır](#1-nasıl-kullanılır)
2. [Claude Code için çalışma kuralları](#2-claude-code-için-çalışma-kuralları)
3. [Ürün tanımı](#3-ürün-tanımı)
4. [İş kuralları](#4-iş-kuralları)
5. [Teknoloji](#5-teknoloji)
6. [Klasör yapısı](#6-klasör-yapısı)
7. [Veri modeli](#7-veri-modeli)
8. [Sayfalar ve URL'ler](#8-sayfalar-ve-urller)
9. [Tasarım](#9-tasarım)
10. [Fazlar](#10-fazlar)
11. [Prototip sonrası](#11-prototip-sonrası)

---

## 1. Nasıl kullanılır

1. Boş bir klasör oluştur (`kararsizim`) ve bu dosyayı `docs/PROJE_PLANI.md` olarak içine koy.
2. Klasörde Claude Code'u aç.
3. [Fazlar](#10-fazlar) bölümündeki **Faz 0 promptunu** yapıştır.
4. Faz bitince "Kontrol listesi"ni kendin tarayıcıda dene. Sorun varsa düzelttir, sonra sonraki fazın promptuna geç.
5. Her fazda temiz bir oturum açman (`/clear`) önerilir. Gerekli bilgi bu dosyada ve `CLAUDE.md` içinde olacak.

---

## 2. Claude Code için çalışma kuralları

- **Yalnızca istenen fazı yap.** Sonraki fazlara ait özellikleri ekleme, "hazır dursun" diye kod yazma.
- **Basit olanı seç.** Bu bir prototip. Aşağıdaki teknoloji listesinde olmayan bir paket eklemeden önce sor.
- **Kullanma:** React/Vue, Tailwind, npm/build adımı, Django REST Framework, Celery, Redis, Docker, Supabase Auth, Supabase JS istemcisi.
- **Belirsizlikte:** İş kuralları bölümünde yanıt varsa ona uy. Yoksa ve karar kullanıcının göreceği bir davranışı değiştiriyorsa sor.
- **Dil:** Arayüz metinleri, hata mesajları ve URL'ler Türkçe. Kod, değişken, model ve dosya adları İngilizce.
- **Kurallar sunucuda doğrulanır.** JavaScript kontrolü yalnızca kullanım kolaylığıdır, güvenlik değildir.
- **JavaScript kapalıyken** kayıt, anket oluşturma ve oy verme çalışmaya devam etmeli.
- **Gizli bilgiler** koda, commit'e veya loglara yazılmaz. Yalnızca ortam değişkeni.
- **Canlı veritabanına** migration çalıştırmadan önce kullanıcıdan onay al.

**Faz sonu rutini:**

1. `python manage.py check`, `python manage.py makemigrations --check` ve `python manage.py test` çalıştır, hepsi geçsin.
2. Bu dosyada tamamlanan maddeleri `[x]` yap.
3. Anlamlı bir mesajla commit at.
4. Kısaca özetle: ne yapıldı, kullanıcı neyi nasıl deneyecek, bilinen eksik var mı.
5. **Dur** ve onay bekle.

---

## 3. Ürün tanımı

**kararsızım**, insanların kararsız kaldıkları konuları anket olarak sorup diğer kullanıcılardan oy topladığı bir web uygulamasıdır.

> "Bugün sınavıma mı gitsem yoksa restorana mı gitsem?"
> → Sınava git · Restorana git

**Hedef kitle:** Ağırlıklı olarak gençler, çoğunlukla telefondan.

**Kim ne yapabilir?**

| İşlem | Üye olmayan | Üye |
|---|:---:|:---:|
| Tüm anketleri görme | ✅ | ✅ |
| Oy verme | ✅ | ✅ |
| Anket oluşturma | ❌ (kayda yönlendirilir) | ✅ |
| Kendi anketlerini listeleme ve silme | ❌ | ✅ |

**Kapsam dışı (prototipte yapılmayacak):** takip sistemi, özel veya gizli anket, yorum, beğeni, mesajlaşma, bildirim, herkese açık profil sayfası, görsel yükleme, kategori ve etiket, arama.

---

## 4. İş kuralları

### Üyelik
- Kayıtta istenenler: **e-posta, kullanıcı adı, parola** (parola tekrar alanıyla).
- Giriş **e-posta + parola** ile yapılır.
- Kullanıcı adı: 3-20 karakter, yalnızca `a-z`, `0-9` ve `_`. Büyük harf girilirse küçüğe çevrilir. Benzersizdir.
- `@` ve `.` yasak olduğu için kimse yanlışlıkla e-postasını kullanıcı adı yapamaz.
- Ayrılmış adlar alınamaz: `admin`, `yonetici`, `moderator`, `destek`, `kararsizim`. Bunlarla başlayan, biten veya rakamla benzetilen adlar da (`admin_1`, `4dmin`) alınamaz.
- E-posta küçük harfe çevrilerek saklanır ve benzersizdir.
- **E-posta hiçbir herkese açık sayfada, HTML kaynağında veya JSON yanıtında yer almaz.** Anketlerde yalnızca `@kullaniciadi` görünür.
- Prototipte e-posta doğrulama ve "parolamı unuttum" yoktur (e-posta servisi gerektirir, bkz. Bölüm 11).

### Anket
- Soru: 10-200 karakter, zorunlu.
- Açıklama: en fazla 500 karakter, isteğe bağlı.
- Seçenek: **en az 2, en fazla 5**, her biri 1-80 karakter.
- Boş bırakılan seçenek alanları yok sayılır, kalanlar sayılır.
- Aynı ankette iki seçenek aynı olamaz (büyük/küçük harf ve baştaki/sondaki boşluk fark etmez).
- Anket yayınlandıktan sonra **düzenlenemez** (oy verilmiş soru değişmesin). Sahibi silebilir.
- Anketlerin süresi yoktur, hep açıktır.
- Bir üye 24 saatte en fazla 10 anket açabilir. Silinen anketler sayılmaz.
- Aynı seçenek kontrolü Türkçe harflere duyarlıdır: `IŞIK` ile `ışık` aynı sayılır.
- "Popüler" sıralaması son 7 günde alınan oy sayısına göredir, eşitlikte yeni olan üstte.
- Yöneticinin gizlediği anketi sahibi "Anketlerim"de "Yayından kaldırıldı" etiketiyle görür. Anketin bağlantısı sahibi dahil herkese 404 verir.

### Oy
- Her kişi bir ankette **bir kez** oy verir. Oy **değiştirilemez ve geri alınamaz**.
- Anket sahibi de kendi anketinde oy verebilir. Oy verene kadar kartında hem yüzdeler hem oy düğmeleri görünür.
- **Sonuçlar (yüzdeler) oy verdikten sonra görünür**, böylece oylar etkilenmez. Anket sahibi oy vermeden de görür. Toplam oy sayısı herkese her zaman görünür.
- Kimin neye oy verdiği hiçbir yerde gösterilmez.

### Bildirme (Faz 5)
- Misafirler dahil herkes bildirebilir. Hazır sebeplerden biri seçilir, isteğe bağlı kısa not eklenir.
- Kişi başına (üye veya `voter_id` çerezi) anket başına bir bildirim.
- Sahibi bildirilmiş bir anketi silerse anket herkesten kaybolur, ama yönetici kalıcı olarak silene kadar yönetim panelinde "Sahibi sildi" notuyla kalır.

### Üye olmayanın oyu
- İlk oyda tarayıcıya rastgele bir kimlik (UUID) içeren, imzalı ve `HttpOnly` bir çerez yazılır (`voter_id`, 1 yıl). Tekrar oy bununla engellenir.
- Kişi sonradan giriş yapar veya kayıt olursa bu çerezle verdiği oylar hesabına aktarılır. Aynı ankette hesabının zaten oyu varsa anonim oy silinir.
- **Bilinen ve kabul edilen sınır:** Çerezini silen, gizli sekme açan veya hesabından çıkan biri tekrar oy verebilir. Üyeliksiz oylamada bunu tamamen önlemek mümkün değildir. IP adresi ve cihaz parmak izi **kaydedilmez** (bkz. Deneme sınırları).

### Deneme sınırları
- Yanlış parola: aynı ağdan aynı hesaba 15 dakikada 5, aynı ağdan toplam 50. Site ve yönetim girişi ortak sayılır.
- Kayıt: ağ başına saatte 10. Misafir oyu: anket ve ağ başına saatte 30. Misafir bildirimi: ağ başına saatte 10. Oy ve bildirim sınırı üyelere uygulanmaz.
- IP ve e-posta yazılmaz; sayaçta yalnızca `SECRET_KEY` ile üretilmiş özet durur. Süresi dolan sayaçlar, yeni sayaç açılınca silinir.

---

## 5. Teknoloji

| Katman | Seçim | Not |
|---|---|---|
| Dil | Python 3.12 | `.python-version` dosyasıyla sabitle |
| Framework | Django 5.2 LTS | Nisan 2028'e kadar güvenlik desteği var |
| Veritabanı (yerel) | SQLite | Kurulum gerektirmez |
| Veritabanı (canlı) | Supabase Postgres | Yalnızca veritabanı olarak |
| Üyelik | Django auth | Supabase Auth kullanılmaz |
| Arayüz | Django template + düz CSS + düz JS | Aynı repo, build adımı yok |
| Yayın | Vercel | Django'yu `manage.py` üzerinden otomatik algılar |

**`requirements.txt`:**

```
Django>=5.2,<5.3
psycopg[binary]>=3.2,<4
django-environ>=0.12,<1
```

### Ortam değişkenleri

| Değişken | Yerel (`.env`) | Vercel |
|---|---|---|
| `SECRET_KEY` | herhangi bir değer | uzun, rastgele, yerelden farklı |
| `DEBUG` | `True` | `False` |
| `ALLOWED_HOSTS` | `localhost,127.0.0.1` | `.vercel.app` (varsa kendi alan adın) |
| `CSRF_TRUSTED_ORIGINS` | boş | `https://proje-adi.vercel.app` |
| `DATABASE_URL` | boş (SQLite kullanılır) | Supabase **Transaction pooler**, port `6543` |

### Supabase bağlantısı

İki farklı bağlantı adresi kullanılır. İkisi de Supabase panelindeki **Connect** düğmesinden alınır:

| Ne için | Bağlantı | Port | Nereye yazılır |
|---|---|---|---|
| Canlı uygulama | Transaction pooler | 6543 | Vercel ortam değişkeni |
| Migration ve `createsuperuser` | Session pooler | 5432 | Yereldeki `.env.production` |

Transaction pooler, prepared statement desteklemez. Django bunları varsayılan olarak kapalı tutar, **açma**. Sunucu taraflı cursor'ların da kapatılması gerekir:

```python
# config/settings.py
import os
from pathlib import Path

import environ
from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent

env = environ.Env(DEBUG=(bool, False))
# ENV_FILE=.env.production python manage.py migrate  -> canlı veritabanı
environ.Env.read_env(BASE_DIR / os.environ.get("ENV_FILE", ".env"))

DEBUG = env("DEBUG")
SECRET_KEY = env("SECRET_KEY")
ALLOWED_HOSTS = env.list("ALLOWED_HOSTS", default=[])
CSRF_TRUSTED_ORIGINS = env.list("CSRF_TRUSTED_ORIGINS", default=[])

if env("DATABASE_URL", default=""):
    DATABASES = {"default": env.db("DATABASE_URL")}
    DATABASES["default"].update(
        CONN_MAX_AGE=0,
        DISABLE_SERVER_SIDE_CURSORS=True,
    )
    DATABASES["default"].setdefault("OPTIONS", {})["sslmode"] = "require"
elif DEBUG:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }
else:
    raise ImproperlyConfigured("Canlı ortamda DATABASE_URL zorunludur.")
```

### ⚠️ Supabase Data API kapatılmalı

Supabase, `public` şemasındaki tabloları otomatik bir REST API üzerinden dışarı açabilir. Django'nun tabloları (e-postalar ve parola özetleri dahil) bu şemada durur. Uygulama bu API'yi kullanmadığı için **ilk canlı migration'dan önce Data API, Supabase proje ayarlarından kapatılmalıdır.**

---

## 6. Klasör yapısı

```
kararsizim/
├── CLAUDE.md               # Faz 0'da oluşturulur, kısa özet
├── docs/PROJE_PLANI.md     # bu dosya
├── manage.py
├── requirements.txt
├── .python-version
├── .env.example            # commit edilir, gerçek değer içermez
├── .gitignore
├── vercel.json             # Faz 5
├── config/                 # settings.py, urls.py, wsgi.py
├── accounts/               # User modeli, kayıt, giriş, çıkış
├── polls/                  # Poll, Option, Vote
│   ├── models.py
│   ├── forms.py
│   ├── services.py         # oy verme ve oy aktarma mantığı
│   ├── signals.py          # girişte anonim oyları aktar
│   ├── views.py
│   ├── urls.py
│   ├── admin.py
│   └── tests/
├── templates/
│   ├── base.html
│   ├── 404.html, 500.html
│   ├── accounts/           # login.html, signup.html
│   └── polls/              # list, detail, create, mine, _poll_card.html
└── static/
    ├── css/style.css
    ├── js/vote.js
    ├── js/poll_form.js
    ├── fonts/
    └── img/
```

`.gitignore` en az şunları içerir: `.env*` (`!.env.example` hariç), `.venv/`, `db.sqlite3`, `staticfiles/`, `__pycache__/`, `.vercel/`, `.idea/`.

---

## 7. Veri modeli

```
User 1 ──── n Poll 1 ──── n Option
  │              │             │
  └──── n Vote n ┘             │
             └──── n ──────────┘
```

> Özel `User` modeli **ilk migration'dan önce** tanımlanmalıdır. Sonradan değiştirmek çok zahmetlidir.

```python
# accounts/models.py
from django.contrib.auth.models import AbstractUser
from django.core.validators import RegexValidator
from django.db import models


class User(AbstractUser):
    email = models.EmailField("e-posta", unique=True)
    username = models.CharField(
        "kullanıcı adı",
        max_length=20,
        unique=True,
        validators=[
            RegexValidator(
                r"^[a-z0-9_]{3,20}\Z",
                "3-20 karakter; yalnızca küçük harf (a-z), rakam ve _ kullanabilirsin.",
            )
        ],
        error_messages={"unique": "Bu kullanıcı adı alınmış."},
    )

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["username"]

    def save(self, *args, **kwargs):
        self.email = self.email.lower()
        self.username = self.username.lower()
        super().save(*args, **kwargs)
```

```python
# polls/models.py
from django.conf import settings
from django.db import models
from django.db.models import Q


class Poll(models.Model):
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="polls"
    )
    question = models.CharField("soru", max_length=200)
    description = models.TextField("açıklama", max_length=500, blank=True)
    is_hidden = models.BooleanField("gizli", default=False)  # moderasyon
    deleted_at = models.DateTimeField("sahibi sildi", null=True, blank=True, editable=False)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return self.question


class Option(models.Model):
    poll = models.ForeignKey(Poll, on_delete=models.CASCADE, related_name="options")
    text = models.CharField("seçenek", max_length=80)
    position = models.PositiveSmallIntegerField()

    class Meta:
        ordering = ["position"]
        constraints = [
            models.UniqueConstraint(
                fields=["poll", "position"], name="unique_option_position"
            )
        ]

    def __str__(self):
        return self.text


class Vote(models.Model):
    poll = models.ForeignKey(Poll, on_delete=models.CASCADE, related_name="votes")
    option = models.ForeignKey(Option, on_delete=models.CASCADE, related_name="votes")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="votes",
        null=True,
        blank=True,
    )
    voter_key = models.CharField(max_length=36, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["poll", "user"],
                condition=Q(user__isnull=False),
                name="one_vote_per_user",
            ),
            models.UniqueConstraint(
                fields=["poll", "voter_key"],
                condition=~Q(voter_key=""),
                name="one_vote_per_anonymous",
            ),
            # Oy ya bir üyeye ya da bir çerez kimliğine aittir, ikisine birden değil.
            models.CheckConstraint(
                condition=(
                    Q(user__isnull=False, voter_key="")
                    | (Q(user__isnull=True) & ~Q(voter_key=""))
                ),
                name="vote_has_one_owner",
            ),
        ]
```

**Uygulama notları**

- Tek oy kuralını **veritabanı kısıtı** garanti eder. Oyu `transaction.atomic()` içinde kaydet ve `IntegrityError` yakala. Böylece çift tıklama ikinci oy üretmez.
- Seçeneği her zaman ankete bağlı olarak getir (`poll.options` içinden). Başka anketin seçeneğine oy verilememeli.
- Oy sayıları ayrı bir alanda tutulmaz, `Count` ile hesaplanır.
- Akışta `select_related("author")` ve `prefetch_related` kullan. Sorgu sayısı anket sayısıyla artmamalı.
- Herkese açık tüm sorgular `is_hidden=False` ve `deleted_at=None` ile süzülür (`visible()`).
- `accounts.RateLimit` (`key`, `count`, `expires_at`) deneme sayaçlarını tutar.

---

## 8. Sayfalar ve URL'ler

| URL | Yöntem | Erişim | İçerik |
|---|---|---|---|
| `/` | GET | Herkes | Anket akışı. `?sira=yeni` (varsayılan) veya `?sira=populer`, sayfa başına 20 |
| `/anket/yeni/` | GET, POST | Üye | Anket oluşturma formu |
| `/anket/<id>/` | GET | Herkes | Tek anket, paylaşılabilir bağlantı |
| `/anket/<id>/oy/` | POST | Herkes | Oy ver |
| `/anket/<id>/sil/` | POST | Sahibi | Onay sonrası sil. Başkası denerse 404 |
| `/anket/<id>/bildir/` | GET, POST | Herkes | Anketi bildir |
| `/anketlerim/` | GET | Üye | Kendi anketlerim |
| `/kayit/` | GET, POST | Misafir | Kayıt. Başarılıysa otomatik giriş |
| `/giris/` | GET, POST | Misafir | Giriş |
| `/cikis/` | POST | Üye | Çıkış |
| `/yonetim/` | - | Yönetici | Django admin |

**Oy verme akışı**

1. Her seçenek, bir `<form method="post">` içindeki gönder düğmesidir.
2. `vote.js` gönderimi yakalar ve `fetch` ile, `X-Requested-With: fetch` başlığını ekleyerek yollar.
3. Sunucu bu başlığı görürse güncel `_poll_card.html` parçasını döndürür, JS kartı değiştirir. Görmezse anket sayfasına yönlendirir.
4. Daha önce oy verilmişse hata sayfası yerine sonuçları gösteren kart ve "Bu ankette zaten oy verdin." mesajı döner.

**Misafir anket oluşturmak isterse:** "Anket sor" düğmesi herkese görünür. Misafir `/kayit/?next=/anket/yeni/` adresine gider, kayıttan sonra forma döner. `next` değeri `url_has_allowed_host_and_scheme` ile doğrulanır. Giriş ve kayıt sayfaları birbirine bağlantı verirken `next` korunur.

---

## 9. Tasarım

**His:** Açık, ferah, enerjik. Renkler seçeneklerden gelir, sayfanın geri kalanı sakindir. Kurumsal panel veya şablon site gibi görünmemeli.

**İmza öğe:** Her seçeneğin kendi rengi vardır. Oy verince satır o renkle yüzdesi kadar dolar. Uygulamanın akılda kalan anı budur, diğer animasyonları az tut.

```css
:root {
  --bg: #CFD8FF;
  --surface: #FFFFFF;
  --ink: #1B1B3A;
  --ink-soft: #5A5A7A;
  --line: #E1E5F5;
  --primary: #3B3BFF;      /* düğme, bağlantı; üstünde beyaz yazı */
  --danger: #C62839;

  /* seçenek renkleri: canlı ton işaret için, açık ton dolgu için */
  --opt-1: #FF5C5C;  --opt-1-soft: #FFD6D6;
  --opt-2: #00B8A9;  --opt-2-soft: #BDF0EA;
  --opt-3: #FFC53D;  --opt-3-soft: #FFEDBD;
  --opt-4: #3D7BFF;  --opt-4-soft: #CFDEFF;
  --opt-5: #FF5FA2;  --opt-5-soft: #FFD3E5;

  --radius: 18px;
}
```

- **Yazı:** Başlıklar `Bricolage Grotesque`, metin `Figtree`. Dosyalar `static/fonts/` içinden sunulur, Google sunucularına istek atılmaz (ziyaretçi IP'si paylaşılmasın). Türkçe karakterlerin (ğ, ş, ı, İ) doğru göründüğünü kontrol et.
- **Metin rengi:** Seçenek yazıları her zaman `--ink`. Canlı seçenek renklerinin üstüne yazı koyma.
- **Yerleşim:** Önce telefon (360 px). Tek sütun akış, en fazla 640 px genişlik.
- **Kart:** Üstte `@kullaniciadi` ve "3 saat önce", altında büyük soru, seçenekler, en altta toplam oy ve paylaş düğmesi.
- **Oy sonrası:** Dolgu, yüzde ve seçilen seçenekte ✓ işareti. Bilgi yalnızca renkle verilmez.
- **Dokunma alanı:** Seçenekler ve düğmeler en az 48 px yükseklikte.
- **Erişilebilirlik:** `<html lang="tr">`, görünür klavye odağı, etiketli form alanları, `prefers-reduced-motion` desteği.

**Metin tonu:** Samimi, kısa, "sen" dili.

| Yer | Metin |
|---|---|
| Ana sayfa başlığı | Kararsız mısın? Bırak kalabalık karar versin. |
| Ana düğme | Anket sor |
| Form gönder | Yayınla |
| Boş akış | Henüz anket yok. İlk kararsız sen ol! |
| Boş "Anketlerim" | Henüz bir şey sormadın. |
| Silme onayı | Bu anket ve tüm oyları silinecek. Geri alınamaz. |
| 404 | Bu sayfayı bulamadık. |

---

## 10. Fazlar

| Faz | Sonuç |
|---|---|
| 0 | Proje iskeleti yerelde çalışıyor |
| 1 | Kayıt, giriş, çıkış |
| 2 | Anket oluşturma ve listeleme |
| 3 | Oy verme ve sonuçlar |
| 4 | Arayüzün son hali |
| 5 | Güvenlik, moderasyon ve yayın |

---

### Faz 0: İskelet

- [x] Git deposu, sanal ortam, `requirements.txt`, `.python-version`, `.gitignore`
- [x] `config` projesi, `accounts` ve `polls` uygulamaları
- [x] Bölüm 5'teki ayarlar, `.env` ve `.env.example`
- [x] `LANGUAGE_CODE = "tr"`, `TIME_ZONE = "Europe/Istanbul"`, `USE_TZ = True`
- [x] `STATIC_URL = "/static/"`, `STATICFILES_DIRS`, `STATIC_ROOT = BASE_DIR / "staticfiles"`
- [x] Özel `User` modeli, `AUTH_USER_MODEL`, ilk migration, admin kaydı
- [x] `base.html`, tasarım değişkenlerini içeren `style.css`, geçici ana sayfa
- [x] `CLAUDE.md`: 40 satırı geçmeyen özet (komutlar, temel kurallar, bu dosyaya yönlendirme)

**Kontrol listesi**
- `python manage.py runserver` sonrası `localhost:8000` açılıyor
- `/yonetim/` adresine oluşturulan yönetici hesabıyla girilebiliyor

**Prompt**

```
docs/PROJE_PLANI.md dosyasının tamamını oku. Yalnızca Faz 0'ı uygula. Önce kısa bir
uygulama planı göster, sonra yap. Bittiğinde faz sonu rutinini uygula ve dur.
```

---

### Faz 1: Üyelik

- [x] Kayıt formu: e-posta, kullanıcı adı, parola, parola tekrar
- [x] Bölüm 4'teki kullanıcı adı ve e-posta kuralları, ayrılmış adlar
- [x] E-posta ile giriş (büyük/küçük harf fark etmez), POST ile çıkış
- [x] Güvenli `next` yönlendirmesi
- [x] Üst menü: misafirde "Giriş yap" ve "Kayıt ol", üyede `@kullaniciadi` ve "Çıkış"
- [x] Türkçe ve anlaşılır hata mesajları

**Testler:** başarılı kayıt, aynı e-posta veya kullanıcı adı, `Ali` alınmışken `ali`, `a@b.com` gibi geçersiz ad, ayrılmış ad, farklı harf büyüklüğüyle giriş, dış siteye `next`.

**Kontrol listesi**
- Kayıt olunca otomatik giriş yapılıyor
- Hatalı formda parola dışındaki alanlar dolu kalıyor

**Prompt**

```
docs/PROJE_PLANI.md dosyasını oku. Faz 0 tamamlandı. Yalnızca Faz 1'i (Üyelik) uygula.
Bölüm 4'teki üyelik kurallarını testlerle doğrula. Bittiğinde faz sonu rutinini
uygula ve dur.
```

---

### Faz 2: Anketler

- [x] `Poll`, `Option`, `Vote` modelleri ve migration
- [x] Anket oluşturma: 2 seçenek alanıyla açılır, "Seçenek ekle" ile 5'e kadar çıkar, 2'nin altına inmez
- [x] JavaScript kapalıysa 5 alanın tamamı görünür
- [x] Bölüm 4'teki anket kuralları, anket ve seçenekler tek `transaction` içinde kaydedilir
- [x] Ana sayfa akışı (yeni ve popüler), sayfalama, tek anket sayfası
- [x] "Anketlerim" sayfası ve onaylı silme
- [x] Admin'de anketler ve seçenekler

**Testler:** 1 ve 6 seçenek reddi, 2 ve 5 kabulü, tekrar eden seçenek, boş alanların yok sayılması, 24 saatte 11. anket, misafirin yönlendirilmesi, başkasının anketini silememe, akış HTML'inde e-posta bulunmaması, akış sorgu sayısının sabit kalması.

**Kontrol listesi**
- Hatalı formda yazılan seçenekler kaybolmuyor
- Misafir akışı ve anket sayfasını görebiliyor

**Prompt**

```
docs/PROJE_PLANI.md dosyasını oku. Faz 0 ve 1 tamamlandı. Yalnızca Faz 2'yi (Anketler)
uygula. Oy verme henüz yok, seçenekleri sadece göster. Bittiğinde faz sonu rutinini
uygula ve dur.
```

---

### Faz 3: Oylama

- [x] `polls/services.py`: oy verme ve anonim oyları hesaba aktarma
- [x] İmzalı `voter_id` çerezi: `HttpOnly`, `SameSite=Lax`, canlıda `Secure`, 1 yıl
- [x] `user_logged_in` sinyaliyle anonim oyların aktarılması
- [x] `_poll_card.html`: oy öncesi ve sonrası durumlar, akışta ve anket sayfasında aynı parça
- [x] `vote.js`: sayfa yenilenmeden oy, istek sürerken düğmeler kilitli, bağlantı hatasında mesaj
- [x] Yüzdeler: tam sayıya yuvarlanır, 0 oyda bölme hatası olmaz

**Testler:** üye ve misafir oyu, ikisinin de ikinci oyunun reddi, başka anketin seçeneği, oy öncesi yanıtta yüzdelerin bulunmaması, anket sahibinin sonuçları görmesi, giriş sonrası aktarma, çakışan oyda anonim olanın silinmesi, bozulmuş çerez, gizli ankete oy verememe, GET ile oy verilememesi.

**Kontrol listesi**
- Misafir olarak oy ver, sayfayı yenile: sonuç hâlâ görünüyor
- Gizli sekmede farklı bir kişi gibi oy ver: sayılar artıyor
- JavaScript'i kapat: oy hâlâ çalışıyor

**Prompt**

```
docs/PROJE_PLANI.md dosyasını oku. Faz 0-2 tamamlandı. Yalnızca Faz 3'ü (Oylama) uygula.
Bölüm 4'teki oy kurallarına ve Bölüm 8'deki oy verme akışına birebir uy. Bittiğinde
faz sonu rutinini uygula ve dur.
```

---

### Faz 4: Arayüz

- [x] Bölüm 9'daki tasarımın tüm sayfalara uygulanması, yazı tipi dosyalarının eklenmesi
- [x] Oy sonrası renkli dolgu animasyonu
- [x] Paylaş düğmesi: telefonda `navigator.share`, yoksa bağlantıyı kopyala
- [x] Boş durumlar, başarı ve hata mesajları, 404 ve 500 sayfaları
- [x] Favicon, sayfa başlıkları, paylaşım için Open Graph başlık ve açıklaması
- [x] Örnek veri komutu: `python manage.py seed_demo` (yalnızca `DEBUG=True` iken çalışır)

**Kontrol listesi**
- 360 px, 768 px ve 1280 px genişlikte taşma yok
- 200 karakterlik soru ve 80 karakterlik seçenek düzeni bozmuyor
- Yalnızca klavyeyle anket oluşturulup oy verilebiliyor

**Prompt**

```
docs/PROJE_PLANI.md dosyasını oku. Faz 0-3 tamamlandı. Yalnızca Faz 4'ü (Arayüz) uygula.
İş mantığını değiştirme. Önce ana sayfa ve anket kartını bitirip bana göster,
onayımdan sonra diğer sayfalara geç. Bittiğinde faz sonu rutinini uygula ve dur.
```

---

### Faz 5: Güvenlik, moderasyon ve yayın

**Claude Code'un yapacakları**

- [x] Bildirme (kurallar Bölüm 4'te): `Report` modeli (anket, sebep, not, bildiren, tarih), her ankette "Bildir" bağlantısı, admin'de liste
- [x] Admin'de tek tıkla anketi gizleme (`is_hidden`)
- [x] Kayıt formuna görünmez tuzak alan (honeypot)
- [x] Canlı ayarlar (`DEBUG=False` iken): `SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")`, güvenli oturum ve CSRF çerezleri, `ManifestStaticFilesStorage`
- [x] Hataların konsola loglanması (Vercel loglarında görünsün)
- [x] `vercel.json`: fonksiyon bölgesi veritabanına yakın olsun

```json
{
  "$schema": "https://openapi.vercel.sh/vercel.json",
  "regions": ["fra1"]
}
```

`builds`, `routes` veya `build_files.sh` **ekleme**. İnternetteki eski rehberler bunları önerir ama Vercel artık Django'yu kendisi algılar ve `STATIC_ROOT` tanımlıysa `collectstatic` komutunu kendisi çalıştırır.

**Senin yapacakların (sırayla)**

1. [x] GitHub'da özel (private) bir repo aç, kodu gönder.
2. [x] Supabase'de proje oluştur, bölge olarak **Frankfurt (eu-central-1)** seç, veritabanı parolasını sakla.
3. [x] Supabase proje ayarlarından **Data API'yi kapat** (sebebi Bölüm 5'te).
4. [x] Yerelde `.env.production` oluştur: `DATABASE_URL` olarak **Session pooler (5432)** adresini, `SECRET_KEY` olarak canlıda kullanacağın değeri yaz. Bu dosya commit edilmez, içeriğini Claude'a yapıştırma.
5. [x] Canlı tabloları ve yönetici hesabını oluştur:
   ```bash
   ENV_FILE=.env.production python manage.py migrate
   ENV_FILE=.env.production python manage.py createsuperuser
   ```
6. [x] Vercel'de repoyu içe aktar. **Deploy'a basmadan önce** Bölüm 5'teki ortam değişkenlerini gir (`DATABASE_URL` için **Transaction pooler, 6543**).
7. [x] Yayınla. Adres belli olunca `CSRF_TRUSTED_ORIGINS` değerini düzelt ve yeniden yayınla.

> Parolada `@`, `#`, `/` gibi karakterler varsa `DATABASE_URL` içinde URL kodlaması gerekir. En kolayı yalnızca harf ve rakamdan oluşan uzun bir parola üretmektir.

> Sonraki her model değişikliğinde sıra: önce canlı migration (5. adımdaki ilk komut), sonra kodu gönder.

> Data API kapalı olsa da ikinci kilit olarak tüm canlı tablolarda RLS açıktır (Django tablo sahibi olduğu için etkilenmez). Yeni tablo eklenince canlı migration'dan sonra onda da aç: `ALTER TABLE public.<tablo> ENABLE ROW LEVEL SECURITY;`

> Canlı adres: https://kararsizim-nu-amber.vercel.app. `main` dalına gönderilen her kod kendiliğinden yayınlanır.

**Kontrol listesi (canlı adreste)**
- CSS yükleniyor, `/yonetim/` düzgün görünüyor
- Kayıt, anket oluşturma, misafir oyu ve silme çalışıyor
- Olmayan bir adres hata detayı göstermeden 404 sayfasını açıyor
- `ENV_FILE=.env.production python manage.py check --deploy` çıktısı gözden geçirildi

**Prompt**

```
docs/PROJE_PLANI.md dosyasını oku. Faz 0-4 tamamlandı. Yalnızca Faz 5'te "Claude Code'un
yapacakları" bölümünü uygula. Canlı veritabanına bağlanma ve .env.production dosyasını
okuma. Sonra "Senin yapacakların" adımlarında bana sırayla rehberlik et, her adımdan
sonra onayımı bekle.
```

---

## 11. Prototip sonrası

Şimdi yapılmayacak, önem sırasına göre:

1. **Geniş kitleye açmadan önce:** Gizlilik/KVKK aydınlatma metni, kullanım koşulları, hesap silme. E-posta toplandığı ve kitle genç olduğu için bu adımı atlama, metinler için hukuki destek al.
2. **E-posta servisi:** Parola sıfırlama ve e-posta doğrulama. O zamana kadar parolasını unutanlara yönetici, admin üzerinden yeni parola verir.
3. **Kötüye kullanım önlemleri:** Giriş, kayıt ve oy için hız sınırı, uygunsuz kelime filtresi, gerekirse CAPTCHA.
4. **Ürün:** Kategoriler, arama, anket süresi, "Sonunda ne yaptın?" güncellemesi, görselli seçenekler.
5. **Paylaşım:** Anket başına otomatik üretilen paylaşım görseli.
6. **Altyapı:** Kendi alan adı, hata izleme, yedekleme. Vercel ve Supabase ücretsiz plan sınırlarını (ticari kullanım ve hareketsiz projelerin duraklatılması dahil) kontrol et.
