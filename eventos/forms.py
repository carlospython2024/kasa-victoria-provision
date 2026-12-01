from django import forms


class QuoteForm(forms.Form):
    nombre = forms.CharField(label="Nombre", max_length=120, widget=forms.TextInput(attrs={"autocomplete": "name"}))
    correo = forms.EmailField(label="Correo electrónico", widget=forms.EmailInput(attrs={"autocomplete": "email"}))
    ciudad = forms.CharField(label="Ciudad", max_length=100, widget=forms.TextInput(attrs={"autocomplete": "address-level2"}))
    personas = forms.IntegerField(label="Número de personas", min_value=1, max_value=1_000_000)
    fecha = forms.DateField(
        label="Fecha aproximada (opcional)", required=False,
        widget=forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
    )
    servicio = forms.ChoiceField(label="Servicio")
    comentario = forms.CharField(
        label="Cuéntanos más (opcional)", max_length=2000, required=False,
        widget=forms.Textarea(attrs={"rows": 3}),
    )
    website = forms.CharField(required=False, widget=forms.HiddenInput)

    def __init__(self, *args, services, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["servicio"].choices = [("", "Selecciona una opción"), *services]

    def clean_website(self):
        if self.cleaned_data["website"]:
            raise forms.ValidationError("No se pudo validar la solicitud. Inténtalo de nuevo.")
        return ""
