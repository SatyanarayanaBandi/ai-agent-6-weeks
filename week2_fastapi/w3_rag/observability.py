import time


# Simple approximate token estimator.
# The exact token count depends on the provider tokenizer.
def estimate_tokens(text: str) -> int:
    if not text:
        return 0

    # Rough English approximation:
    # approximately 4 characters per token.
    return max(1, (len(text) + 3) // 4)


def estimate_cost(
    input_tokens: int,
    output_tokens: int,
    input_price_per_million: float = 0.0,
    output_price_per_million: float = 0.0,
) -> float:

    input_cost = (
        input_tokens / 1_000_000
    ) * input_price_per_million

    output_cost = (
        output_tokens / 1_000_000
    ) * output_price_per_million

    return round(
        input_cost + output_cost,
        8
    )


class RequestMetrics:

    def __init__(self, question: str):
        self.question = question
        self.start_time = time.perf_counter()

    def finish(
        self,
        answer: str,
        chunks: list[dict],
    ) -> dict:

        latency_ms = round(
            (time.perf_counter() - self.start_time) * 1000,
            2,
        )

        context_text = "\n".join(
            chunk.get("text", "")
            for chunk in chunks
        )

        input_text = (
            self.question
            + "\n"
            + context_text
        )

        input_tokens = estimate_tokens(input_text)
        output_tokens = estimate_tokens(answer)

        total_tokens = (
            input_tokens + output_tokens
        )

        return {
            "latency_ms": latency_ms,
            "input_tokens_est": input_tokens,
            "output_tokens_est": output_tokens,
            "total_tokens_est": total_tokens,
            "estimated_cost_usd": estimate_cost(
                input_tokens,
                output_tokens,
            ),
        }