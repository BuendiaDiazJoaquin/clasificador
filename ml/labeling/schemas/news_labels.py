from pydantic import BaseModel, ConfigDict, Field, field_validator

SENTIMENTS = ["POSITIVO", "NEGATIVO", "NEUTRAL"]
IMPACTS = ["POSITIVO", "NEGATIVO", "NEUTRAL", "MIXTO", "INDETERMINADO"]

PROMPT_VERSION = "news-v1"


class NewsLabelsSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sentiment: str
    impact: str
    sentiment_justification: str = Field(min_length=1, max_length=500)
    impact_justification: str = Field(min_length=1, max_length=500)

    @field_validator("sentiment")
    @classmethod
    def validate_sentiment(cls, value: str) -> str:
        if value not in SENTIMENTS:
            raise ValueError("Sentimiento no permitido.")
        return value

    @field_validator("impact")
    @classmethod
    def validate_impact(cls, value: str) -> str:
        if value not in IMPACTS:
            raise ValueError("Impacto no permitido.")
        return value


def response_json_schema() -> dict:
    return {
        "type": "object",
        "additionalProperties": False,
        "properties": {
            "sentiment": {"type": "string", "enum": SENTIMENTS},
            "impact": {"type": "string", "enum": IMPACTS},
            "sentiment_justification": {"type": "string"},
            "impact_justification": {"type": "string"},
        },
        "required": ["sentiment", "impact", "sentiment_justification", "impact_justification"],
    }
