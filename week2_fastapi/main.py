import os
import sys

from fastapi import FastAPI, HTTPException, Depends, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
import httpx

from llm import LLMWrapper

from db import (
    init_db,
    create_session,
    session_exists,
    save_message,
    get_messages,
    get_session_summary,
    update_session_summary
)

from tools.tool_definitions import TOOLS
from tools.dispatcher import dispatch_tool_call

# W3 RAG modules
W3_RAG_PATH = os.path.join(
    os.path.dirname(__file__),
    "w3_rag"
)

if W3_RAG_PATH not in sys.path:
    sys.path.insert(0, W3_RAG_PATH)

from ask_service import AskService
from retriever_client import (
    RetrieverTimeoutError,
    RetrieverUnavailableError,
    RetrieverResponseError
)

from schemas import (
    AskRequest,
    AskResponse
)


app = FastAPI(
    title="Task Management AI API",
    version="1.0"
)

llm = LLMWrapper()
ask_service = AskService()

MAX_CONTEXT_TOKENS = 500
LAST_N_MESSAGES = 4

init_db()


def get_app_info():
    return {
        "service": "Task Management AI API",
        "version": "1.0"
    }


class ChatRequest(BaseModel):
    message: str
    session_id: int | None = None


class ChatResponse(BaseModel):
    session_id: int
    answer: str


class SessionResponse(BaseModel):
    session_id: int


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.get("/tickets/{ticket_id}")
def get_ticket(ticket_id: int, priority: str = "MEDIUM"):
    return {
        "ticket_id": ticket_id,
        "priority": priority
    }


@app.post("/sessions", response_model=SessionResponse)
def create_new_session():
    session_id = create_session()

    return {
        "session_id": session_id
    }


def estimate_tokens(text: str) -> int:
    return max(1, len(text) // 4)


def format_messages(messages):
    formatted = []

    for message in messages:
        formatted.append(
            f"{message['role']}: {message['content']}"
        )

    return "\n".join(formatted)


def build_context(session_id: int):
    summary = get_session_summary(session_id)

    messages = get_messages(session_id)

    recent_messages = messages[-LAST_N_MESSAGES:]

    old_messages = messages[:-LAST_N_MESSAGES]

    context_parts = []

    if summary:
        context_parts.append(
            f"Conversation summary:\n{summary}"
        )

    if recent_messages:
        context_parts.append(
            "Recent conversation:\n"
            + format_messages(recent_messages)
        )

    context = "\n\n".join(context_parts)

    estimated_tokens = estimate_tokens(context)

    if estimated_tokens <= MAX_CONTEXT_TOKENS:
        return context

    if old_messages:

        old_conversation = format_messages(
            old_messages
        )

        new_summary = llm.summarize(
            old_conversation
        )

        update_session_summary(
            session_id,
            new_summary
        )

        context_parts = []

        context_parts.append(
            f"Conversation summary:\n{new_summary}"
        )

        context_parts.append(
            "Recent conversation:\n"
            + format_messages(recent_messages)
        )

        context = "\n\n".join(context_parts)

    if estimate_tokens(context) > MAX_CONTEXT_TOKENS:

        context = context[
            -(MAX_CONTEXT_TOKENS * 4):
        ]

    return context


@app.post(
    "/chat",
    response_model=ChatResponse
)
def chat(
    request: ChatRequest,
    app_info: dict = Depends(get_app_info)
):

    if not request.message.strip():

        raise HTTPException(
            status_code=400,
            detail="Message cannot be empty"
        )

    if request.session_id is None:

        session_id = create_session()
    else:


        session_id = request.session_id


        if not session_exists(session_id):


            raise HTTPException(

                status_code=404,

                detail="Session not found"

            )


    save_message(

        session_id,
        "user",

        request.message

    )


    context = build_context(
        session_id

    )

    prompt = f"""
You are an AI assistant for a Task Management AI API.


Use the conversation context below to answer the
latest user message.


You have access to tools when they are useful.

Conversation context:

{context}

Latest user message:

{request.message}
"""

    result = llm.generate_with_tool_loop(

        message=prompt,
        tools=TOOLS,

        dispatch_tool_call=dispatch_tool_call
    )

    answer = result["answer"]

    save_message(
        session_id,
        "assistant",
        answer
    )

    return {
        "session_id": session_id,
        "answer": answer
    }


# ============================================================
# W3 DAY 3 - ASK / RAG SERVICE INTEGRATION
# ============================================================

@app.post(
    "/ask",
    response_model=AskResponse
)
def ask(request: AskRequest):

    question = request.question.strip()

    if not question:

        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty"
        )

    try:

        result = ask_service.ask(
            question
        )

        return result

    except RetrieverTimeoutError as error:

        raise HTTPException(
            status_code=504,
            detail=str(error)
        )

    except RetrieverUnavailableError as error:

        raise HTTPException(
            status_code=503,
            detail=str(error)
        )

    except RetrieverResponseError as error:

        raise HTTPException(
            status_code=502,
            detail=str(error)
        )


@app.get(
    "/sessions/{session_id}"
)
def get_session(session_id: int):

    if not session_exists(session_id):

        raise HTTPException(
            status_code=404,
            detail="Session not found"
        )

    return {
        "session_id": session_id,
        "summary": get_session_summary(
            session_id
        ),
        "messages": get_messages(
            session_id
        )
    }


@app.post("/chat/stream")
async def chat_stream(
    request: Request,
    chat_request: ChatRequest
):

    if not chat_request.message.strip():

        raise HTTPException(
            status_code=400,
            detail="Message cannot be empty"
        )

    async def generate():

        try:

            for chunk in llm.generate_stream(
                chat_request.message
            ):

                if await request.is_disconnected():

                    print(
                        "Client disconnected."
                    )

                    return

                if chunk:

                    yield (
                        f"data: {chunk}\n\n"
                    )

        except Exception as error:

            print(
                f"Streaming error: {error}"
            )

            yield (
                "data: [ERROR] "
                "Streaming request failed.\n\n"
            )

    return StreamingResponse(
        generate(),
        media_type="text/event-stream"
    )


@app.get("/timeout-test")
async def timeout_test():

    timeout = httpx.Timeout(
        1.0
    )

    try:

        async with httpx.AsyncClient(
            timeout=timeout
        ) as client:

            response = await client.get(
                "https://httpbin.org/delay/3"
            )

            return {
                "status": response.status_code,
                "message": (
                    "Request completed within timeout"
                )
            }

    except httpx.TimeoutException:

        raise HTTPException(
            status_code=408,
            detail="Upstream request timed out"
        )
