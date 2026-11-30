import os
import random
import time

from dotenv import load_dotenv
from google import genai
from google.genai import types


load_dotenv("../.env")


class LLMError(Exception):
    """Base exception for LLM failures."""


class LLMTimeoutError(LLMError):
    """Raised when the LLM request times out."""


class LLMRateLimitError(LLMError):
    """Raised when the LLM returns a rate-limit error."""


class LLMServiceError(LLMError):
    """Raised when the LLM service returns a server error."""


class LLMGenerationError(LLMError):
    """Raised when the LLM generation fails."""


class LLMWrapper:

    def __init__(self):
        api_key = os.getenv("GEMINI_API_KEY")

        if not api_key:
            raise ValueError("GEMINI_API_KEY is not set")

        self.client = genai.Client(api_key=api_key)

        self.primary_model = os.getenv(
            "GEMINI_PRIMARY_MODEL",
            "gemini-3.5-flash"
        )

        self.fallback_model = os.getenv(
            "GEMINI_FALLBACK_MODEL",
            "gemini-2.5-flash"
        )

        self.max_retries = 3
        self.base_delay = 1.0
        self.max_delay = 8.0

    def _is_rate_limit_error(self, error):
        text = str(error).lower()

        return (
            "429" in text
            or "rate limit" in text
            or "resource exhausted" in text
            or "quota" in text
        )

    def _is_server_error(self, error):
        text = str(error).lower()

        return (
            "500" in text
            or "502" in text
            or "503" in text
            or "504" in text
            or "internal server error" in text
            or "service unavailable" in text
        )

    def _is_timeout_error(self, error):
        text = str(error).lower()

        return (
            "timeout" in text
            or "timed out" in text
            or "deadline exceeded" in text
        )

    def _backoff(self, attempt):
        delay = min(
            self.base_delay * (2 ** attempt),
            self.max_delay
        )

        jitter = random.uniform(0, delay * 0.25)

        time.sleep(delay + jitter)

    def _generate_with_model(self, model, message):
        for attempt in range(self.max_retries):

            try:
                response = self.client.models.generate_content(
                    model=model,
                    contents=message
                )

                return response.text

            except Exception as error:

                if self._is_timeout_error(error):
                    if attempt < self.max_retries - 1:
                        self._backoff(attempt)
                        continue

                    raise LLMTimeoutError(
                        "LLM request timed out after retries"
                    ) from error

                if self._is_rate_limit_error(error):
                    if attempt < self.max_retries - 1:
                        self._backoff(attempt)
                        continue

                    raise LLMRateLimitError(
                        "LLM rate limit exceeded after retries"
                    ) from error

                if self._is_server_error(error):
                    if attempt < self.max_retries - 1:
                        self._backoff(attempt)
                        continue

                    raise LLMServiceError(
                        "LLM service failed after retries"
                    ) from error

                raise LLMGenerationError(
                    "LLM generation failed"
                ) from error

        raise LLMGenerationError("LLM generation failed")

    def generate(self, message: str) -> str:

        try:
            return self._generate_with_model(
                self.primary_model,
                message
            )

        except (
            LLMTimeoutError,
            LLMRateLimitError,
            LLMServiceError
        ):

            if self.fallback_model == self.primary_model:
                raise

            return self._generate_with_model(
                self.fallback_model,
                message
            )

    def generate_stream(self, message: str):

        try:
            response = self.client.models.generate_content_stream(
                model=self.primary_model,
                contents=message
            )

            for chunk in response:
                if chunk.text:
                    yield chunk.text

        except Exception as error:

            if self._is_timeout_error(error):
                raise LLMTimeoutError(
                    "LLM streaming request timed out"
                ) from error

            if self._is_rate_limit_error(error):
                raise LLMRateLimitError(
                    "LLM streaming rate limit exceeded"
                ) from error

            if self._is_server_error(error):
                raise LLMServiceError(
                    "LLM streaming service failed"
                ) from error

            raise LLMGenerationError(
                "LLM streaming generation failed"
            ) from error

    def summarize(self, conversation: str) -> str:

        prompt = f"""
Summarize the following conversation.

Keep important facts, user preferences, decisions,
important questions, and information needed to
continue the conversation.

Do not add information that is not present.

Conversation:

{conversation}
"""

        return self.generate(prompt)

    def generate_with_tools(self, message: str, tools: list):

        response = self.client.models.generate_content(
            model=self.primary_model,
            contents=message,
            config=types.GenerateContentConfig(
                tools=tools
            )
        )

        return response

    def generate_with_tool_loop(
        self,
        message: str,
        tools: list,
        dispatch_tool_call
    ) -> dict:

        response = self.generate_with_tools(
            message,
            tools
        )

        tool_calls = []

        if not response.function_calls:

            return {
                "answer": response.text,
                "tool_calls": []
            }

        for function_call in response.function_calls:

            tool_call = {
                "name": function_call.name,
                "arguments": dict(function_call.args)
            }

            tool_result = dispatch_tool_call(
                tool_call
            )

            tool_calls.append(
                tool_result
            )

        function_response_parts = []

        for tool_call in tool_calls:

            function_response_parts.append(
                types.Part.from_function_response(
                    name=tool_call["name"],
                    response={
                        "result": tool_call["result"]
                    }
                )
            )

        tool_response = types.Content(
            role="user",
            parts=function_response_parts
        )

        final_response = self.client.models.generate_content(
            model=self.primary_model,
            contents=[
                types.Content(
                    role="user",
                    parts=[
                        types.Part.from_text(
                            text=message
                        )
                    ]
                ),
                response.candidates[0].content,
                tool_response
            ],
            config=types.GenerateContentConfig(
                tools=tools
            )
        )

        return {
            "answer": final_response.text,
            "tool_calls": tool_calls
        }
