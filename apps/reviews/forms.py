from django import forms

from ml.labeling.schemas import DOCUMENT_TOPICS, DOCUMENT_TYPES, IMPACTS, SENTIMENTS


class DocumentCorrectionForm(forms.Form):
    document_type = forms.ChoiceField(
        label="Tipo documental",
        choices=[(value, value.replace("_", " ").title()) for value in DOCUMENT_TYPES],
        widget=forms.RadioSelect,
    )
    topics = forms.MultipleChoiceField(
        label="Temáticas",
        choices=[(value, value.replace("_", " ").title()) for value in DOCUMENT_TOPICS],
        widget=forms.CheckboxSelectMultiple,
    )
    comment = forms.CharField(
        label="Comentario de revisión",
        required=False,
        widget=forms.Textarea(attrs={"rows": 3, "class": "form-control"}),
    )


class NewsCorrectionForm(forms.Form):
    sentiment = forms.ChoiceField(
        label="Sentimiento",
        choices=[(value, value.title()) for value in SENTIMENTS],
        widget=forms.RadioSelect,
    )
    impact = forms.ChoiceField(
        label="Impacto del acontecimiento",
        choices=[(value, value.title()) for value in IMPACTS],
        widget=forms.RadioSelect,
    )
    comment = forms.CharField(
        label="Comentario de revisión",
        required=False,
        widget=forms.Textarea(attrs={"rows": 3, "class": "form-control"}),
    )


class RejectProposalForm(forms.Form):
    comment = forms.CharField(
        label="Comentario",
        required=False,
        widget=forms.Textarea(attrs={"rows": 2, "class": "form-control", "placeholder": "Motivo del rechazo (opcional)"}),
    )
