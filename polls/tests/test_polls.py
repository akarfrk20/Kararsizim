from datetime import timedelta

from django.contrib.auth import get_user_model
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.utils import timezone

from polls.models import Option, Poll, Vote

User = get_user_model()


def make_poll(author, question="Bugün ne yapsam acaba?", **fields):
    created_at = fields.pop("created_at", None)
    poll = Poll.objects.create(author=author, question=question, **fields)
    for position, text in enumerate(("Evet", "Hayır"), start=1):
        Option.objects.create(poll=poll, text=text, position=position)
    if created_at:
        Poll.objects.filter(pk=poll.pk).update(created_at=created_at)
    return poll


class PollTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.ali = User.objects.create_user("ali", "ali@ornek.com", "mor-kedi-42")
        cls.veli = User.objects.create_user("veli", "veli@ornek.com", "mor-kedi-42")


class CreatePollTests(PollTestCase):
    def setUp(self):
        self.client.force_login(self.ali)

    def create(self, *options, question="Sınava mı gitsem restorana mı?", description=""):
        data = {"question": question, "description": description}
        data |= {f"option_{n}": text for n, text in enumerate(options, start=1)}
        return self.client.post("/anket/yeni/", data)

    def assertCreated(self, response, options):
        poll = Poll.objects.latest("id")
        self.assertRedirects(response, f"/anket/{poll.pk}/")
        self.assertEqual([option.text for option in poll.options.all()], options)
        return poll

    def assertRejected(self, response, field, message):
        self.assertEqual(response.status_code, 200)
        self.assertFormError(response.context["form"], field, message)
        self.assertFalse(Poll.objects.exists())

    def test_two_and_five_options_are_accepted(self):
        for options in (["A", "B"], ["A", "B", "C", "D", "E"]):
            with self.subTest(count=len(options)):
                poll = self.assertCreated(self.create(*options), options)
                self.assertEqual(poll.author, self.ali)

    def test_too_few_options(self):
        self.assertRejected(self.create(), "option_1", "En az 2 seçenek yazmalısın.")
        self.assertRejected(self.create("A"), "option_2", "En az 2 seçenek yazmalısın.")

    def test_six_options_are_rejected(self):
        self.assertRejected(self.create(*"ABCDEF"), None, "En fazla 5 seçenek ekleyebilirsin.")

    def test_blank_options_are_ignored(self):
        self.assertCreated(self.create("A", "", "   ", " B "), ["A", "B"])

    def test_duplicate_options(self):
        pairs = [
            ("Evet", " evet "),
            ("IŞIK", "ışık"),
            ("İzmir", "izmir"),
            ("INSTAGRAM", "instagram"),
            ("Eve git", "eve  GİT"),
        ]
        for pair in pairs:
            with self.subTest(pair=pair):
                self.assertRejected(self.create(*pair), "option_2", "Bu seçeneği zaten yazdın.")

    def test_similar_but_different_options_are_accepted(self):
        self.assertCreated(self.create("kır", "kir"), ["kır", "kir"])

    def test_length_limits(self):
        self.assertRejected(
            self.create("A", "B", question="a" * 9), "question", "Soru en az 10 karakter olmalı."
        )
        self.assertRejected(
            self.create("A", "B", question="a" * 201),
            "question",
            "Soru en fazla 200 karakter olabilir.",
        )
        self.assertRejected(
            self.create("A", "B", description="a" * 501),
            "description",
            "Açıklama en fazla 500 karakter olabilir.",
        )
        self.assertRejected(
            self.create("A", "b" * 81), "option_2", "Seçenek en fazla 80 karakter olabilir."
        )
        self.assertCreated(
            self.create("A", "b" * 80, question="a" * 200, description="a\r\n" * 250),
            ["A", "b" * 80],
        )

    def test_question_spaces_do_not_count_toward_minimum(self):
        self.assertRejected(
            self.create("A", "B", question="a" + " " * 20 + "b"),
            "question",
            "Soru en az 10 karakter olmalı.",
        )

    def test_invalid_form_keeps_written_options(self):
        response = self.create("Sinema", "Tiyatro", "", "Konser", question="kısa")
        for text in ("Sinema", "Tiyatro", "Konser"):
            self.assertContains(response, f'value="{text}"')

    def test_daily_limit(self):
        for _ in range(9):
            make_poll(self.ali)
        make_poll(self.ali, created_at=timezone.now() - timedelta(hours=25))
        make_poll(self.veli)
        self.assertCreated(self.create("A", "B"), ["A", "B"])
        response = self.create("A", "B")
        self.assertContains(response, "24 saatte en fazla 10 anket açabilirsin.")
        self.assertEqual(self.ali.polls.count(), 11)

    def test_guest_is_sent_to_signup(self):
        self.client.logout()
        for response in (self.client.get("/anket/yeni/"), self.create("A", "B")):
            self.assertRedirects(response, "/kayit/?next=/anket/yeni/")
        self.assertFalse(Poll.objects.exists())

    def test_all_option_fields_are_in_html(self):
        response = self.client.get("/anket/yeni/")
        for number in range(1, 6):
            self.assertContains(response, f'name="option_{number}"')


class PollPagesTests(PollTestCase):
    def test_guest_sees_feed_and_detail_without_email(self):
        poll = make_poll(self.ali, "Kedi mi köpek mi alsam?", description="<b>Karar</b> zor")
        for url in ("/", f"/anket/{poll.pk}/"):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertContains(response, "Kedi mi köpek mi alsam?")
                self.assertContains(response, "Hayır")
                self.assertContains(response, "@ali")
                self.assertContains(response, "&lt;b&gt;Karar")
                self.assertNotContains(response, "ali@ornek.com")
                self.assertNotContains(response, "Anketi sil")

    def test_empty_feed(self):
        self.assertContains(self.client.get("/"), "Henüz anket yok. İlk kararsız sen ol!")

    def test_hidden_poll_is_only_in_owners_list(self):
        poll = make_poll(self.ali, "Gizlenen soru burada", is_hidden=True)
        self.client.force_login(self.ali)
        self.assertNotContains(self.client.get("/"), "Gizlenen soru")
        self.assertEqual(self.client.get(f"/anket/{poll.pk}/").status_code, 404)
        response = self.client.get("/anketlerim/")
        self.assertContains(response, "Gizlenen soru")
        self.assertContains(response, "Yayından kaldırıldı")

    def test_sorting(self):
        now = timezone.now()
        old = make_poll(self.ali, created_at=now - timedelta(days=30))
        recent = make_poll(self.ali, created_at=now - timedelta(days=2))
        newest = make_poll(self.ali)
        # recent: bu hafta 1 oy. old: 2 oy ama ikisi de 7 günden eski.
        Vote.objects.create(poll=recent, option=recent.options.first(), voter_key="a")
        for key in "bc":
            Vote.objects.create(poll=old, option=old.options.first(), voter_key=key)
        Vote.objects.filter(poll=old).update(created_at=now - timedelta(days=8))

        for query, expected in (
            ("", [newest, recent, old]),
            ("?sira=populer", [recent, newest, old]),
            ("?sira=bilinmeyen", [newest, recent, old]),
        ):
            with self.subTest(query=query):
                self.assertEqual(list(self.client.get(f"/{query}").context["polls"]), expected)

    def test_pagination_keeps_sorting(self):
        for _ in range(21):
            make_poll(self.ali)
        response = self.client.get("/?sira=populer")
        self.assertEqual(len(response.context["polls"]), 20)
        self.assertContains(response, "?sira=populer&amp;sayfa=2")
        self.assertEqual(len(self.client.get("/?sira=populer&sayfa=2").context["polls"]), 1)

    def test_query_count_does_not_grow(self):
        def count(url):
            with CaptureQueriesContext(connection) as queries:
                self.client.get(url)
            return len(queries)

        self.client.force_login(self.ali)
        urls = ("/", "/?sira=populer", "/anketlerim/")
        make_poll(self.ali)
        before = [count(url) for url in urls]
        for _ in range(10):
            make_poll(self.ali)
        self.assertEqual([count(url) for url in urls], before)


class MyPollsAndDeleteTests(PollTestCase):
    def setUp(self):
        self.poll = make_poll(self.ali, "Ali bunu sordu mu?")

    def test_my_polls_lists_only_own(self):
        make_poll(self.veli, "Veli bunu sordu mu?")
        self.client.force_login(self.ali)
        response = self.client.get("/anketlerim/")
        self.assertContains(response, "Ali bunu sordu mu?")
        self.assertNotContains(response, "Veli bunu sordu mu?")

    def test_my_polls_requires_login(self):
        self.assertRedirects(self.client.get("/anketlerim/"), "/giris/?next=/anketlerim/")

    def test_empty_my_polls(self):
        self.client.force_login(self.veli)
        self.assertContains(self.client.get("/anketlerim/"), "Henüz bir şey sormadın.")

    def test_owner_deletes_poll_with_votes(self):
        Vote.objects.create(poll=self.poll, option=self.poll.options.first(), user=self.veli)
        self.client.force_login(self.ali)
        self.assertRedirects(self.client.post(f"/anket/{self.poll.pk}/sil/"), "/anketlerim/")
        self.assertFalse(Poll.objects.exists() or Option.objects.exists() or Vote.objects.exists())

    def test_others_cannot_delete(self):
        url = f"/anket/{self.poll.pk}/sil/"
        self.assertEqual(self.client.post(url).status_code, 404)
        self.client.force_login(self.veli)
        self.assertEqual(self.client.post(url).status_code, 404)
        self.assertTrue(Poll.objects.exists())

    def test_delete_requires_post(self):
        self.client.force_login(self.ali)
        self.assertEqual(self.client.get(f"/anket/{self.poll.pk}/sil/").status_code, 405)
        self.assertTrue(Poll.objects.exists())

    def test_admin_pages(self):
        boss = User.objects.create_superuser("kaptan", "kaptan@ornek.com", "mor-kedi-42")
        self.client.force_login(boss)
        self.assertContains(self.client.get("/yonetim/polls/poll/"), "Ali bunu sordu mu?")
        self.assertContains(
            self.client.get(f"/yonetim/polls/poll/{self.poll.pk}/change/"), "Hayır"
        )
