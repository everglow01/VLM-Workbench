def build_prompt(json_text: str, question: str = "") -> str:
    base = (
        "You are given a structured scene analysis (JSON) produced by a vision-language model.\n"
        "Write a concise English paragraph (3-5 sentences) summarizing the key observations: "
        "scene context, notable objects, and any risks or feasibility notes. "
        "Do not invent facts that are not in the JSON. Do not output JSON or markdown.\n\n"
        f"Scene analysis:\n{json_text}\n"
    )

    q = question.strip()
    if not q:
        return base + "\nOutput only the summary paragraph."

    return (
        base
        + f"\nThen answer the user's question based strictly on the analysis above.\n"
        + f"User question: {q}\n\n"
        + "Format your response exactly as:\n"
        + "Summary: <one paragraph>\n\n"
        + "Answer: <your answer to the question>"
    )
