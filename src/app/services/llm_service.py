import asyncio
import json
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from pydantic import BaseModel, ValidationError

from app.config import get_settings
from app.services.observability import timed_step, traceable


LLM_TIMEOUT_SECONDS = 30  # Fix 3: prevent indefinite hangs


class LLMService:
    def __init__(self) -> None:
        settings = get_settings()
        self._model = ChatOpenAI(
            model=settings.qwen_model_flash,
            api_key=settings.qwen_api_key,
            base_url=settings.qwen_base_url,
            temperature=0.2,
            request_timeout=LLM_TIMEOUT_SECONDS,
            max_retries=1,
        )

    @traceable(name="llm_json_call")
    async def invoke_json(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        output_model: type[BaseModel],
        run_name: str,
        metadata: dict[str, Any],
    ) -> BaseModel:
        with timed_step(run_name, metadata):
            response = await asyncio.wait_for(
                self._model.ainvoke(
                    [
                        SystemMessage(content=system_prompt),
                        HumanMessage(content=user_prompt),
                    ],
                    config={"run_name": run_name, "metadata": metadata},
                ),
                timeout=LLM_TIMEOUT_SECONDS,
            )

        content = (
            response.content
            if isinstance(response.content, str)
            else str(response.content)
        )
        payload = self._extract_json(content)
        return output_model.model_validate(payload)

    async def invoke_json_with_retry(
        self,
        *,
        system_prompt: str,
        user_prompt: str,
        output_model: type[BaseModel],
        run_name: str,
        metadata: dict[str, Any],
    ) -> BaseModel:
        try:
            return await self.invoke_json(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                output_model=output_model,
                run_name=run_name,
                metadata=metadata,
            )
        except (json.JSONDecodeError, ValidationError):
            retry_user_prompt = f"{user_prompt}\n\nReturn valid JSON only."
            return await self.invoke_json(
                system_prompt=system_prompt,
                user_prompt=retry_user_prompt,
                output_model=output_model,
                run_name=run_name,
                metadata={**metadata, "retry": True},
            )

    @staticmethod
    def _extract_json(content: str) -> dict[str, Any]:
        stripped = content.strip()
        if stripped.startswith("```"):
            stripped = stripped.strip("`")
            if stripped.startswith("json"):
                stripped = stripped[4:].strip()
        return json.loads(stripped)
