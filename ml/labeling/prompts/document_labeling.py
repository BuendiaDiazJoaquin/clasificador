from ml.labeling.schemas.document_labels import DOCUMENT_TOPICS, DOCUMENT_TYPES, PROMPT_VERSION


def build_prompt(*, content: str) -> str:
    return f"""Eres un asistente de etiquetado para un sistema de clasificación documental.
Tu tarea es proponer etiquetas a partir EXCLUSIVAMENTE del contenido entregado. No inventes información.

Debes realizar dos tareas independientes:
1. Tipo documental (multiclase): elige UNA sola categoría principal.
2. Temática documental (multietiqueta): elige una o varias categorías cuando el contenido lo justifique.

Categorías permitidas para tipo documental:
- TESIS: trabajo académico de grado o posgrado que desarrolla una investigación original para obtener un título.
- INVESTIGACION: estudio sistemático con metodología/resultados orientado a responder una pregunta, sin presentarse necesariamente como tesis.
- ARTICULO_CIENTIFICO: texto académico breve publicado o publicable en revista/congreso, con estructura científica (resumen, método, resultados, etc.).
- INFORME_TECNICO: documento orientado a reportar hallazgos, estado, evaluación o recomendaciones técnicas para una organización/proyecto.
- LIBRO: obra extensa de carácter divulgativo, didáctico o de referencia organizada en capítulos/secciones.
- OTRO: no encaja claramente en las categorías anteriores.

Categorías permitidas para temática:
- TECNOLOGIA, MEDICINA, EDUCACION, ECONOMIA, INGENIERIA, MEDIOAMBIENTE, OTROS.

Reglas:
- Distingue tipo documental de temática. Ejemplo: una tesis sobre medicina => tipo TESIS y temática MEDICINA.
- No uses categorías fuera de las listas permitidas.
- No dupliques temáticas.
- Si la evidencia es limitada, elige la categoría más defendible según el texto y explica la limitación en la justificación.
- Justificaciones breves, objetivas y útiles para revisión humana (máx. 500 caracteres cada una).

Devuelve SOLO un JSON válido con esta estructura exacta:
{{
  "document_type": "UNA_DE_{DOCUMENT_TYPES}",
  "topics": ["UNA_O_VARIAS_DE_{DOCUMENT_TOPICS}"],
  "document_type_justification": "...",
  "topics_justification": "..."
}}

Contenido del documento:
\"\"\"
{content}
\"\"\"
"""
