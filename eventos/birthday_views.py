import re

from django import forms
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from .birthday_records import BirthdaySignup
from .models import EventsPage


class BirthdaySignupForm(forms.ModelForm):
    phone = forms.CharField(
        label="WhatsApp", max_length=28,
        widget=forms.TextInput(attrs={"autocomplete": "tel", "type": "tel", "inputmode": "tel"}),
    )
    consent = forms.BooleanField(
        label="Autorizo a Kasa Victoria a guardar estos datos para recordar mi cumpleaños y contactarme por WhatsApp.",
    )

    class Meta:
        model = BirthdaySignup
        fields = ["name", "phone", "day", "month"]
        widgets = {
            "name": forms.TextInput(attrs={"autocomplete": "name"}),
        }

    def clean_name(self):
        return " ".join(self.cleaned_data["name"].split())

    def clean_phone(self):
        phone = re.sub(r"[ ()-]", "", self.cleaned_data["phone"])
        if re.fullmatch(r"3[0-9]{9}", phone):
            return f"+57{phone}"
        if re.fullmatch(r"573[0-9]{9}", phone):
            return f"+{phone}"
        if re.fullmatch(r"\+[1-9][0-9]{7,14}", phone):
            return phone
        raise forms.ValidationError("Ingresa un número de WhatsApp válido con el indicativo del país.")

    def validate_unique(self):
        # Repeated submissions get the same confirmation without exposing or editing saved data.
        pass


@never_cache
@require_http_methods(["GET", "HEAD", "POST"])
def birthday_signup(request):
    session_key = "birthday_signup_received"
    form = BirthdaySignupForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data
        BirthdaySignup.objects.get_or_create(
            phone=data["phone"],
            defaults={"name": data["name"], "day": data["day"], "month": data["month"]},
        )
        request.session[session_key] = True
        return redirect("birthday_signup")

    response = render(request, "eventos/birthday_signup.html", {
        "form": form,
        "received": request.session.pop(session_key, False),
        "brand_page": EventsPage.objects.live().select_related("logo").first(),
    }, status=422 if request.method == "POST" else 200)
    response["X-Robots-Tag"] = "noindex, nofollow"
    return response
