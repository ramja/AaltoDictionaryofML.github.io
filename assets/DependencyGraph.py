
import re
import os
import networkx as nx
import matplotlib.pyplot as plt
from pyvis.network import Network
from networkx.algorithms.community import greedy_modularity_communities
from jinja2 import Environment, FileSystemLoader
import json

# Change working directory to the directory of this script
os.chdir(os.path.dirname(os.path.abspath(__file__)))

# --- Helper functions ---
def extract_balanced_braces(s, start):
    if start >= len(s):
        return "", start
    if s[start] != '{':
        # If no brace, try to find until next comma or end of line/string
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
            body, next_pos_relative = extract_balanced_braces(content, start_index)
            entries.append((key, body))
            pos = start_index + (next_pos_relative - start_index)
        except ValueError:
            pos += match.end()
    return entries

# --- Step 1: Load LaTeX glossary content ---
with open("../ADictML_Glossary_English.tex", "r", encoding="utf-8") as f:
    content = f.read()

# --- Step 2: Match glossary entries ---
entries = find_entries(content)

# --- Step 4: Parse glossary entries ---
glossary = {}
glossary_names = {}
glossary_references = {}

for key, body in entries:
    body_cleaned = re.sub(r"%.*", "", body)
    body_cleaned = " ".join(body_cleaned.split())
    
    # --- Extract name ---
    name_text = key
    name_start = body_cleaned.find("name=") 
    if name_start != -1:
        name_val, _ = extract_balanced_braces(body_cleaned, name_start + len("name="))
        if name_val:
            name_text = name_val

    # --- Extract description ---
    desc_text = ""
    desc_start = body_cleaned.find("description=")
    if desc_start != -1:
        desc_text, _ = extract_balanced_braces(body_cleaned, desc_start + len("description="))

    if not desc_text:
        continue

    # --- Step 5: Extract \gls{} references before cleanup ---
    gls_refs = re.findall(r"\\(?:gls|Gls)\{([^{}]+)\}", desc_text)

    # --- Step 6: Clean LaTeX macros for final display text ---
    desc = re.sub(r"\\(gls|Gls|index|cite|textbf|textit|emph)\{[^{}]*\}", "", desc_text)
    desc = re.sub(r"\\[a-zA-Z]+\*?(?:\[[^\]]*\])?", "", desc)  # remove commands
    desc = re.sub(r"\$[^$]*\$", "", desc)  # remove inline math
    desc = " ".join(desc.split())

    glossary[key.strip()] = desc
    glossary_names[key.strip()] = name_text.strip()
    glossary_references[key.strip()] = gls_refs

# --- Step 7: Build dependency graph ---
G = nx.DiGraph()
G.add_nodes_from(glossary.keys())

for term, desc in glossary.items():
    # Edges from explicit \gls{} references
    for referenced in glossary_references.get(term, []):
        if referenced in glossary and referenced != term:
            G.add_edge(term, referenced)

    # Edges from plain-text mentions
    for other_term in glossary:
        if other_term != term and re.search(rf"\b{re.escape(other_term)}\b", desc):
            G.add_edge(term, other_term)
            
# --- Step 1: Community Detection ---
communities = list(greedy_modularity_communities(G))
color_palette = ["lightblue", "lightgreen", "salmon", "orange", "violet", "khaki", "lightcoral"]

color_map = {}
for i, community in enumerate(communities):
    for node in community:
        color_map[node] = color_palette[i % len(color_palette)]

node_colors = [color_map.get(n, "gray") for n in G.nodes]

def generate_html(G, glossary, glossary_names, filename="glossary_network.html"):
    node_id_map = {node: i+1 for i, node in enumerate(G.nodes())}
    vis_nodes = []
    vis_edges = []

    for node in G.nodes():
        vis_nodes.append({
            "id": node_id_map[node],
            "label": glossary_names.get(node, node),
            "title": glossary.get(node, ""),
            "color": color_map.get(node, "gray")
        })

    for u, v in G.edges():
        vis_edges.append({
            "from": node_id_map[u],
            "to": node_id_map[v]
        })

    html_template = f"""<!DOCTYPE html>
<html>
  <head>
    <meta charset="utf-8" />
    <title>Glossary Network</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.0.0-beta3/dist/css/bootstrap.min.css" rel="stylesheet" />
    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.0.0-beta3/dist/js/bootstrap.bundle.min.js"></script>
    <script type="text/javascript" src="https://unpkg.com/vis-network/standalone/umd/vis-network.min.js"></script>
    <style>
      #mynetwork {{
        width: 100%;
        height: 1000px;
        background-color: #ffffff;
        border: 1px solid lightgray;
      }}
    </style>
  </head>
  <body>
    <center><h1>The Aalto Dictionary of Machine Learning</h1></center>
    <div id="mynetwork"></div>
    <script type="text/javascript">
      const nodes = new vis.DataSet({json.dumps(vis_nodes, indent=2)});
      const edges = new vis.DataSet({json.dumps(vis_edges, indent=2)});
      const container = document.getElementById("mynetwork");
      const data = {{ nodes: nodes, edges: edges }};
      const options = {{
        nodes: {{
          shape: "dot",
          size: 20,
          font: {{ size: 14, color: "#000" }}
        }},
        edges: {{
          arrows: "to",
          color: "gray",
          smooth: true
        }},
        physics: {{
          enabled: true,
          solver: "forceAtlas2Based",
          stabilization: {{
            enabled: true,
            iterations: 200,
            fit: true
          }}
        }},
        interaction: {{
          navigationButtons: true,
          keyboard: true,
          zoomView: true,
          dragView: true
        }}
      }};
      const network = new vis.Network(container, data, options);
    </script>
  </body>
</html>"""
    
    with open(filename, "w", encoding="utf-8") as f:
        f.write(html_template)
    print(f"✅ HTML saved as {filename}")

# --- Generate HTML ---
generate_html(G, glossary, glossary_names)
