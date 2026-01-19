
import re
import os

def extract_keys(filepath):
    if not os.path.exists(filepath):
        return None
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    entry_pattern = re.compile(r"\\newglossaryentry\{([^}]+)\}", re.DOTALL)
    return set(entry_pattern.findall(content))

def main():
    base_path = os.path.dirname(os.path.abspath(__file__))
    english_glossary = os.path.join(base_path, "../ADictML_Glossary_English.tex")

    english_keys = extract_keys(english_glossary)
    if not english_keys:
        print("Could not find English glossary.")
        return

    print(f"Total terms in English: {len(english_keys)}")

    translations = {
        "German": "translations/de/ADictML_Glossary_German.tex",
        "Spanish": "translations/es/ADictML_Glossary_ES.tex",
        "French": "translations/fr/ADictML_Glossary_French.tex",
        "Greek": "translations/gr/ADictML_Glossary_Greek.tex",
        "Italian": "translations/it/ADictML_Glossary_Italian.tex"
    }

    for lang, rel_path in translations.items():
        lang_path = os.path.join(base_path, "../", rel_path)
        lang_keys = extract_keys(lang_path)

        if lang_keys is None:
            print(f"\n[{lang}] Glossary file not found at {rel_path}")
            continue

        missing = english_keys - lang_keys
        extra = lang_keys - english_keys

        print(f"\n[{lang}] ({rel_path})")
        print(f"  Terms found: {len(lang_keys)}")
        if missing:
            print(f"  Missing terms ({len(missing)}): {', '.join(sorted(missing))}")
        else:
            print("  All English terms are present.")

        if extra:
            print(f"  Extra terms not in English ({len(extra)}): {', '.join(sorted(extra))}")

if __name__ == "__main__":
    main()
