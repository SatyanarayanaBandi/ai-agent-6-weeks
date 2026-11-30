from fastapi import FastAPI

from schemas import (
    RetrieveRequest,
    RetrieveResponse
)


app = FastAPI(
    title="Mock Retriever Service",
    version="1.0"
)


@app.get("/health")
def health():
    return {
        "status": "ok"
    }


@app.post(
    "/retrieve",
    response_model=RetrieveResponse
)
def retrieve(request: RetrieveRequest):

    question = request.question.lower()

    if "fastapi" in question:
        return {
            "chunks": [
                {
                    "text": (
                        "FastAPI is a Python web framework "
                        "for building APIs."
                    ),
                    "source_id": "mock-fastapi-001"
                }
            ]
        }

    if "sqlite" in question:
        return {
            "chunks": [
                {
                    "text": (
                        "SQLite is a lightweight "
                        "file-based database."
                    ),
                    "source_id": "mock-sqlite-001"
                }
            ]
        }

    if "annual leave" in question:
        return {
            "chunks": [
                {
                    "text": (
                        "The company provides 20 days "
                        "of annual paid leave."
                    ),
                    "source_id": "mock-leave-001"
                }
            ]
        }

    return {
        "chunks": []
    }
