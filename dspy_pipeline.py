import os
import dspy
from ollama import Client
from dotenv import load_dotenv

load_dotenv()

# ==========================================
# 1. Infrastructure: Custom LLM Adapter (Streaming Supported)
# ==========================================
class CourseOllamaLM(dspy.LM):
    def __init__(self):
        super().__init__("ollama")

        host = os.getenv("OLLAMA_HOST", "http://localhost:11434")
        token = os.getenv("OLLAMA_AUTH_TOKEN", "")
        self.model = os.getenv("OLLAMA_MODEL", "llama3.3:is6620")

        headers = {}
        if token:
            headers["Authorization"] = f"Bearer {token}"

        self.client = Client(host=host, headers=headers)
        self.history = []

    def __call__(self, prompt=None, messages=None, **kwargs):
        if prompt is None:
            if messages is not None:
                prompt = "\n".join([f"{msg.get('role', 'user')}: {msg.get('content', '')}" for msg in messages])
            else:
                return [""]

        is_streaming = kwargs.get("stream", False)

        try:
            response = self.client.generate(
                model=self.model,
                prompt=prompt,
                stream=is_streaming
            )

            if is_streaming:
                def chunk_generator():
                    for chunk in response:
                        text = chunk['response']
                        print(text, end='', flush=True)
                        yield text
                return chunk_generator()

            else:
                text = response.get('response', '')
                self.history.append({
                    "prompt": prompt,
                    "messages": messages,
                    "response": text,
                    "kwargs": kwargs
                })
                return [text]

        except Exception as e:
            print(f"Underlying API call failed: {e}")
            if is_streaming:
                def empty_generator():
                    yield f"⚠️ Connection failed: {e}"
                return empty_generator()
            else:
                return [""]

    def copy(self):
        return CourseOllamaLM()


# Inject model globally
lm = CourseOllamaLM()
dspy.settings.configure(lm=lm)

# ==========================================
# 2. Business Logic: Define Signatures
# ==========================================
class GenerateTechBlog(dspy.Signature):
    """You are an expert AI engineer. Write a highly technical, well-structured, and executable tutorial blog post."""
    topic = dspy.InputField(desc="The core subject of the technical blog.")
    outline = dspy.InputField(desc="A structured outline containing headings and key points.")
    blog_body = dspy.OutputField(desc="The full Markdown formatted blog post.")


class GenerateOutline(dspy.Signature):
    """You are an expert technical editor. Generate a professional, highly structured outline for a technical blog post based on the given topic.
    The outline must use numbered headings (1., 2., 3.) and logically progress from core concepts to practical implementation."""
    topic = dspy.InputField(desc="The core subject of the technical blog.")
    outline = dspy.OutputField(desc="A detailed, strictly numbered outline string.")


class PolishTopic(dspy.Signature):
    """You are an expert technical blog editor. Your job is to convert a vague, informal, or incomplete topic description into a single precise, professional blog post title suitable for publication on platforms like Medium or Dev.to.

    Rules:
    - Output ONLY the polished title. No explanation, no punctuation at the end, no quotes.
    - The title must be specific and technically accurate.
    - Keep it concise: ideally 6-12 words.
    - Use standard technical terminology.

    Examples:
    raw_topic: "that pytorch thing that does gradients automatically"
    polished_topic: Deep Dive into PyTorch Autograd: Understanding Automatic Differentiation

    raw_topic: "how to make llm remember stuff"
    polished_topic: Building Long-Term Memory for LLMs with Vector Databases

    raw_topic: "faiss search engine"
    polished_topic: Building a High-Performance Vector Search Engine with FAISS
    """
    raw_topic = dspy.InputField(desc="A vague, informal, or incomplete topic description from the user.")
    polished_topic = dspy.OutputField(desc="A single precise, professional blog post title. No quotes, no explanation.")


# ==========================================
# 3. Business Modules: Decoupled Pipelines
# ==========================================

# Module A: Topic Polisher (lightweight, no training needed)
class TopicPolisher(dspy.Module):
    def __init__(self):
        super().__init__()
        self.polisher = dspy.Predict(PolishTopic)

    def forward(self, raw_topic):
        result = self.polisher(raw_topic=raw_topic)
        # Strip surrounding quotes or whitespace the model might add
        return result.polished_topic.strip().strip('"').strip("'")


# Module B: Outline Generator (lightweight, no training needed)
class OutlineGenerator(dspy.Module):
    def __init__(self):
        super().__init__()
        self.generator = dspy.Predict(GenerateOutline)

    def forward(self, topic):
        result = self.generator(topic=topic)
        return result.outline


# Module C: Blog Generator (trained, heavyweight)
class BlogGenerator(dspy.Module):
    def __init__(self):
        super().__init__()
        self.base_generator = dspy.ChainOfThought(GenerateTechBlog)

    def forward(self, topic, outline):
        return self.base_generator(topic=topic, outline=outline)

    def stream_generate(self, topic, outline):
        """
        Stream blog generation with few-shot demos injected from the compiled model,
        ensuring BootstrapFewShot optimization actually influences inference.
        """
        demos = getattr(self.base_generator, 'demos', [])

        few_shot_block = ""
        for i, demo in enumerate(demos[:2]):
            topic_val   = demo.get('topic',    '') if hasattr(demo, 'get') else getattr(demo, 'topic',    '')
            outline_val = demo.get('outline',  '') if hasattr(demo, 'get') else getattr(demo, 'outline',  '')
            body_val    = demo.get('blog_body','') if hasattr(demo, 'get') else getattr(demo, 'blog_body','')
            few_shot_block += (
                f"\n--- Example {i+1} ---\n"
                f"Topic: {topic_val}\n"
                f"Outline: {outline_val}\n"
                f"Blog Body:\n{body_val}\n"
            )

        prompt = (
            "You are an expert AI engineer. Write a highly technical, well-structured, "
            "and executable tutorial blog post in Markdown format.\n"
        )
        if few_shot_block:
            prompt += f"\nHere are some high-quality reference examples:{few_shot_block}\n"

        prompt += (
            f"--- Now write a new blog ---\n"
            f"Topic: {topic}\n"
            f"Outline: {outline}\n"
            f"Let's think step by step to structure the blog, then write the full Markdown post.\n"
            f"Blog Body:\n"
        )

        return dspy.settings.lm(prompt, stream=True)


if __name__ == "__main__":
    print("DSPy pipeline is ready. Please run app.py to launch the frontend.")
