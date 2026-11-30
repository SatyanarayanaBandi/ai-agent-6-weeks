import pytest

from llm import (
    LLMWrapper,
    LLMTimeoutError,
    LLMRateLimitError,
    LLMServiceError,
)


class FakeResponse:
    def __init__(self, text="Mock response"):
        self.text = text


def create_wrapper():
    wrapper = object.__new__(LLMWrapper)

    wrapper.primary_model = "primary-model"
    wrapper.fallback_model = "fallback-model"

    wrapper.max_retries = 3
    wrapper.base_delay = 0
    wrapper.max_delay = 0

    return wrapper


def test_rate_limit_retries():
    wrapper = create_wrapper()

    attempts = []

    class FakeClient:
        class models:

            @staticmethod
            def generate_content(model, contents):
                attempts.append(model)

                if len(attempts) < 3:
                    raise Exception("429 rate limit exceeded")

                return FakeResponse("Rate limit recovered")

    wrapper.client = FakeClient()

    result = wrapper._generate_with_model(
        "primary-model",
        "Hello"
    )

    assert result == "Rate limit recovered"
    assert len(attempts) == 3


def test_server_error_retries():
    wrapper = create_wrapper()

    attempts = []

    class FakeClient:
        class models:

            @staticmethod
            def generate_content(model, contents):
                attempts.append(model)

                if len(attempts) < 3:
                    raise Exception("500 internal server error")

                return FakeResponse("Server recovered")

    wrapper.client = FakeClient()

    result = wrapper._generate_with_model(
        "primary-model",
        "Hello"
    )

    assert result == "Server recovered"
    assert len(attempts) == 3


def test_timeout_retries():
    wrapper = create_wrapper()

    attempts = []

    class FakeClient:
        class models:

            @staticmethod
            def generate_content(model, contents):
                attempts.append(model)

                if len(attempts) < 3:
                    raise Exception("request timeout")

                return FakeResponse("Timeout recovered")

    wrapper.client = FakeClient()

    result = wrapper._generate_with_model(
        "primary-model",
        "Hello"
    )

    assert result == "Timeout recovered"
    assert len(attempts) == 3


def test_fallback_model():
    wrapper = create_wrapper()

    calls = []

    def fake_generate(model, message):
        calls.append(model)

        if model == "primary-model":
            raise LLMServiceError("Primary model failed")

        return "Fallback response"

    wrapper._generate_with_model = fake_generate

    result = wrapper.generate("Hello")

    assert result == "Fallback response"

    assert calls == [
        "primary-model",
        "fallback-model"
    ]


def test_retries_exhausted():
    wrapper = create_wrapper()

    attempts = []

    class FakeClient:
        class models:

            @staticmethod
            def generate_content(model, contents):
                attempts.append(model)

                raise Exception("503 service unavailable")

    wrapper.client = FakeClient()

    with pytest.raises(LLMServiceError):
        wrapper._generate_with_model(
            "primary-model",
            "Hello"
        )

    assert len(attempts) == 3


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
