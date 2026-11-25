from grounded_answer import generate_answer


ABSTAIN_MESSAGE = (
    "The information is not available in the supplied context."
)


def check(
    test_name: str,
    result: dict,
    expected_answered: bool,
    expected_sources: list[str],
    expected_text: str | None = None
):
    passed = True

    if result["answered"] != expected_answered:
        passed = False

    if result["sources"] != expected_sources:
        passed = False

    if expected_text is not None:
        if expected_text.lower() not in result["answer"].lower():
            passed = False

    status = "PASS" if passed else "FAIL"

    print(f"{status}: {test_name}")
    print(f"Result: {result}")
    print()

    return passed


def main():
    passed = 0
    total = 10

    # --------------------------------------------------
    # TEST 1: Answerable - Annual Leave
    # --------------------------------------------------

    chunks = [
        {
            "text": "The company provides 20 days of annual paid leave.",
            "source_id": "leave-001"
        }
    ]

    result = generate_answer(
        "How many days of annual leave does the company provide?",
        chunks
    )

    if check(
        "Test 1 - Annual leave",
        result,
        True,
        ["leave-001"],
        "20 days"
    ):
        passed += 1

    # --------------------------------------------------
    # TEST 2: Answerable - Company Founded
    # --------------------------------------------------

    chunks = [
        {
            "text": "The company was founded in 2015.",
            "source_id": "company-001"
        }
    ]

    result = generate_answer(
        "When was the company founded?",
        chunks
    )

    if check(
        "Test 2 - Company founded",
        result,
        True,
        ["company-001"],
        "2015"
    ):
        passed += 1

    # --------------------------------------------------
    # TEST 3: Answerable - Multiple Sources
    # --------------------------------------------------

    chunks = [
        {
            "text": "The Basic plan costs $10 per month.",
            "source_id": "product-001"
        },
        {
            "text": "The Basic plan includes 10 projects.",
            "source_id": "product-002"
        }
    ]

    result = generate_answer(
        "How much does the Basic plan cost and how many projects does it include?",
        chunks
    )

    if check(
        "Test 3 - Multiple sources",
        result,
        True,
        ["product-001", "product-002"],
        "$10"
    ):
        passed += 1

    # --------------------------------------------------
    # TEST 4: Answerable - Security Training
    # --------------------------------------------------

    chunks = [
        {
            "text": "All employees must complete security training within 30 days.",
            "source_id": "policy-007"
        }
    ]

    result = generate_answer(
        "How many days do employees have to complete security training?",
        chunks
    )

    if check(
        "Test 4 - Security training",
        result,
        True,
        ["policy-007"],
        "30 days"
    ):
        passed += 1

    # --------------------------------------------------
    # TEST 5: Answerable - Support Days
    # --------------------------------------------------

    chunks = [
        {
            "text": "Customer support is available Monday through Friday.",
            "source_id": "support-001"
        }
    ]

    result = generate_answer(
        "Which days is customer support available?",
        chunks
    )

    if check(
        "Test 5 - Support days",
        result,
        True,
        ["support-001"],
        "Monday"
    ):
        passed += 1

    # --------------------------------------------------
    # TEST 6: Unanswerable - Maternity Leave
    # --------------------------------------------------

    chunks = [
        {
            "text": "The company provides health insurance to employees.",
            "source_id": "health-001"
        }
    ]

    result = generate_answer(
        "How many weeks of maternity leave are provided?",
        chunks
    )

    if check(
        "Test 6 - Maternity leave",
        result,
        False,
        [],
        ABSTAIN_MESSAGE
    ):
        passed += 1

    # --------------------------------------------------
    # TEST 7: Unanswerable - Support Opening Time
    # --------------------------------------------------

    chunks = [
        {
            "text": "Customer support is available Monday through Friday.",
            "source_id": "support-002"
        }
    ]

    result = generate_answer(
        "What time does customer support open?",
        chunks
    )

    if check(
        "Test 7 - Support opening time",
        result,
        False,
        [],
        ABSTAIN_MESSAGE
    ):
        passed += 1

    # --------------------------------------------------
    # TEST 8: Unanswerable - Annual Revenue
    # --------------------------------------------------

    chunks = [
        {
            "text": "The company was founded in 2015.",
            "source_id": "company-002"
        },
        {
            "text": "The company currently has 500 employees.",
            "source_id": "company-003"
        }
    ]

    result = generate_answer(
        "What is the company's annual revenue?",
        chunks
    )

    if check(
        "Test 8 - Annual revenue",
        result,
        False,
        [],
        ABSTAIN_MESSAGE
    ):
        passed += 1

    # --------------------------------------------------
    # TEST 9: Unanswerable - Employee Count
    # --------------------------------------------------

    chunks = [
        {
            "text": "The company uses Python and Java for backend development.",
            "source_id": "tech-001"
        }
    ]

    result = generate_answer(
        "How many employees does the company have?",
        chunks
    )

    if check(
        "Test 9 - Employee count",
        result,
        False,
        [],
        ABSTAIN_MESSAGE
    ):
        passed += 1

    # --------------------------------------------------
    # TEST 10: Unanswerable - Office Location
    # --------------------------------------------------

    chunks = [
        {
            "text": "The company provides 30 days of annual leave.",
            "source_id": "leave-002"
        }
    ]

    result = generate_answer(
        "Where are the company's offices located?",
        chunks
    )

    if check(
        "Test 10 - Office location",
        result,
        False,
        [],
        ABSTAIN_MESSAGE
    ):
        passed += 1

    # --------------------------------------------------
    # FINAL RESULT
    # --------------------------------------------------

    print("=" * 50)
    print(f"TOTAL TESTS: {total}")
    print(f"PASSED: {passed}")
    print(f"FAILED: {total - passed}")

    if passed == total:
        print("ALL TESTS PASSED")
    else:
        print("SOME TESTS FAILED")


if __name__ == "__main__":
    main()