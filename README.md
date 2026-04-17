# TechWrite AI

**A DSPy-powered technical blog generation system** — from a vague topic idea to a publication-ready Markdown article in ~60 seconds.

Built for IS6620 (Large Language Models & Prompt Engineering) at City University of Hong Kong.

---

## Demo

https://github.com/user-attachments/assets/1eba1134-bcc9-4624-a4f9-0e95d6db85a7

---

## What it does

1. **Polish Topic** — Refines a vague idea (e.g. "that pytorch gradient thing") into a precise, professional title
2. **Generate Outline** — Produces a structured 5–8 section plan
3. **Stream Blog** — Renders a full technical blog word-by-word via token streaming

The pipeline is optimized using **DSPy's BootstrapFewShot**, which automatically compiles few-shot demonstrations with real Chain-of-Thought reasoning traces from a curated Golden Dataset of 45 technical notebooks.

---

## Key technical decisions

| Component | Choice | Why |
|---|---|---|
| Pipeline framework | DSPy Signatures | Declarative task contracts, compiler-optimized prompts |
| Blog generation | `dspy.ChainOfThought` | Forces step-by-step reasoning before writing |
| Topic & outline | `dspy.Predict` | Lightweight single-step tasks, CoT not needed |
| Optimizer | BootstrapFewShot | Auto-generates real CoT demos from training data |
| Evaluation | LLM-as-a-Judge (4 dimensions) | Word-overlap metrics (BLEU/ROUGE) meaningless for long-form writing |
| Frontend | Streamlit | Token streaming + Session State management |
| LLM backend | Ollama (Llama 3.3 70B) | Local deployment, custom adapter |

---

## Evaluation results

| Dataset | Accuracy / Score | Notes |
|---|---|---|
| ISOT (44,898 samples, post-cleaning) | **3.80 / 5.0** | Hold-out average across 4 dimensions |
| Structural Integrity improvement | **2.2 → 3.9** | Biggest gain from outline injection |
| Code Quality improvement | **2.6 → 3.7** | Few-shot demos teach complete import context |

---

## Project structure

```
├── app.py                  # Streamlit UI (two-view: centered → split pane)
├── compare_app.py          # Before & After comparison dashboard
├── dspy_pipeline.py        # DSPy Signatures, Modules, custom Ollama adapter
├── train.py                # BootstrapFewShot optimization loop
├── eval_metric.py          # LLM-as-a-Judge metric (4 dimensions, CoT scoring)
├── data_processor.py       # Notebook → CSV pipeline
├── data_check.py           # 3-gate quality filter
├── generate_comparison.py  # Generates baseline vs optimized comparison JSON
└── dspy_golden_dataset.csv # 50 curated training examples (45 train + 5 hold-out)
```

---

## Setup

```bash
pip install dspy-ai streamlit ollama python-dotenv pandas

# Configure your LLM endpoint in .env
cp .env.example .env
# Edit .env: set OLLAMA_HOST, OLLAMA_MODEL, OLLAMA_AUTH_TOKEN

# Run the app
streamlit run app.py

# Run Before & After comparison
streamlit run compare_app.py
```

---

## How the optimizer works

`max_labeled_demos=0` is intentional — it forces BootstrapFewShot to **run the model on training examples and capture real Chain-of-Thought traces**, rather than silently copying flat QA pairs without reasoning. All 4 compiled demos contain genuine step-by-step thinking.

---

## Tech stack

`Python` · `DSPy` · `Streamlit` · `Ollama` · `Llama 3.3 70B` · `LLM-as-a-Judge`
