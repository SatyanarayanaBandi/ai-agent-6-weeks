from grounded_answer import generate_answer
from retriever_client import RetrieverClient
from observability import RequestMetrics


class AskService:
    def __init__(self):
        self.retriever = RetrieverClient()

    def ask(self, question: str) -> dict:
        metrics = RequestMetrics(question)

        chunks = self.retriever.retrieve(question)

        result = generate_answer(
            question,
            chunks
        )

        answer = result.get("answer", "")

        metrics_data = metrics.finish(
            answer=answer,
            chunks=chunks,
        )

        return {
            **result,
            **metrics_data,
        }