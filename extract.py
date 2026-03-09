import json
import sys

def extract_code(notebook_path, output_path):
    with open(notebook_path, 'r', encoding='utf-8') as f:
        nb = json.load(f)
    
    code_cells = []
    for cell in nb.get('cells', []):
        if cell.get('cell_type') == 'code':
            source = cell.get('source', [])
            if isinstance(source, list):
                source = "".join(source)
            code_cells.append(source)
    
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write("\n\n# --- New Cell ---\n".join(code_cells))

extract_code("Copy_of_smart_citizen_clustering.ipynb", "clustering.py")
extract_code("classifiction_plus_shap.ipynb", "classification.py")
print("Extraction complete.")
