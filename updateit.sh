#!/bin/bash

# Update PDF
pdflatex ADictML_English.tex

# Run tools
echo "Running tools..."
python3 assets/DependencyGraph.py
python3 assets/check_translations.py
python3 assets/export_json.py

# Sync index.md to readme.md
cp index.md readme.md

# Cleanup LaTeX temporary files
rm -f *.aux *.log *.out *.toc *.bbl *.dvi *.ist *.blg *.fls *.fdb_latexmk *.synctex.gz *.glo *.gls *.glg *.*-glg *.*-gls *.*-glo

# Optional: git cycle
if [ ! -z "$1" ]; then
    git add .
    git commit -m "$1"
    git push origin main
fi

echo "Done!"
