import os
import re
import pandas as pd
import nbformat


def clean_markdown_noise(text):
    """
    Remove images, HTML tags, and other noise from markdown text to prevent LLM hallucination.
    """
    if not text:
        return ""

    # 1. Remove Markdown images: ![alt_text](url)
    text = re.sub(r'!\[.*?\]\(.*?\)', '', text)

    # 2. Remove HTML image tags: <img src="..." />
    text = re.sub(r'<img\b[^>]*>', '', text, flags=re.IGNORECASE)

    # 3. Remove HTML comments: <!-- ... -->
    text = re.sub(r'<!--.*?-->', '', text, flags=re.DOTALL)

    return text.strip()


def clean_heading_text(heading):
    """
    Strip existing numbers, bullets, and special characters from the start of a heading.
    Example: "1. 1. System Overview" -> "System Overview"
             "- Setup" -> "Setup"
    """
    cleaned = re.sub(r'^[\d\.\-\*\s]+', '', heading)
    return cleaned.strip()


def extract_notebook_data(input_dir, output_csv):
    """
    Iterate through .ipynb files, clean the content, extract structured data,
    and export them as a CSV file.
    """
    dataset = []

    for filename in os.listdir(input_dir):
        if not filename.endswith('.ipynb'):
            continue

        filepath = os.path.join(input_dir, filename)

        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                nb = nbformat.read(f, as_version=4)

            topic = filename.replace('.ipynb', '').replace('_', ' ').replace('-', ' ').title()

            outline_items = []
            full_markdown = []

            for cell in nb.cells:
                if cell.cell_type == 'markdown':
                    content = clean_markdown_noise(cell.source)
                    if not content:
                        continue

                    full_markdown.append(content)

                    for line in content.split('\n'):
                        line = line.strip()
                        if line.startswith('## ') or line.startswith('### '):
                            raw_heading = line.lstrip('#').strip()
                            clean_head = clean_heading_text(raw_heading)

                            if clean_head and clean_head not in outline_items:
                                outline_items.append(clean_head)

                elif cell.cell_type == 'code':
                    content = cell.source.strip()
                    if content:
                        full_markdown.append(f"```python\n{content}\n```")

            if not full_markdown:
                print(f"Skipping file due to empty content after cleaning: {filename}")
                continue

            outline = "\n".join([f"{i + 1}. {item}" for i, item in enumerate(outline_items)])
            if not outline:
                outline = "1. Introduction\n2. Core Concepts\n3. Implementation\n4. Conclusion"

            blog_body = "\n\n".join(full_markdown)

            dataset.append({
                "topic": topic,
                "outline": outline,
                "blog_body": blog_body
            })

        except Exception as e:
            print(f"Error parsing {filename}: {e}")

    df = pd.DataFrame(dataset)
    df.to_csv(output_csv, index=False, encoding='utf-8')
    print(f"\nData processing & cleaning complete. Processed {len(df)} articles. Saved to: {output_csv}")


if __name__ == "__main__":
    INPUT_DIR = "./raw_notebooks"
    OUTPUT_CSV = "dspy_golden_dataset.csv"

    if not os.path.exists(INPUT_DIR):
        print(f"Error: Directory '{INPUT_DIR}' not found.")
    else:
        extract_notebook_data(INPUT_DIR, OUTPUT_CSV)
