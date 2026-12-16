from django import forms


class NewsURLForm(forms.Form):
    url = forms.URLField(
        label="URL de la noticia",
        max_length=1000,
        widget=forms.URLInput(attrs={"placeholder": "https://ejemplo.com/noticia"}),
    )
