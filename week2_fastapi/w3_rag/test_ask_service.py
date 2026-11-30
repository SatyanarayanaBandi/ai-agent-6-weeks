import os

import ask_service


def fake_generate_answer(question, chunks):
    return {
        "answer": f"Answer generated from {len(chunks)} retrieved chunk(s).",
        "sources": [chunk["source_id"] for chunk in chunks],
        "answered": len(chunks) > 0
    }


def main():
    os.environ["RETRIEVER_BASE_URL"] = (
        "http://127.0.0.1:8001"
    )

    ask_service.generate_answer = fake_generate_answer

    service = ask_service.AskService()

    print("TEST 1: Answerable question")

    result = service.ask("What is FastAPI?")

    print(result)

    assert result["answered"] is True
    assert result["sources"] == ["mock-fastapi-001"]
    assert "1 retrieved chunk" in result["answer"]

    print("PASS")
    print()

    print("TEST 2: Unanswerable question")

    result = service.ask("What is company revenue?")

    print(result)

    assert result["answered"] is False
    assert result["sources"] == []
    assert "0 retrieved chunk(s)" in result["answer"]

    print("PASS")
    print()

    print("=" * 50)
    print("ALL ASK SERVICE INTEGRATION TESTS PASSED")


if __name__ == "__main__":
    main()
