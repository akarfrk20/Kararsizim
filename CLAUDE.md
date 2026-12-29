# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

**kararsızım**: kararsız kalınan konuların anketle sorulduğu Django 5.2 uygulaması.
Tek doğruluk kaynağı `docs/PROJE_PLANI.md`: iş kuralları Bölüm 4, veri modeli 7, URL'ler 8, tasarım 9, fazlar ve ilerleme (`[x]`) 10. Her fazdan önce oku.

## Komutlar

```bash
source .venv/bin/activate                # Python 3.12; ilk kurulumda .env.example -> .env
python manage.py runserver               # http://localhost:8000
python manage.py seed_demo               # örnek anketler, yalnızca DEBUG=True
python manage.py check
python manage.py makemigrations --check
python manage.py test                    # tümü
python manage.py test accounts.tests.test_setup.SetupTests.test_home_page_opens   # tek test
```

## Çalışma biçimi

- Yalnızca istenen fazı yap; sonunda faz sonu rutinini (Bölüm 2: kontroller, `[x]`, commit, özet) uygula ve dur.
- React/Vue, Tailwind, npm, DRF, Celery, Redis, Docker, Supabase Auth/JS kullanılmaz. Yeni paket için önce sor.
- Arayüz, hata mesajları ve URL'ler Türkçe ("sen" dili); kod ve dosya adları İngilizce.
- `.env.production` okunmaz. Canlı veritabanında migration için önce kullanıcıdan onay al.

## Mimari

- **Ayarlar:** `config/settings.py` değerleri `.env`'den alır; `ENV_FILE` başka dosya seçer (`ENV_FILE=.env.production` canlı veritabanına bağlanır). `DATABASE_URL` boşsa ve `DEBUG=True` ise SQLite, doluysa Supabase Postgres kullanılır. Pooler yüzünden sunucu taraflı cursor kapalıdır, prepared statement açılmaz.
- **Üyelik:** `accounts.User` e-postayla giriş yapar (`USERNAME_FIELD = "email"`). E-posta ve kullanıcı adı `save()` içinde küçültülür; `update()` ve `bulk_create()` bunu atlar.
- **Anketler:** Yazma işlemleri `polls/services.py`'de. Herkese açık her sorgu `Poll.objects.visible()` ile başlar (gizlenen anketleri eler). Kart gösteren her görünüm sorguya `.for_cards()` ekler ve sonucu `services.prepare_cards(polls, request)`'ten geçirir; yüzdeler yalnızca orada, sonucu görebilecek kişi için hesaplanır.
- **Oylar:** Tek oy kuralını `Vote` üzerindeki veritabanı kısıtları sağlar. Oy ya üyeye ya imzalı `voter_id` çerezine aittir; girişte `polls/signals.py` çerez oylarını hesaba aktarır. `vote.js` aynı URL'ye `X-Requested-With: fetch` ile gönderir ve dönen `_poll_card.html` parçasını yerine koyar.
- **Moderasyon:** `/anket/<id>/bildir/` bir `Report` kaydı açar (kişi başına bir). Yönetim panelindeki "Gizle" düğmesi (`polls/admin.py`) `Poll.is_hidden` değerini değiştirir.
- **Sınırlar:** Giriş, kayıt, misafir oyu ve bildirimi `accounts/ratelimit.py` sayar; IP ve e-posta yalnızca özet olarak durur. Bildirilmiş anket silinince `Poll.deleted_at` dolar, kayıt kalır.
- **CSP:** `config/middleware.py` satır içi `<script>` ve dış kaynaklı dosyaları engeller; JavaScript'i `static/js/` altına koy.
- **Canlı:** Vercel + Supabase. `DEBUG=False` ayarları `config/settings.py` sonundadır; statik dosyalar manifestlidir, bu yüzden şablonlarda her zaman `{% static %}` kullan. Model değişikliğinde önce canlı migration, sonra push.
- **Arayüz:** Sunucuda işlenen `templates/` ve `static/`, build adımı yok. JavaScript yalnızca iyileştirmedir: kayıt, anket ve oy onsuz da çalışmalı, kurallar sunucuda doğrulanmalı.
- **Gizlilik:** E-posta hiçbir herkese açık sayfada, HTML'de veya JSON'da yer almaz; yalnızca `@kullaniciadi` görünür.
