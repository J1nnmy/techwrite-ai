"""
generate_comparison.py

Generates a genuine Before & After comparison:

  BASELINE  — naive prompt: a casual one-liner with no expert framing,
               no outline, no structure requirement. This represents the
               state BEFORE any prompt engineering or DSPy optimization.

  OPTIMIZED — full DSPy pipeline: ChainOfThought + BootstrapFewShot
               compiled demos + structured Signature with outline.
               This is the state AFTER using TechWrite AI.
"""

import json
import time
import dspy
from dspy_pipeline import BlogGenerator

# dspy_pipeline already configures dspy.settings.lm at import time.
# Re-use that same LM instance — no need to create a second connection.
lm = dspy.settings.lm

TOPIC   = "Building a Vector Search Engine with FAISS"
OUTLINE = (
    "1. Introduction to Vector Search\n"
    "2. Installing and Setting Up FAISS\n"
    "3. Building the Index: Flat vs IVF\n"
    "4. Handling Edge Cases (empty queries, dimension mismatch)\n"
    "5. Benchmarking Search Latency\n"
    "6. Conclusion and Next Steps"
)
OUTPUT_FILE = "comparison_output.json"

print("=" * 60)
print("TechWrite AI — Naive Baseline vs DSPy Optimized")
print("=" * 60)
print(f"Topic: {TOPIC}\n")

# ==========================================
# BASELINE: raw one-liner, no engineering
# ==========================================
print("[1/2] Generating NAIVE BASELINE (raw prompt, no structure)...")
t0 = time.time()

naive_prompt = f"Write a blog post about {TOPIC}."

try:
    result = lm(naive_prompt)
    baseline_text = result[0] if isinstance(result, list) else str(result)
except Exception as e:
    baseline_text = f"[Generation failed: {e}]"

baseline_time = round(time.time() - t0, 1)
print(f"   Done in {baseline_time}s. Length: {len(baseline_text)} chars.\n")

# ==========================================
# OPTIMIZED: full DSPy pipeline
# ==========================================
print("[2/2] Generating OPTIMIZED output (DSPy pipeline + compiled demos)...")
t0 = time.time()

optimized_module = BlogGenerator()
try:
    optimized_module.load("optimized_blog_generator.json")
    optimized_result = optimized_module(topic=TOPIC, outline=OUTLINE)
    optimized_text   = optimized_result.blog_body
except Exception as e:
    optimized_text = f"[Generation failed: {e}]"

optimized_time = round(time.time() - t0, 1)
print(f"   Done in {optimized_time}s. Length: {len(optimized_text)} chars.\n")

# ==========================================
# Save
# ==========================================
output = {
    "topic":   TOPIC,
    "outline": OUTLINE,
    "baseline": {
        "method":          "Naive Prompt — Write a blog post about X.",
        "text":            baseline_text,
        "generation_time": baseline_time,
    },
    "optimized": {
        "method":          "DSPy ChainOfThought + BootstrapFewShot (4 compiled demos)",
        "text":            optimized_text,
        "generation_time": optimized_time,
    },
}

with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
    json.dump(output, f, ensure_ascii=False, indent=2)

print(f"✅ Saved to {OUTPUT_FILE}")
