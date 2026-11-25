import json
import os
import re

from dotenv import load_dotenv
from google import genai


load_dotenv("../../.env")

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise ValueError("GEMINI_API_KEY is not set")


client = genai.Client(api_key=api_key)

MODEL = "gemini-3.5-flash"

ABSTAIN_MESSAGE = (
    "The information is not available in the supplied context."
)


def order_chunks(question: str, chunks: list[dict]) -> list[dict]:
    """
    Order chunks based on relevance to the question.

    Relevant chunks are placed at the beginning and end
    of the context, while less relevant chunks remain
    in the middle.

    This helps reduce the lost-in-the-middle problem.
    """

    question_words = set(
        re.findall(
            r"\b[a-zA-Z0-9]+\b",
            question.lower()
        )
    )

    scored_chunks = []

    for index, chunk in enumerate(chunks):
        text_words = set(
            re.findall(
                r"\b[a-zA-Z0-9]+\b",
                chunk["text"].lower()
            )
        )

        score = len(question_words & text_words)

        scored_chunks.append(
            (score, index, chunk)
        )

    # Highest relevance first.
    # Original index is used as a stable tie-breaker.
    scored_chunks.sort(
        key=lambda item: (-item[0], item[1])
    )

    relevant_chunks = [
        item[2]
        for item in scored_chunks
        if item[0] > 0
    ]

    irrelevant_chunks = [
        item[2]
        for item in scored_chunks
        if item[0] == 0
    ]

    # If there are no relevant chunks,
    # preserve the original order.
    if not relevant_chunks:
        return chunks.copy()

    # If there is only one relevant chunk,
    # put it at the beginning.
    if len(relevant_chunks) == 1:
        return relevant_chunks + irrelevant_chunks

    # Distribute relevant chunks between the
    # beginning and the end.
    beginning = []
    ending = []

    for index, chunk in enumerate(relevant_chunks):
        if index % 2 == 0:
            beginning.append(chunk)
        else:
            ending.append(chunk)

    # Less relevant chunks stay in the middle.
    return beginning + irrelevant_chunks + ending


def build_context(chunks: list[dict]) -> str:
    context_parts = []

    for chunk in chunks:
        context_parts.append(
            f"[source_id: {chunk['source_id']}]\n"
            f"{chunk['text']}"
        )

    return "\n\n".join(context_parts)


def extract_json(text: str) -> dict:
    """
    Extract JSON even if the model returns it inside
    a markdown code block.
    """

    text = text.strip()

    if text.startswith("```"):
        text = re.sub(
            r"^```(?:json)?",
            "",
            text
        )

        text = re.sub(
            r"```$",
            "",
            text
        )

        text = text.strip()

    return json.loads(text)


def validate_result(
    result: dict,
    chunks: list[dict]
) -> dict:
    """
    Validate the model's structured response.

    Source IDs are accepted only when they actually
    exist in the supplied chunks.

    Partial answers and unresolved conflicts
    are preserved.
    """

    valid_source_ids = {
        chunk["source_id"]
        for chunk in chunks
    }

    returned_sources = result.get(
        "sources",
        []
    )

    valid_sources = [
        source
        for source in returned_sources
        if source in valid_source_ids
    ]

    answered = bool(
        result.get("answered", False)
    )

    answer = str(
        result.get("answer", "")
    ).strip()

    # Empty model response.
    if not answer:
        return {
            "answer": ABSTAIN_MESSAGE,
            "sources": [],
            "answered": False
        }

    # If the model says the complete question
    # is answered, at least one valid source
    # must support it.
    if answered and not valid_sources:
        return {
            "answer": ABSTAIN_MESSAGE,
            "sources": [],
            "answered": False
        }

    # Preserve partial answers and unresolved
    # conflicts.
    return {
        "answer": answer,
        "sources": valid_sources,
        "answered": answered
    }


def generate_answer(
    question: str,
    chunks: list[dict]
) -> dict:
    """
    Generate a grounded answer from retrieved chunks.

    Returns:

    {
        "answer": str,
        "sources": list[str],
        "answered": bool
    }
    """

    # Empty question.
    if not question.strip():
        return {
            "answer": ABSTAIN_MESSAGE,
            "sources": [],
            "answered": False
        }

    # No retrieved context.
    if not chunks:
        return {
            "answer": ABSTAIN_MESSAGE,
            "sources": [],
            "answered": False
        }

    # Order retrieved chunks before building
    # the final context.
    ordered_chunks = order_chunks(
        question,
        chunks
    )

    context = build_context(
        ordered_chunks
    )

    prompt = f"""
You are a grounded answer generator.

Answer the user's question using ONLY the supplied context.

STRICT RULES:

1. Use only information explicitly supported by
   the supplied context.

2. Do not use outside knowledge.

3. Do not guess or assume missing information.

4. If the context contains enough information to
   answer the complete question, answer it and set
   "answered" to true.

5. If the context contains only part of the
   information needed, answer the supported part
   and clearly state which information is missing.

6. For a partial answer, set "answered" to false
   because the complete question cannot be answered.

7. If the context contains no information that
   answers the question, use exactly:

   "{ABSTAIN_MESSAGE}"

8. When answering, cite the supporting source IDs
   in the answer using this format:

   [source_id]

9. Return only source IDs that actually appear
   in the supplied context.

10. Never invent source IDs.

11. If multiple sources support the answer,
    cite all relevant sources.

12. If sources directly conflict, do not silently
    choose one.

13. If the conflict cannot be resolved from the
    supplied context, explain the conflict and
    cite all conflicting sources.

14. For an unresolved conflict, set "answered"
    to false.

15. Return ONLY valid JSON.

16. The JSON must contain exactly these fields:

    "answer"
    "sources"
    "answered"


Expected JSON format:

{{
    "answer": "The company provides 20 days of annual leave [source-001].",
    "sources": ["source-001"],
    "answered": true
}}


For a partial answer:

{{
    "answer": "The Basic plan costs $10 per month [product-001]. The number of included projects is not available in the supplied context.",
    "sources": ["product-001"],
    "answered": false
}}


For an unanswerable question:

{{
    "answer": "{ABSTAIN_MESSAGE}",
    "sources": [],
    "answered": false
}}


For an unresolved conflict:

{{
    "answer": "The supplied sources contain conflicting information...",
    "sources": ["source-001", "source-002"],
    "answered": false
}}


Supplied Context:

{context}


User Question:

{question}
"""

    response = client.models.generate_content(
        model=MODEL,
        contents=prompt
    )

    result = extract_json(
        response.text
    )

    return validate_result(
        result,
        chunks
    )