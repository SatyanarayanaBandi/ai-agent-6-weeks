import os

from retriever_client import (
    RetrieverClient,
    RetrieverTimeoutError,
    RetrieverUnavailableError,
    RetrieverResponseError
)


def main():
    os.environ["RETRIEVER_BASE_URL"] = (
        "http://127.0.0.1:8001"
    )

    client = RetrieverClient()

    print("TEST 1: FastAPI retrieval")
    chunks = client.retrieve("What is FastAPI?")
    assert len(chunks) == 1
    assert chunks[0]["source_id"] == "mock-fastapi-001"
    print("PASS")
    print(chunks)
    print()

    print("TEST 2: SQLite retrieval")
    chunks = client.retrieve("What is SQLite?")
    assert len(chunks) == 1
    assert chunks[0]["source_id"] == "mock-sqlite-001"
    print("PASS")
    print(chunks)
    print()

    print("TEST 3: Unknown question")
    chunks = client.retrieve("What is company revenue?")
    assert chunks == []
    print("PASS")
    print(chunks)
    print()

    print("=" * 50)
    print("ALL RETRIEVER CONTRACT TESTS PASSED")


if __name__ == "__main__":
    main()
