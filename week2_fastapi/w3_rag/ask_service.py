from grounded_answer import generate_answer
from retriever_client import RetrieverClient


class AskService:
    def __init__(self):
        self.retriever = RetrieverClient()

    def ask(self, question: str) -> dict:
        chunks = self.retriever.retrieve(question)

        result = generate_answer(
            question,
            chunks
        )

        return result
