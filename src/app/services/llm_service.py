import asyncio
import json
from typing import Any

from fastapi import logger
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from pydantic import BaseModel, ValidationError

from app.config import get_settings
from app.services.observability import timed_step, traceable
import logging

logger = logging.getLogger(__name__)

LLM_TIMEOUT_SECONDS = 60  # Increased from 30 to handle larger prompts/slower API responses


class LLMService:
    def __init__(self) -> None:
        settings = get_settings()
        self._max_retries = 2
        self._model = ChatOpenAI(
            model=settings.qwen_model_flash,
            api_key=settings.qwen_api_key, #type: ignore
            base_url=settings.qwen_base_url,
            temperature=0.2,
            request_timeout=LLM_TIMEOUT_SECONDS,
            max_retries=self._max_retries,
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
        import httpx
        
        last_exc = None
        for attempt in range(self._max_retries + 1):
            try:
                return await self.invoke_json(
                    system_prompt=system_prompt,
                    user_prompt=user_prompt,
                    output_model=output_model,
                    run_name=run_name,
                    metadata=metadata,
                )
            except (json.JSONDecodeError, ValidationError) as e:
                last_exc = e
                if attempt < self._max_retries:
                    logger.warning(f"JSON parse failed for {run_name}, attempt {attempt + 1}", extra={"extra": {"error": str(e), "run_name": run_name}})
                    user_prompt += "\n\nReturn valid JSON only."
                    continue 
                raise 
            except (asyncio.TimeoutError, httpx.HTTPStatusError, httpx.RequestError) as e:
                last_exc = e
                if attempt < self._max_retries:
                    wait_time = 2 ** attempt
                    logger.warning(f"LLM call failed ({type(e).__name__}) for {run_name}, retrying in {wait_time}s... Error: {e}")
                    await asyncio.sleep(wait_time)
                    continue
                raise
        
        if last_exc:
            raise last_exc
        raise RuntimeError("LLM retry loop exited without result or exception")

    @staticmethod
    def _extract_json(content: str) -> dict[str, Any]:
        stripped = content.strip()
        if stripped.startswith("```"):
            stripped = stripped.strip("`")
            if stripped.startswith("json"):
                stripped = stripped[4:].strip()
        return json.loads(stripped)
