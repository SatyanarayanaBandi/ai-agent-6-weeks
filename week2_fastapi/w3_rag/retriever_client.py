import os
import httpx

from schemas import RetrieveResponse


class RetrieverError(Exception):
    """Base exception for retriever failures."""


class RetrieverTimeoutError(RetrieverError):
    """Raised when the retriever times out."""


class RetrieverUnavailableError(RetrieverError):
    """Raised when the retriever cannot be reached."""


class RetrieverResponseError(RetrieverError):
    """Raised when the retriever returns an invalid response."""


class RetrieverClient:
    def __init__(self):
        self.base_url = os.getenv(
            "RETRIEVER_BASE_URL",
            "http://127.0.0.1:8001"
        ).rstrip("/")

        self.timeout = httpx.Timeout(
            connect=2.0,
            read=5.0,
            write=5.0,
            pool=2.0
        )

    def retrieve(self, question: str) -> list[dict]:
        url = f"{self.base_url}/retrieve"

        try:
            with httpx.Client(
                timeout=self.timeout
            ) as client:
                response = client.post(
                    url,
                    json={"question": question}
                )

        except httpx.ConnectTimeout as error:
            raise RetrieverTimeoutError(
                "Retriever connection timed out"
            ) from error

        except httpx.ReadTimeout as error:
            raise RetrieverTimeoutError(
                "Retriever read timed out"
            ) from error

        except httpx.TimeoutException as error:
            raise RetrieverTimeoutError(
                "Retriever request timed out"
            ) from error

        except httpx.ConnectError as error:
            raise RetrieverUnavailableError(
                "Retriever service is unavailable"
            ) from error

        except httpx.HTTPError as error:
            raise RetrieverUnavailableError(
                "Retriever HTTP request failed"
            ) from error

        if response.status_code >= 400:
            raise RetrieverResponseError(
                f"Retriever returned HTTP {response.status_code}"
            )

        try:
            data = response.json()

            validated = RetrieveResponse.model_validate(
                data
            )

        except Exception as error:
            raise RetrieverResponseError(
                "Retriever returned an invalid response"
            ) from error

        return [
            chunk.model_dump()
            for chunk in validated.chunks
        ]
