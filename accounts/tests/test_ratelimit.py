from datetime import timedelta
from threading import Thread
from unittest import mock

from django.contrib.auth import get_user_model
from django.db import connection
from django.test import (
    RequestFactory, SimpleTestCase, TestCase, TransactionTestCase, override_settings,
    skipUnlessDBFeature,
)
from django.utils import timezone

from accounts import ratelimit
from accounts.models import RateLimit

User = get_user_model()

PASSWORD = "mor-kedi-42"
EMAIL = "ali@ornek.com"
LIMIT_MESSAGE = "Çok fazla deneme yapıldı"


def later(**kwargs):
    return mock.patch("accounts.ratelimit.timezone.now", return_value=timezone.now() + timedelta(**kwargs))


class LoginLimitTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.ali = User.objects.create_user("ali", EMAIL, PASSWORD, is_staff=True)

    def login(self, password=PASSWORD, email=EMAIL, url="/giris/", ip="1.2.3.4"):
        data = {"username": email, "password": password}
        return self.client.post(url, data, REMOTE_ADDR=ip)

    def test_blocks_correct_password_after_five_failures(self):
        for _ in range(5):
            self.assertNotContains(self.login("yanlis"), LIMIT_MESSAGE)
        self.assertContains(self.login(), LIMIT_MESSAGE)
        self.assertContains(self.login(email=EMAIL.upper()), LIMIT_MESSAGE)
        with later(minutes=16):
            self.assertEqual(self.login().status_code, 302)

    def test_admin_login_shares_the_limit(self):
        for _ in range(5):
            self.login("yanlis", url="/yonetim/login/")
        self.assertContains(self.login(url="/yonetim/login/"), LIMIT_MESSAGE)
        self.assertContains(self.login(), LIMIT_MESSAGE)

    def test_attacker_does_not_lock_out_owner_on_another_network(self):
        for _ in range(6):
            self.login("yanlis")
        self.assertEqual(self.login(ip="5.6.7.8").status_code, 302)

    def test_success_clears_failures(self):
        for _ in range(3):
            for _ in range(4):
                self.login("yanlis")
            self.assertEqual(self.login().status_code, 302)
            self.client.logout()

    def test_many_accounts_from_one_network(self):
        with mock.patch.dict(ratelimit.LIMITS, {"login_ip": (3, timedelta(minutes=15))}):
            for n in range(3):
                self.login("yanlis", email=f"u{n}@ornek.com")
            self.assertContains(self.login(), LIMIT_MESSAGE)

    def test_stores_no_personal_data(self):
        self.login("yanlis")
        for row in RateLimit.objects.all():
            self.assertRegex(row.key, r"^[0-9a-f]{64}$")

    def test_expired_rows_are_deleted(self):
        self.login("yanlis")
        with later(minutes=16):
            self.login("yanlis", email="veli@ornek.com", ip="5.6.7.8")
        self.assertEqual(RateLimit.objects.count(), 2)


class SignupLimitTests(TestCase):
    def signup(self, n, **extra):
        return self.client_class().post(
            "/kayit/",
            {"email": f"u{n}@ornek.com", "username": f"uye_{n}",
             "password1": PASSWORD, "password2": PASSWORD},
            **extra,
        )

    def test_signup_limit(self):
        for n in range(10):
            self.assertEqual(self.signup(n).status_code, 302)
        self.assertContains(self.signup(10), "çok fazla hesap açıldı")
        self.assertEqual(User.objects.count(), 10)
        self.assertEqual(self.signup(11, REMOTE_ADDR="5.6.7.8").status_code, 302)


class ClientNetworkTests(SimpleTestCase):
    def network(self, **meta):
        return ratelimit.client_network(RequestFactory().get("/", **meta))

    def test_addresses(self):
        self.assertEqual(self.network(REMOTE_ADDR="1.2.3.4"), "1.2.3.4")
        self.assertEqual(
            self.network(REMOTE_ADDR="2001:db8:1:2:aaaa::1"),
            self.network(REMOTE_ADDR="2001:db8:1:2:bbbb::9"),
        )
        self.assertEqual(self.network(REMOTE_ADDR="::ffff:1.2.3.4"), "1.2.3.4")
        self.assertEqual(self.network(REMOTE_ADDR="bozuk"), "unknown")

    @override_settings(CLIENT_IP_HEADER="HTTP_X_VERCEL_FORWARDED_FOR")
    def test_uses_configured_header_only(self):
        meta = {"REMOTE_ADDR": "127.0.0.1", "HTTP_X_FORWARDED_FOR": "9.9.9.9"}
        self.assertEqual(self.network(**meta, HTTP_X_VERCEL_FORWARDED_FOR="1.2.3.4"), "1.2.3.4")
        self.assertEqual(self.network(**meta), "127.0.0.1")


class ConcurrencyTests(TransactionTestCase):
    @skipUnlessDBFeature("has_select_for_update")
    def test_parallel_hits_do_not_exceed_limit(self):
        results = []

        def run():
            results.append(ratelimit.hit("login_account", "ayni"))
            connection.close()

        threads = [Thread(target=run) for _ in range(12)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual(sorted(results), [False] * 7 + [True] * 5)
