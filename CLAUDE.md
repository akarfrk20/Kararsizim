# kararsızım

Kararsız kalınan konuların anketle sorulduğu Django uygulaması.
**Tek doğruluk kaynağı: `docs/PROJE_PLANI.md`.** Her fazdan önce oku.

## Komutlar

```bash
source .venv/bin/activate          # Python 3.12
python manage.py runserver         # http://localhost:8000
python manage.py check
python manage.py makemigrations --check
python manage.py test
```

## Kurallar

- Yalnızca istenen fazı yap, sonunda faz sonu rutinini (Bölüm 2) uygula ve dur.
- Basit tut: React/Vue, Tailwind, npm, DRF, Celery, Redis, Docker, Supabase Auth/JS yok. Yeni paket için önce sor.
- Arayüz, hata mesajları ve URL'ler Türkçe ("sen" dili); kod ve dosya adları İngilizce.
- İş kuralları sunucuda doğrulanır; JavaScript kapalıyken de kayıt, anket ve oy çalışır.
- E-posta hiçbir herkese açık sayfada, HTML'de veya JSON'da yer almaz.
- Gizli bilgiler koda, commit'e, loga yazılmaz. `.env.production` okunmaz.
- Canlı veritabanında migration için önce kullanıcıdan onay al.

## Yapı

- `config/` ayarlar ve kök URL'ler
- `accounts/` özel `User` modeli (e-posta ile giriş), üyelik
- `polls/` anket, seçenek, oy
- `templates/`, `static/` arayüz (build adımı yok)
