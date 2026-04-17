import json
import dspy
import pandas as pd
from dspy.teleprompt import BootstrapFewShot
from dspy_pipeline import CourseOllamaLM, BlogGenerator
from eval_metric import llm_judge_metric

# 1. Initialize the Custom LM
lm = CourseOllamaLM()
dspy.settings.configure(lm=lm)          # removed trace=[] — not a valid param in DSPy 3.x

# 2. Load and Prepare the Golden Dataset
print("Loading dataset...")
df = pd.read_csv("dspy_golden_dataset.csv")

all_examples = []
for idx, row in df.iterrows():
    example = dspy.Example(
        topic=str(row['topic']),
        outline=str(row['outline']),
        blog_body=str(row['blog_body'])
    ).with_inputs('topic', 'outline')
    all_examples.append(example)

split_idx = max(len(all_examples) - 5, int(len(all_examples) * 0.8))
trainset = all_examples[:split_idx]
testset  = all_examples[split_idx:]

print(f"Total examples: {len(all_examples)}")
print(f"Train set: {len(trainset)} | Test set: {len(testset)}")

# 3. Initialize the Optimization Algorithm
# max_labeled_demos=0 forces BootstrapFewShot to actually run the model on
# training examples and generate real CoT reasoning traces, rather than
# silently copying labeled QA pairs without any reasoning.
optimizer = BootstrapFewShot(
    metric=llm_judge_metric,
    max_bootstrapped_demos=4,
    max_labeled_demos=0,
)

# 4. Start Compilation (Training)
print("\n" + "=" * 50)
print("Starting DSPy Optimization... This will take a while.")
print("=" * 50 + "\n")

base_generator = BlogGenerator()
optimized_generator = optimizer.compile(
    student=base_generator,
    trainset=trainset
)

# 5. Save the Optimized Model
SAVE_PATH = "optimized_blog_generator.json"
optimized_generator.save(SAVE_PATH)
print(f"\n✅ Optimization complete! Model saved to {SAVE_PATH}")

# 6. Verify demos have real reasoning (not "Not supplied")
with open(SAVE_PATH) as f:
    saved = json.load(f)

key = list(saved.keys())[0]
demos = saved[key].get("demos", [])
print(f"\n📋 Demo quality check ({len(demos)} demos saved):")
for i, d in enumerate(demos):
    reasoning = d.get("reasoning", "")
    has_real_reasoning = bool(reasoning) and "Not supplied" not in reasoning
    status = "✅ Real CoT reasoning" if has_real_reasoning else "⚠️  No reasoning"
    print(f"  Demo {i+1}: {d.get('topic','')[:45]:<45} | {status}")

# 7. Evaluate on hold-out test set
print("\n" + "=" * 50)
print("Evaluating on hold-out test set...")
print("=" * 50)

scores = []
for example in testset:
    try:
        pred = optimized_generator(topic=example.topic, outline=example.outline)
        score = llm_judge_metric(example, pred)
        scores.append(score)
        print(f"  Topic: {example.topic[:40]:<40} | Score: {score:.2f}")
    except Exception as e:
        print(f"  Topic: {example.topic[:40]:<40} | ERROR: {e}")

if scores:
    avg = sum(scores) / len(scores)
    print(f"\n📊 Hold-out Test Average Score: {avg:.3f} / 1.0  ({avg*5:.2f} / 5.0)")
else:
    print("\n⚠️  No scores collected. Check test set or LM connectivity.")
