import subprocess

def ollama_chat(model: str, prompt: str) -> str:
    try:
        result = subprocess.run(
            ["ollama", "run", model],
            input=prompt,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=True
        )
        return result.stdout.strip()
    except Exception as e:
        return f"(LLM error) {e}"

def explain_choice(model: str, source_col: str, target_col: str, signals: dict, risks: list):
    prompt = f"""
Explain to a non-technical stakeholder why we mapped:
SOURCE "{source_col}" -> TARGET "{target_col}"

Signals: {signals}
Risk flags: {risks}

Also suggest any transformation needed (if any).
Answer in 4 bullet points max.
"""
    return ollama_chat(model, prompt)

def explain_rejection(model: str, source_col: str, best_guess: str, best_score: float, threshold: float, risks: list):
    prompt = f"""
Explain why SOURCE "{source_col}" was NOT mapped.
Best guess was "{best_guess}" with score {best_score}, below threshold {threshold}.
Risk flags: {risks}

Answer in plain language in 3 bullets.
"""
    return ollama_chat(model, prompt)
