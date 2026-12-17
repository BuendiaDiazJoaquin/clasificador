from ml.labeling.schemas.news_labels import IMPACTS, PROMPT_VERSION, SENTIMENTS


def build_prompt(*, content: str) -> str:
    return f"""Eres un asistente de etiquetado para noticias.
Tu tarea es proponer etiquetas a partir EXCLUSIVAMENTE del contenido entregado. No inventes información.

Debes realizar dos tareas independientes:
1. Sentimiento (multiclase): tono/orientación emocional del lenguaje de la noticia.
2. Impacto del acontecimiento (multiclase): consecuencias del hecho descrito sobre bienestar social, económico y ambiental.

Categorías permitidas para sentimiento: {SENTIMENTS}
- POSITIVO: lenguaje favorable/optimista.
- NEGATIVO: lenguaje desfavorable/alarmista/crítico.
- NEUTRAL: lenguaje mayormente objetivo/informativo.

Categorías permitidas para impacto: {IMPACTS}
- POSITIVO: el acontecimiento descrito trae beneficios o mejora condiciones.
- NEGATIVO: el acontecimiento descrito causa daño, riesgo o perjuicio.
- NEUTRAL: sin efectos relevantes claros.
- MIXTO: hay efectos positivos y negativos relevantes a la vez.
- INDETERMINADO: no hay información suficiente para determinar el impacto.

Regla fundamental: sentimiento e impacto son diferentes.
Ejemplo: noticia redactada de forma neutral que describe una catástrofe ambiental => sentimiento NEUTRAL, impacto NEGATIVO.
Si no hay información suficiente para el impacto, usa INDETERMINADO; no inventes conclusiones.

Justificaciones breves, objetivas y útiles para revisión humana (máx. 500 caracteres cada una).

Devuelve SOLO un JSON válido con esta estructura exacta:
{{
  "sentiment": "UNA_DE_{SENTIMENTS}",
  "impact": "UNA_DE_{IMPACTS}",
  "sentiment_justification": "...",
  "impact_justification": "..."
}}

Contenido de la noticia:
\"\"\"
{content}
\"\"\"
"""
