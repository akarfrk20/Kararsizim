from django.contrib.auth import get_user_model
from django.test import TestCase

from polls.models import Report

from .test_polls import make_poll

User = get_user_model()

PASSWORD = "mor-kedi-42"


class ReportTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.ali = User.objects.create_user("ali", "ali@ornek.com", PASSWORD)
        cls.veli = User.objects.create_user("veli", "veli@ornek.com", PASSWORD)
        cls.poll = make_poll(cls.ali, "Kedi mi köpek mi alsam?")
        cls.url = f"/anket/{cls.poll.pk}/bildir/"

    def report(self, reason="spam", note="", client=None):
        return (client or self.client).post(
            self.url, {"reason": reason, "note": note}, follow=True
        )

    def test_guest_reports_once(self):
        self.assertContains(self.report(note="Reklam bu"), "bildirimini aldık")
        self.assertContains(self.report("other"), "Bu anketi zaten bildirmiştin.")
        report = Report.objects.get()
        self.assertEqual((report.reason, report.note, report.user), ("spam", "Reklam bu", None))
        self.report(client=self.client_class())
        self.assertEqual(Report.objects.count(), 2)

    def test_member_reports_once(self):
        self.client.force_login(self.veli)
        self.report()
        self.report()
        self.assertEqual(Report.objects.get().user, self.veli)

    def test_invalid_reports(self):
        self.assertContains(self.report(""), "Bir sebep seçmelisin.")
        self.report("uydurma")
        self.assertContains(self.report(note="a" * 301), "en fazla 300 karakter")
        self.assertFalse(Report.objects.exists())

    def test_hidden_poll_cannot_be_reported(self):
        self.poll.is_hidden = True
        self.poll.save()
        self.assertEqual(self.client.get(self.url).status_code, 404)
        self.assertEqual(self.report().status_code, 404)

    def test_link_is_shown_to_everyone_but_the_author(self):
        self.assertContains(self.client.get("/"), self.url)
        self.client.force_login(self.ali)
        self.assertNotContains(self.client.get("/"), self.url)


class AdminModerationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.boss = User.objects.create_superuser("kaptan", "kaptan@ornek.com", PASSWORD)
        cls.ali = User.objects.create_user("ali", "ali@ornek.com", PASSWORD)
        cls.poll = make_poll(cls.ali, "Kedi mi köpek mi alsam?")
        cls.report = Report.objects.create(
            poll=cls.poll, reason="spam", note="Reklam bu", voter_key="gizli-kimlik"
        )
        cls.url = f"/yonetim/polls/poll/{cls.poll.pk}/gorunurluk/"

    def is_hidden(self):
        self.poll.refresh_from_db()
        return self.poll.is_hidden

    def test_lists_show_report_and_button(self):
        self.client.force_login(self.boss)
        for page in ("poll", "report"):
            with self.subTest(page=page):
                response = self.client.get(f"/yonetim/polls/{page}/")
                self.assertContains(response, self.poll.question)
                self.assertContains(response, f'formaction="{self.url}"')
                self.assertNotContains(response, "gizli-kimlik")
        response = self.client.get(f"/yonetim/polls/report/{self.report.pk}/change/")
        self.assertContains(response, "Reklam bu")

    def test_hide_and_publish(self):
        self.client.force_login(self.boss)
        back = "http://testserver/yonetim/polls/report/"
        response = self.client.post(self.url, {"hide": "1"}, headers={"referer": back})
        self.assertRedirects(response, back, fetch_redirect_response=False)
        self.assertTrue(self.is_hidden())
        self.client.post(self.url, {"hide": "0"})
        self.assertFalse(self.is_hidden())

    def test_external_referer_is_ignored(self):
        self.client.force_login(self.boss)
        response = self.client.post(
            self.url, {"hide": "1"}, headers={"referer": "https://kotu.example/"}
        )
        self.assertRedirects(response, "/yonetim/polls/poll/")

    def test_only_authorized_post_can_hide(self):
        self.client.post(self.url, {"hide": "1"})
        self.client.force_login(self.ali)
        self.client.post(self.url, {"hide": "1"})
        staff = User.objects.create_user("ekip", "ekip@ornek.com", PASSWORD, is_staff=True)
        self.client.force_login(staff)
        self.assertEqual(self.client.post(self.url, {"hide": "1"}).status_code, 403)
        self.client.force_login(self.boss)
        self.assertEqual(self.client.get(self.url).status_code, 405)
        self.assertFalse(self.is_hidden())


class HoneypotTests(TestCase):
    def test_filled_trap_blocks_signup(self):
        data = {
            "email": "bot@ornek.com",
            "username": "bot_uye",
            "password1": PASSWORD,
            "password2": PASSWORD,
        }
        self.assertContains(self.client.get("/kayit/"), 'name="website"')
        response = self.client.post("/kayit/", data | {"website": "http://spam.example"})
        self.assertContains(response, "Kaydın tamamlanamadı.")
        self.assertNotContains(response, "spam.example")
        self.assertFalse(User.objects.exists())
        self.client.post("/kayit/", data | {"website": ""})
        self.assertTrue(User.objects.exists())


class ReportedPollDeletionTests(TestCase):
    def setUp(self):
        self.ali = User.objects.create_user("ali", "ali@ornek.com", PASSWORD)
        self.admin = User.objects.create_superuser("yon", "yon@ornek.com", PASSWORD)
        self.poll = make_poll(self.ali, "Kedi mi köpek mi alsam?")
        Report.objects.create(poll=self.poll, reason="abuse", user=self.admin)
        self.url = f"/anket/{self.poll.pk}/"
        self.client.force_login(self.ali)

    def test_evidence_survives_but_poll_disappears(self):
        self.assertRedirects(self.client.post(f"{self.url}sil/"), "/anketlerim/")
        self.assertEqual(Report.objects.count(), 1)
        for url in ("/", "/?sira=populer", "/anketlerim/"):
            self.assertNotContains(self.client.get(url), self.poll.question)
        self.assertEqual(self.client.get(self.url).status_code, 404)
        self.assertEqual(self.client.get(f"{self.url}bildir/").status_code, 404)
        option = self.poll.options.first().pk
        self.assertEqual(self.client.post(f"{self.url}oy/", {"option": option}).status_code, 404)
        self.assertEqual(self.client.post(f"{self.url}sil/").status_code, 404)

    def test_admin_sees_it_and_cannot_republish(self):
        self.client.post(f"{self.url}sil/")
        self.client.force_login(self.admin)
        for name in ("poll", "report"):
            response = self.client.get(f"/yonetim/polls/{name}/")
            self.assertContains(response, self.poll.question)
            self.assertContains(response, "Sahibi sildi")
        self.client.post(f"/yonetim/polls/poll/{self.poll.pk}/gorunurluk/", {"hide": "0"})
        self.assertEqual(self.client.get(self.url).status_code, 404)

    def test_unreported_poll_is_really_deleted(self):
        Report.objects.all().delete()
        self.client.post(f"{self.url}sil/")
        self.assertFalse(type(self.poll).objects.filter(pk=self.poll.pk).exists())


class GuestLimitTests(TestCase):
    def setUp(self):
        self.ali = User.objects.create_user("ali", "ali@ornek.com", PASSWORD)
        self.poll = make_poll(self.ali, "Kedi mi köpek mi alsam?")
        self.url = f"/anket/{self.poll.pk}/"

    def vote(self, client=None):
        data = {"option": self.poll.options.first().pk}
        return (client or self.client_class()).post(f"{self.url}oy/", data, follow=True)

    def test_vote_limit_is_per_poll_and_spares_members(self):
        for _ in range(30):
            self.vote()
        self.assertContains(self.vote(), "çok fazla misafir oyu geldi")
        self.assertEqual(self.poll.votes.count(), 30)
        member = self.client_class()
        member.force_login(self.ali)
        self.vote(member)
        self.assertEqual(self.poll.votes.count(), 31)
        self.poll = make_poll(self.ali, "Çay mı kahve mi içsem?")
        self.url = f"/anket/{self.poll.pk}/"
        self.vote()
        self.assertEqual(self.poll.votes.count(), 1)

    def test_report_limit(self):
        for _ in range(11):
            response = self.client_class().post(f"{self.url}bildir/", {"reason": "spam"})
        self.assertContains(response, "çok fazla bildirim geldi")
        self.assertEqual(Report.objects.count(), 10)
