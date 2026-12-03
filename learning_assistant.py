"""Intelligent Online Learning Assistant - core prototype (Group B2, MCA, NIET)
Module 3: recommender | Module 4: intent chatbot + quiz | Module 5: prompt layer
Run:  python learning_assistant.py          (interactive)
      python learning_assistant.py --test   (self-test)"""
import json, os, re, sys

PROFILE_FILE = "profile.json"

# ---- Knowledge base: topic -> (explanation, example, summary) ----
KB = {
 "machine learning": (
    "Machine learning lets a computer learn patterns from data "
    "instead of following fixed rules.",
    "A spam filter learns from thousands of labelled emails to detect new spam.",
    "Computers learn from data; more good data usually gives better predictions."),
 "neural network": (
    "A neural network is a set of connected layers of simple units that "
    "learn weights from examples.",
    "A handwriting recogniser maps pixel values to the digits 0-9.",
    "Layers of units, trained on examples, adjust weights to reduce error."),
 "overfitting": (
    "Overfitting happens when a model memorises training data and "
    "performs poorly on new data.",
    "A student who memorises last year's paper but fails when questions change.",
    "Model fits training data too closely; fix with more data or simpler models."),
 "prompt engineering": (
    "Prompt engineering is the skill of writing clear instructions so an "
    "AI model gives useful output.",
    "Asking 'Explain overfitting in 3 lines for a beginner' instead of "
    "'Tell me about AI'.",
    "Clear role, task, constraints and format give better AI answers."),
 "few-shot prompting": (
    "Few-shot prompting adds a few solved examples to the prompt so the "
    "model copies the pattern.",
    "Giving two translated sentences before asking for the third translation.",
    "Show examples inside the prompt to guide the output style."),
 "chain of thought": (
    "Chain-of-thought prompting asks the model to reason step by step "
    "before giving the final answer.",
    "Adding 'think step by step' to a maths word problem.",
    "Step-by-step reasoning improves accuracy on multi-step problems."),
}
QUIZ = {  # topic -> [(question, options, correct index, explanation)]
 "machine learning": [
    ("Machine learning mainly learns from:",
     ["Fixed rules", "Data", "Hardware"], 1,
     "Models learn patterns from data."),
    ("Spam filtering is an example of:",
     ["Machine learning", "Compiling", "Networking"], 0,
     "The filter learns from labelled emails.")],
 "overfitting": [
    ("An overfitted model performs badly on:",
     ["Training data", "New data", "Both"], 1,
     "It memorised training data."),
    ("A common fix for overfitting is:",
     ["Less data", "More data", "Longer training"], 1,
     "More varied data helps generalisation.")],
 "prompt engineering": [
    ("A good prompt should include:",
     ["Clear task and format", "Only keywords", "Random text"], 0,
     "Clarity improves output quality."),
    ("Few-shot prompting uses:",
     ["No examples", "Solved examples", "Images only"], 1,
     "Examples guide the model.")],
}
LEVELS = [("easy", "notes/video", "basics"),
          ("medium", "worked example", "applied examples"),
          ("hard", "challenge MCQs", "advanced problems")]
RESOURCES = [(t, lv, fm, f"{t.title()} - {nm}")
             for t in KB for lv, fm, nm in LEVELS]

# ---- Module 5: prompt layer ----
TEMPLATE = ("Role: You are a patient tutor for a {level} learner.\n"
            "Task: {task} the topic '{topic}'.\n"
            "Constraints: use simple words; at most {limit} words; "
            "do not invent facts; say 'I am not sure' if unsure.\n"
            "Format: {fmt}\nStudent question: {query}")
TASKS = {"explain": ("Explain", "short paragraph and one-line takeaway", 80),
         "example": ("Give one real-life example of",
                     "example, then why it fits", 60),
         "summarise": ("Summarise", "three bullet points", 50)}
LEVEL_NAME = {"easy": "beginner", "medium": "intermediate", "hard": "advanced"}

def build_prompt(intent, topic, level, query):
    task, fmt, limit = TASKS[intent]
    return TEMPLATE.format(level=LEVEL_NAME[level], task=task, topic=topic,
                           limit=limit, fmt=fmt, query=query)

# ---- Module 4: intent recognition and answering ----
INTENTS = [
    ("quiz", ["quiz", "test me", "mcq", "practice"]),
    ("numerical", ["calculate", "how many", "out of", "percent", "%"]),
    ("example", ["example", "for instance", "illustrate"]),
    ("summarise", ["summarise", "summarize", "summary", "in brief"]),
    ("explain", ["explain", "what is", "what are", "define", "meaning",
                 "how does"])]

def classify_intent(query):
    q = query.lower()
    for name, words in INTENTS:
        if any(w in q for w in words):
            return name
    return "unknown"

def find_topic(query):
    q = query.lower()
    hits = [t for t in KB if t in q]
    return max(hits, key=len) if hits else None

def answer(query, level="easy"):
    """Return (intent, topic, prompt, reply)."""
    intent, topic = classify_intent(query), find_topic(query)
    if intent == "numerical":
        m = re.search(r"(\d+(?:\.\d+)?)\s*out of\s*(\d+(?:\.\d+)?)",
                      query.lower())
        if m and float(m.group(2)) > 0:
            a, b = float(m.group(1)), float(m.group(2))
            return intent, topic, "", f"{a:g} out of {b:g} is {a / b * 100:.1f}%."
        return intent, topic, "", "Please give the numbers as 'x out of y'."
    if intent in TASKS and topic:
        i = {"explain": 0, "example": 1, "summarise": 2}[intent]
        prompt = build_prompt(intent, topic, level, query)
        return intent, topic, prompt, KB[topic][i]
    if intent == "quiz":
        if topic in QUIZ:
            return intent, topic, "", "Starting a quiz."
        return intent, topic, "", "Quiz topics: " + ", ".join(QUIZ)
    return intent, topic, "", "I am not sure. Try asking about: " + ", ".join(KB)

def run_quiz(topic, pick):
    """pick(question, options) -> chosen index. Returns score in percent."""
    right = 0
    for q, opts, ans, why in QUIZ[topic]:
        ok = pick(q, opts) == ans
        right += ok
        print(("Correct. " if ok else "Wrong. ") + why)
    return right / len(QUIZ[topic]) * 100

# ---- Module 3: profile and recommender ----
def load_profile():
    if os.path.exists(PROFILE_FILE):
        return json.load(open(PROFILE_FILE))
    return {}

def save_profile(p):
    with open(PROFILE_FILE, "w") as f:
        json.dump(p, f, indent=1)

def level_for(score):
    return "easy" if score < 40 else ("medium" if score <= 70 else "hard")

def recommend(topic, score):
    lv = level_for(score)
    return [r for r in RESOURCES if r[0] == topic and r[1] == lv]

def update_profile(topic, score):
    p = load_profile()
    p.setdefault(topic, []).append(score)
    save_profile(p)

def show_progress():
    p = load_profile()
    for t, s in p.items():
        print(f"{t:20} attempts={len(s)} last={s[-1]:.0f}% "
              f"change={s[-1] - s[0]:+.0f}%")
    if not p:
        print("No progress recorded yet.")

# ---- Self-test and main ----
def selftest():
    global PROFILE_FILE
    PROFILE_FILE = "test_profile.json"
    if os.path.exists(PROFILE_FILE):
        os.remove(PROFILE_FILE)
    p6 = answer("what is overfitting", "medium")[2]
    checks = [
     ("T1 explain intent",
      classify_intent("Explain overfitting") == "explain"),
     ("T2 example intent",
      classify_intent("Give an example of machine learning") == "example"),
     ("T3 summarise + quiz intent",
      classify_intent("summary of neural network") == "summarise"
      and classify_intent("quiz me on overfitting") == "quiz"),
     ("T4 numerical answer",
      answer("I got 45 out of 50, calculate percent")[3]
      == "45 out of 50 is 90.0%."),
     ("T5 unknown query fallback",
      answer("tell me a joke")[3].startswith("I am not sure")),
     ("T6 prompt has constraints",
      "Constraints:" in p6 and "intermediate" in p6),
     ("T7 recommender levels",
      [level_for(s) for s in (39, 40, 70, 71)]
      == ["easy", "medium", "medium", "hard"]),
     ("T8 quiz scoring",
      run_quiz("overfitting", lambda q, o: 1) == 100.0),
     ("T9 profile persistence",
      (update_profile("overfitting", 35), update_profile("overfitting", 60),
       load_profile()["overfitting"] == [35, 60])[2]),
     ("T10 recommendation after quiz",
      recommend("overfitting", 35)[0][1] == "easy"),
    ]
    for name, ok in checks:
        print(("PASS  " if ok else "FAIL  ") + name)
    os.remove(PROFILE_FILE)
    print(f"{sum(ok for _, ok in checks)}/{len(checks)} tests passed")

def ask_user(q, opts):
    for i, o in enumerate(opts, 1):
        print(f"  {i}. {o}")
    return int(input(q + " > ")) - 1

def main():
    level = "easy"
    while True:
        try:
            print("\n1.Ask  2.Quiz  3.Progress  0.Exit")
            ch = input("Choice: ").strip()
            if ch == "1":
                intent, topic, prompt, reply = answer(input("Question: "), level)
                print(f"[intent={intent}, topic={topic}]\n{reply}")
            elif ch == "2":
                t = input("Topic " + str(list(QUIZ)) + ": ").strip().lower()
                if t in QUIZ:
                    s = run_quiz(t, ask_user)
                    update_profile(t, s)
                    level = level_for(s)
                    print(f"Score {s:.0f}%. Next level: {level}")
                    for r in recommend(t, s):
                        print("Recommended:", r[3], f"({r[2]})")
            elif ch == "3":
                show_progress()
            elif ch == "0":
                break
        except (EOFError, KeyboardInterrupt):
            break
        except ValueError:
            print("Please enter a number.")

if __name__ == "__main__":
    selftest() if "--test" in sys.argv else main()
