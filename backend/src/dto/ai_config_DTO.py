from models_view.panel_model_view import DocumentAIConfig


def ai_config_DTO(ai_config: DocumentAIConfig) -> dict:
    return {
        "tone": ai_config.tone,
        "custom_tone_prompt": ai_config.custom_tone_prompt,
        "business_context": ai_config.business_context,
        "updated_at": ai_config.updated_at,
    }
