from models_view.panel_model_view import GlossaryTerm


def glossary_DTO(term: GlossaryTerm) -> dict:
    return {
        "id": term.id,
        "term": term.term,
        "definition": term.definition,
        "created_at": term.created_at,
    }
