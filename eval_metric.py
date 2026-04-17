import re
import dspy

# ==========================================
# 1. Define LLM-as-a-Judge Signature
# ==========================================
class AssessBlogQuality(dspy.Signature):
    """You are a strict, expert-level technical blog reviewer. Your task is to evaluate an AI-generated technical blog based on the given topic and outline.
    You must assess the blog across four dimensions: Technical Accuracy, Code Quality, Structural Integrity, and Readability.

    Strictly assign a single integer score from 1 to 5 based on the following criteria.

    ============================================================
    EVALUATION DIMENSIONS
    ============================================================

    A. Technical Accuracy
    Assess whether the blog's statements, explanations, terminology, APIs, architecture descriptions, and recommendations are correct, precise, and appropriate for the topic.
    Consider: factual correctness, correctness of terminology, API/library/framework usage accuracy, absence of hallucinated functions/tools/flags/versions/behaviors, correct explanation of constraints/assumptions/trade-offs, correct treatment of edge cases/failure modes/limitations, and consistency between prose and code.

    B. Code Quality
    Assess whether the code is valid, coherent, relevant, complete enough to be useful, and explained appropriately.
    Consider: syntactic plausibility, logical correctness, completeness of imports/setup/context, whether the code matches the prose, variable naming clarity, comments and explanation quality, handling of errors and edge cases, security/safety/maintainability and best practices, and whether the code is tutorial-appropriate rather than decorative.

    C. Structural Integrity
    Assess whether the article follows the requested topic and outline in a logically complete and orderly way.
    Consider: adherence to the provided outline, presence of required sections, sensible sequencing of concepts, progression from setup to explanation to implementation to conclusion, whether examples are placed where readers need them, whether headings actually correspond to the content beneath them, and whether the blog feels complete rather than fragmented or stitched together.

    D. Readability
    Assess whether the article is understandable, well-paced, and suitable for its intended technical audience.
    Consider: clarity of explanations, paragraph flow, transition quality, avoidance of needless repetition and vague filler, tone appropriateness, effective markdown usage, scannability, and whether the article helps readers understand both the "how" and the "why".

    ============================================================
    SCORING SCALE WITH PER-DIMENSION ANCHORS
    ============================================================

    Score 1 — Unacceptable
    The blog is fundamentally broken as a technical article.
    - Technical Accuracy: Fails catastrophically — major factual errors, fabricated APIs or commands, contradictory claims, wrong explanation of core concepts, content that would mislead a reader attempting implementation.
    - Code Quality: Fails catastrophically — missing code when code is necessary, code is pure placeholder text, syntactically broken in obvious ways, impossible imports or nonexistent methods.
    - Structural Integrity: Fails catastrophically — outline ignored, no meaningful tutorial progression, sections missing or randomly ordered, no usable beginning-middle-end structure.
    - Readability: Fails catastrophically — unreadable or nearly unreadable, severe grammatical confusion, no meaningful transitions, dense shapeless text or disjoint fragments.

    Score 2 — Poor
    The blog is recognizable as an attempt but inadequate as a serious technical blog.
    - Technical Accuracy: Weak and uneven — mostly high-level claims without sufficient precision, important details missing, clear oversimplifications present, limitations and caveats not properly acknowledged.
    - Code Quality: Weak — code may be present but incomplete, missing imports/setup/dependencies, code explanations are minimal or generic, may contain obvious logic issues, little to no error handling or best-practice framing.
    - Structural Integrity: Weak — some required sections exist but major sections are missing or skeletal, ordering may be clumsy, headings exist without meaningful content beneath them, the blog feels rushed or only partially assembled.
    - Readability: Below acceptable — writing is understandable in places but shallow or awkward, transitions are weak, relies on generic phrases such as "simply," "just," or "basically" instead of actual teaching.

    Score 3 — Acceptable
    The blog is basically correct, on-topic, and usable, but not notably strong.
    - Technical Accuracy: Acceptable but limited — core claims are mostly correct, terminology generally used properly, no major hallucinations, but technical detail is thin and nuanced points or advanced constraints may be omitted. Safe enough for learning, but not authoritative.
    - Code Quality: Acceptable but not strong — code is present and mostly coherent, examples generally match the prose, code is plausible and may run with minor adjustments, imports/setup may be included but not always comprehensively, edge cases and production concerns are mostly ignored.
    - Structural Integrity: Acceptable — most or all outline sections are represented, sequencing generally makes sense, headings are reasonably aligned with content, but some sections may be too short, imbalanced, or formulaic.
    - Readability: Acceptable — understandable to the intended reader, prose is clear enough but not elegant, transitions are serviceable, markdown is used correctly at a basic level, readable but not especially engaging or memorable.

    Score 4 — Good
    The blog is strong, technically solid, well-structured, and genuinely useful to practitioners.
    - Technical Accuracy: Strong — explanations are precise and materially correct, terminology is accurate and consistent, no significant hallucinations or misleading simplifications, constraints and trade-offs are acknowledged, implementation choices are justified, demonstrates real understanding rather than template imitation.
    - Code Quality: Strong — code is coherent, relevant, and mostly executable, includes important context such as imports/configuration/setup, structure is maintainable and readable, naming is sensible, comments are useful rather than decorative, basic error handling and defensive considerations are present where appropriate, reflects good practice for the chosen language/framework.
    - Structural Integrity: Strong — outline is followed closely and intelligently, sections are complete and appropriately sized, progression is logical and reader-centered, examples are introduced at the right time, article does not feel stitched together or padded, conclusion meaningfully closes the tutorial.
    - Readability: Strong — prose is clear, controlled, and appropriately technical, concepts are broken down well, transitions are smooth, markdown formatting improves scannability, easy to navigate and rewarding to read, explanations go beyond surface description.

    Score 5 — Excellent / Production-Ready
    Exceptionally strong across all four dimensions with little or no meaningful weakness.
    - Technical Accuracy: Excellent — no meaningful factual errors, no fabricated behaviors, nuanced understanding is evident, trade-offs/limitations/edge cases/operational realities are all addressed, explanations are precise enough for expert readers while still accessible to the target audience.
    - Code Quality: Excellent — code is robust and realistic, all important dependencies/imports/setup are present, code and prose are perfectly aligned, defensive programming and edge handling are included where relevant, comments are concise and valuable, examples are reusable and pedagogically strong, troubleshooting advice or common pitfalls are included.
    - Structural Integrity: Excellent — outline is fully respected and executed at a high level, every section has a clear purpose, progression is natural and pedagogically strong, no missing/dead/disproportionate sections, introduction sets expectations properly, conclusion synthesizes the technical lesson rather than merely ending the article.
    - Readability: Excellent — highly readable for the intended audience, dense when necessary but never muddy, complex ideas are made digestible without oversimplification, excellent use of headings/lists/bolding/code fences/spacing, writing feels expert, confident, and reader-aware.
    """

    topic = dspy.InputField(desc="The requested technical topic.")
    outline = dspy.InputField(desc="The requested structure/outline.")
    generated_blog = dspy.InputField(desc="The actual Markdown blog generated by the AI.")

    assessment = dspy.OutputField(
        desc="A detailed explanation of why this score is given, referencing specific flaws or merits across all 4 dimensions.")
    score = dspy.OutputField(desc="A single integer between 1 and 5.")


# Create judge once at module level — avoids re-instantiating on every metric call
_judge = dspy.ChainOfThought(AssessBlogQuality)


# ==========================================
# 2. Metric Function for DSPy Optimizer
# ==========================================
def llm_judge_metric(example, pred, trace=None):
    """
    Standard interface function for DSPy optimizers.
    Returns a normalized score in [0.0, 1.0].
    """
    result = _judge(
        topic=example.topic,
        outline=example.outline,
        generated_blog=pred.blog_body
    )

    try:
        score_str = str(result.score).strip()

        # Robust parsing: prefer a bare 1-5 digit first, fall back to extracting
        # the first digit found. Avoids "4/5" -> "45" -> wrong clamp.
        match = re.search(r'\b([1-5])\b', score_str)
        if match:
            score_int = int(match.group(1))
        else:
            # Last resort: grab all digits and take the first one
            digits = re.findall(r'\d', score_str)
            score_int = int(digits[0]) if digits else 3
            score_int = max(1, min(5, score_int))

        normalized_score = score_int / 5.0

        print(f"\n[Judge Assessment]: {result.assessment}")
        print(f"[Judge Score]: {score_int}/5 (Normalized: {normalized_score})\n")

        return normalized_score

    except Exception as e:
        print(f"\n[Warning] Failed to parse score. Raw output: {result.score}. Error: {e}")
        return 0.0
