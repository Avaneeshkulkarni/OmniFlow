# Integration Guide — OmniFlow (MetaOS)

All external integrations sit behind provider-independent interfaces in `backend/app/providers/`.

## 1. LLM Providers (`LLMProvider`)
- **Gemini**: Set `DEFAULT_LLM_PROVIDER=gemini` and `GEMINI_API_KEY=<key>`
- **OpenAI**: Set `DEFAULT_LLM_PROVIDER=openai` and `OPENAI_API_KEY=<key>`
- **Offline / Test**: `MockLLMProvider` is used automatically when API keys are unset (`is_simulated=true`).

## 2. Advertising Providers (`AdvertisingProvider`)
- **Meta Marketing API (Phase 5)**: Requires `META_APP_ID`, `META_APP_SECRET`, `META_REDIRECT_URI`, and OAuth scopes `ads_management`, `ads_read`, `business_management`.
- **Demo Mode**: `MockAdvertisingProvider` returns clearly labelled `is_simulated: true` responses without making external calls or incurring ad spend.
