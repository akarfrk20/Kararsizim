from django.contrib.auth import get_user_model
from django.test import TestCase

User = get_user_model()

PASSWORD = "mor-kedi-42"


class AuthTestCase(TestCase):
    def assertLoggedIn(self):
        self.assertIn("_auth_user_id", self.client.session)

    def assertLoggedOut(self):
        self.assertNotIn("_auth_user_id", self.client.session)


class SignupTests(AuthTestCase):
    def signup(self, query="", **changes):
        data = {
            "email": "yeni@ornek.com",
            "username": "yeni_uye",
            "password1": PASSWORD,
            "password2": PASSWORD,
        }
        return self.client.post(f"/kayit/{query}", data | changes)

    def assertRejected(self, response, field, message):
        self.assertEqual(response.status_code, 200)
        self.assertFormError(response.context["form"], field, message)
        self.assertLoggedOut()

    def test_signup_creates_user_and_logs_in(self):
        self.assertRedirects(self.signup(), "/")
        self.assertLoggedIn()
        self.assertTrue(User.objects.get(username="yeni_uye").check_password(PASSWORD))

    def test_email_and_username_are_lowercased(self):
        self.signup(email="Yeni@Ornek.COM", username="Yeni_Uye")
        self.assertTrue(User.objects.filter(email="yeni@ornek.com", username="yeni_uye").exists())

    def test_taken_email_in_other_case(self):
        User.objects.create_user("eski", "yeni@ornek.com", PASSWORD)
        response = self.signup(email="YENI@ornek.com")
        self.assertRejected(response, "email", "Bu e-posta ile açılmış bir hesap var.")

    def test_taken_username_in_other_case(self):
        User.objects.create_user("ali", "ali@ornek.com", PASSWORD)
        for username in ("ali", "Ali"):
            with self.subTest(username=username):
                response = self.signup(username=username)
                self.assertRejected(response, "username", "Bu kullanıcı adı alınmış.")

    def test_invalid_usernames(self):
        for username in ("a@b.com", "ab", "a" * 21, "ayşe", "İpek", "a b c", "a-b-c", ""):
            with self.subTest(username=username):
                response = self.signup(username=username)
                self.assertEqual(response.status_code, 200)
                self.assertIn("username", response.context["form"].errors)
        self.assertFalse(User.objects.exists())

    def test_username_length_limits_are_accepted(self):
        for username in ("abc", "a" * 20):
            with self.subTest(username=username):
                self.assertRedirects(
                    self.signup(username=username, email=f"{username}@ornek.com"), "/"
                )
                self.client.logout()

    def test_reserved_usernames(self):
        for username in ("admin", "Yonetici", "moderator", "destek", "KARARSIZIM"):
            with self.subTest(username=username):
                response = self.signup(username=username)
                self.assertRejected(response, "username", "Bu kullanıcı adı kullanılamaz.")

    def test_password_mismatch(self):
        response = self.signup(password2="baska-parola-7")
        self.assertRejected(response, "password2", "Parolalar birbiriyle aynı değil.")

    def test_weak_password(self):
        response = self.signup(password1="12345678", password2="12345678")
        self.assertIn("password2", response.context["form"].errors)
        self.assertFalse(User.objects.exists())

    def test_invalid_form_keeps_fields_except_password(self):
        response = self.signup(password2="baska-parola-7")
        self.assertContains(response, 'value="yeni@ornek.com"')
        self.assertContains(response, 'value="yeni_uye"')
        self.assertNotContains(response, PASSWORD)

    def test_next(self):
        self.assertRedirects(
            self.signup("?next=/yonetim/"), "/yonetim/", fetch_redirect_response=False
        )

    def test_external_next_is_ignored(self):
        self.assertRedirects(self.signup("?next=https://kotu.example/"), "/")


class LoginTests(AuthTestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user("ali", "ali@ornek.com", PASSWORD)

    def login(self, query="", email="ali@ornek.com", password=PASSWORD):
        return self.client.post(f"/giris/{query}", {"username": email, "password": password})

    def test_login_ignores_email_case(self):
        for email in ("ali@ornek.com", "ALI@Ornek.com"):
            with self.subTest(email=email):
                self.assertRedirects(self.login(email=email), "/")
                self.assertLoggedIn()
                self.client.logout()

    def test_username_is_not_accepted_for_login(self):
        self.assertEqual(self.login(email="ali").status_code, 200)
        self.assertLoggedOut()

    def test_unknown_email_and_wrong_password_look_the_same(self):
        for attempt in ({"password": "yanlis"}, {"email": "yok@ornek.com"}):
            with self.subTest(attempt):
                response = self.login(**attempt)
                self.assertFormError(
                    response.context["form"], None, "E-posta veya parola hatalı."
                )
        self.assertLoggedOut()

    def test_safe_next(self):
        self.assertRedirects(
            self.login("?next=/yonetim/"), "/yonetim/", fetch_redirect_response=False
        )

    def test_unsafe_next_is_ignored(self):
        for url in ("https://kotu.example/", "//kotu.example", "javascript:alert(1)", "/giris/"):
            with self.subTest(url=url):
                self.assertRedirects(self.login(f"?next={url}"), "/")
                self.client.logout()

    def test_pages_link_to_each_other_with_next(self):
        self.assertContains(self.client.get("/giris/?next=/a/%3Fb=1"), "/kayit/?next=/a/%3Fb%3D1")
        self.assertContains(self.client.get("/kayit/?next=/a/%3Fb=1"), "/giris/?next=/a/%3Fb%3D1")
        self.assertNotContains(self.client.get("/kayit/?next=https://kotu.example/"), "kotu")

    def test_member_is_redirected_from_guest_pages(self):
        self.client.force_login(self.user)
        for url in ("/giris/", "/kayit/", "/giris/?next=/giris/", "/kayit/?next=/kayit/"):
            with self.subTest(url=url):
                self.assertRedirects(self.client.get(url), "/")


class MenuAndLogoutTests(AuthTestCase):
    def setUp(self):
        self.user = User.objects.create_user("ali", "ali@ornek.com", PASSWORD)

    def test_guest_menu(self):
        response = self.client.get("/")
        self.assertContains(response, "Giriş yap")
        self.assertContains(response, "Kayıt ol")
        self.assertNotContains(response, "Çıkış")

    def test_member_menu_shows_username_not_email(self):
        self.client.force_login(self.user)
        response = self.client.get("/")
        self.assertContains(response, "@ali")
        self.assertContains(response, "Çıkış")
        self.assertNotContains(response, "ali@ornek.com")
        self.assertNotContains(response, "Giriş yap")

    def test_logout_requires_post(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.get("/cikis/").status_code, 405)
        self.assertLoggedIn()
        self.assertRedirects(self.client.post("/cikis/"), "/")
        self.assertLoggedOut()
