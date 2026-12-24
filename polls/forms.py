import unicodedata

from django import forms

from .models import Report

MIN_OPTIONS = 2
MAX_OPTIONS = 5


def comparison_keys(text):
    """Büyük/küçük harf karşılaştırması için anahtarlar.

    Türkçede I/ı ve İ/i eştir, diğer dillerde I/i. "IŞIK" = "ışık" ve
    "INSTAGRAM" = "instagram" olsun diye iki kural da uygulanır.
    """
    text = unicodedata.normalize("NFC", " ".join(text.split()))
    return {text.lower(), text.replace("İ", "i").replace("I", "ı").lower()}


class QuestionField(forms.CharField):
    # Tek satıra indirir; fazla boşluklar en az karakter sınırını doldurmasın.
    def to_python(self, value):
        return " ".join(super().to_python(value).split())


class DescriptionField(forms.CharField):
    # Tarayıcı satır sonunu \r\n gönderir; tek karakter sayılsın.
    def to_python(self, value):
        return super().to_python(value).replace("\r\n", "\n")


class ReportForm(forms.Form):
    reason = forms.ChoiceField(
        label="Sorun ne?",
        choices=Report.Reason,
        widget=forms.RadioSelect,
        error_messages={"required": "Bir sebep seçmelisin."},
    )
    note = DescriptionField(
        label="Eklemek istediğin bir şey var mı? (isteğe bağlı)",
        max_length=300,
        required=False,
        widget=forms.Textarea(attrs={"rows": 3}),
        error_messages={"max_length": "Not en fazla 300 karakter olabilir."},
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, label_suffix="", **kwargs)


class PollForm(forms.Form):
    question = QuestionField(
        label="Soru",
        min_length=10,
        max_length=200,
        widget=forms.Textarea(
            attrs={"rows": 3, "placeholder": "Bugün sınava mı gitsem, restorana mı?"}
        ),
        error_messages={
            "required": "Bir soru yazmalısın.",
            "min_length": "Soru en az 10 karakter olmalı.",
            "max_length": "Soru en fazla 200 karakter olabilir.",
        },
    )
    description = DescriptionField(
        label="Açıklama (isteğe bağlı)",
        max_length=500,
        required=False,
        widget=forms.Textarea(attrs={"rows": 3}),
        error_messages={"max_length": "Açıklama en fazla 500 karakter olabilir."},
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, label_suffix="", **kwargs)
        self.option_names = [f"option_{n}" for n in range(1, MAX_OPTIONS + 1)]
        for number, name in enumerate(self.option_names, start=1):
            self.fields[name] = forms.CharField(
                label=f"{number}. seçenek",
                max_length=80,
                required=False,
                widget=forms.TextInput(attrs={"autocomplete": "off"}),
                error_messages={"max_length": "Seçenek en fazla 80 karakter olabilir."},
            )

    def option_fields(self):
        return [self[name] for name in self.option_names]

    def clean(self):
        super().clean()
        if any(
            name.startswith("option_") and name not in self.fields and self.data[name].strip()
            for name in self.data
        ):
            self.add_error(None, f"En fazla {MAX_OPTIONS} seçenek ekleyebilirsin.")

        options, seen = [], set()
        for name in self.option_names:
            text = self.cleaned_data.get(name)
            if not text:
                continue
            keys = comparison_keys(text)
            if keys & seen:
                self.add_error(name, "Bu seçeneği zaten yazdın.")
            seen |= keys
            options.append(text)

        option_errors = any(name in self.errors for name in self.option_names)
        if len(options) < MIN_OPTIONS and not option_errors:
            first_empty = next(n for n in self.option_names if not self.cleaned_data.get(n))
            self.add_error(first_empty, f"En az {MIN_OPTIONS} seçenek yazmalısın.")
        self.cleaned_data["options"] = options
