import os
import json


def audit_raw_notebooks(input_dir="./raw_notebooks"):
    if not os.path.exists(input_dir):
        print(f"Directory {input_dir} not found. Please ensure your .ipynb files are located here.")
        return

    notebooks = [f for f in os.listdir(input_dir) if f.endswith('.ipynb')]
    if not notebooks:
        print(f"No .ipynb files found in {input_dir}.")
        return

    print(f"Scanning {len(notebooks)} raw Notebook files...\n")
    print("-" * 65)
    print(f"{'Filename':<35} | {'Status':<6} | {'MD/Code Ratio':<15} | {'Evaluation'}")
    print("-" * 65)

    good_count = 0
    bad_files = []

    for filename in notebooks:
        filepath = os.path.join(input_dir, filename)
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)

            md_cells = 0
            code_cells = 0
            md_char_count = 0
            has_headings = False

            for cell in data.get('cells', []):
                if cell.get('cell_type') == 'markdown':
                    md_cells += 1
                    source = "".join(cell.get('source', []))
                    md_char_count += len(source)
                    if source.strip().startswith('#'):
                        has_headings = True
                elif cell.get('cell_type') == 'code':
                    source = "".join(cell.get('source', []))
                    if source.strip():
                        code_cells += 1

            is_good = True
            reason = ""

            if code_cells == 0:
                is_good = False
                reason = "Missing Code"
            elif md_cells == 0 or md_char_count < 500:
                is_good = False
                reason = "Too Little Markdown"
            elif not has_headings:
                is_good = False
                reason = "Missing Headings"

            status = "✅ PASS" if is_good else "❌ FAIL"
            ratio_str = f"{md_cells} : {code_cells}"
            print(f"{filename[:33]:<35} | {status:<6} | {ratio_str:<15} | {md_char_count} chars. {reason}")

            if is_good:
                good_count += 1
            else:
                bad_files.append(filename)

        except Exception as e:
            print(f"{filename[:33]:<35} | ⚠️ ERR  | N/A             | {e}")

    print("-" * 65)
    print(f"Audit Complete: Total {len(notebooks)}, PASS: {good_count}, FAIL: {len(bad_files)}.")

    if good_count >= 30:
        print("\nConclusion: Sufficient high-quality data. You can proceed to generate CSV and train.")
    else:
        print("\nConclusion: Insufficient high-quality data. Please request the data team to find more.")


if __name__ == "__main__":
    audit_raw_notebooks("./raw_notebooks")