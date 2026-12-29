from fastapi import APIRouter, Depends

from app.api.deps import get_current_user
from app.models.user import User
from app.providers.llm import get_llm_provider
from app.schemas.common import LLMTestRequest, LLMTestResponse

router = APIRouter(prefix="/system", tags=["system"])


@router.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok", "service": "omniflow-backend"}


@router.post("/llm-test", response_model=LLMTestResponse)
async def test_llm_provider(
    payload: LLMTestRequest,
    _: User = Depends(get_current_user),
) -> LLMTestResponse:
    provider = get_llm_provider(payload.provider)
    result = await provider.generate(payload.prompt)
    return LLMTestResponse(
        provider=result.provider,
        model=result.model,
        is_simulated=result.is_simulated,
        content=result.content,
    )
