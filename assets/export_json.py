
import re
import os
import json

def extract_balanced_braces(s, start):
    if start >= len(s):
        return "", start
    if s[start] != '{':
        match = re.search(r"([^{,}\n]+)", s[start:])
        if match:
            return match.group(1).strip(), start + match.end()
        return "", start

    depth = 0
    for i in range(start, len(s)):
        if s[i] == '{':
            depth += 1
        elif s[i] == '}':
            depth -= 1
            if depth == 0:
                return s[start + 1:i], i + 1
    return "", len(s)

def find_entries(content):
    entries = []
    pos = 0
    while True:
        match = re.search(r"\\newglossaryentry\{([^}]+)\}\s*\{", content[pos:])
        if not match:
            break
        key = match.group(1)
        start_index = pos + match.end() - 1
        try:
            body, next_pos = extract_balanced_braces(content, start_index)
            entries.append((key, body))
            pos = start_index + (next_pos - start_index)
        except ValueError:
            pos += match.end()
    return entries

def parse_glossary(filepath):
    if not os.path.exists(filepath):
        return {}
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()

    entries = find_entries(content)

    glossary = {}
    for key, body in entries:
        body_cleaned = re.sub(r"%.*", "", body)
        body_cleaned = " ".join(body_cleaned.split())

        # Extract name
        name_text = key
        name_start = body_cleaned.find("name=")
        if name_start != -1:
            name_val, _ = extract_balanced_braces(body_cleaned, name_start + len("name="))
            if name_val:
                name_text = name_val

        # Extract description
        desc_text = ""
        desc_start = body_cleaned.find("description=")
        if desc_start != -1:
            desc_text, _ = extract_balanced_braces(body_cleaned, desc_start + len("description="))

        # Clean description
        desc = re.sub(r"\\(?:gls|Gls|index|cite|textbf|textit|emph)\{[^{}]*\}", "", desc_text)
        desc = re.sub(r"\\[a-zA-Z]+\*?(?:\[[^\]]*\])?", "", desc)
        desc = re.sub(r"\$[^$]*\$", "", desc)
        desc = " ".join(desc.split())

        glossary[key.strip()] = {
            "name": name_text.strip(),
            "description": desc.strip(),
            "raw_description": desc_text.strip()
        }
    return glossary

def main():
    base_path = os.path.dirname(os.path.abspath(__file__))
    english_glossary_path = os.path.join(base_path, "../ADictML_Glossary_English.tex")

    english_glossary = parse_glossary(english_glossary_path)

    output_path = os.path.join(base_path, "glossary.json")
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(english_glossary, f, indent=2, ensure_ascii=False)

    print(f"✅ Exported {len(english_glossary)} terms to {output_path}")

if __name__ == "__main__":
    main()
