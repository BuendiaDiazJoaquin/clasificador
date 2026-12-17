from pydantic import BaseModel, ConfigDict, Field, field_validator

DOCUMENT_TYPES = [
    "TESIS",
    "INVESTIGACION",
    "ARTICULO_CIENTIFICO",
    "INFORME_TECNICO",
    "LIBRO",
    "OTRO",
]

DOCUMENT_TOPICS = [
    "TECNOLOGIA",
    "MEDICINA",
    "EDUCACION",
    "ECONOMIA",
    "INGENIERIA",
    "MEDIOAMBIENTE",
    "OTROS",
]

PROMPT_VERSION = "doc-v1"


class DocumentLabelsSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    document_type: str
    topics: list[str] = Field(min_length=1)
    document_type_justification: str = Field(min_length=1, max_length=500)
    topics_justification: str = Field(min_length=1, max_length=500)

    @field_validator("document_type")
    @classmethod
    def validate_document_type(cls, value: str) -> str:
        if value not in DOCUMENT_TYPES:
            raise ValueError("Tipo documental no permitido.")
        return value

    @field_validator("topics")
    @classmethod
    def validate_topics(cls, value: list[str]) -> list[str]:
        if len(value) != len(set(value)):
            raise ValueError("Las temáticas no deben estar duplicadas.")
        invalid = [item for item in value if item not in DOCUMENT_TOPICS]
        if invalid:
            raise ValueError("Se recibieron temáticas no permitidas.")
        return value


def response_json_schema() -> dict:
    return {
        "type": "object",
        "additionalProperties": False,
        "properties": {
            "document_type": {"type": "string", "enum": DOCUMENT_TYPES},
            "topics": {
                "type": "array",
                "items": {"type": "string", "enum": DOCUMENT_TOPICS},
                "minItems": 1,
                "uniqueItems": True,
            },
            "document_type_justification": {"type": "string"},
            "topics_justification": {"type": "string"},
        },
        "required": [
            "document_type",
            "topics",
            "document_type_justification",
            "topics_justification",
        ],
    }
