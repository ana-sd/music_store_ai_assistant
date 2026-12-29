import json
import re
import pandas as pd

def load_products(data_dir):
    products = pd.read_csv(data_dir / "products.csv")
    categories = pd.read_csv(data_dir / "categories.csv")

    products = products.merge(
        categories,
        on="category_id",
        how="left",
        suffixes=("", "_category"),
        validate="many_to_one"
    )

    return products


def build_product_documents(products):
    documents = []

    for _, row in products.iterrows():
        specs = json.loads(row["specs"])
        specs_text = "\n".join(
            f"{key}: {value}"
            for key, value in specs.items()
        )

        content = f"""
        Product: {row['name']}
        Category: {row['name_category']}
        Category description: {row['description_category']}
        Description: {row['description']}
        Specifications:
        {specs_text}
        """

        documents.append({
            "id": f"product_{row['product_id']}",
            "content": content.strip(),
            "metadata": {
                "source_type": "product",
                "product_id": int(row["product_id"]),
                "category_id": int(row["category_id"])
            }
        })

    return documents


def split_text(text, chunk_size=1000, overlap=150):
    paragraphs = [
        p.strip()
        for p in text.split("\n\n")
        if p.strip()
    ]

    chunks = []
    chunk = ""

    for paragraph in paragraphs:
        sentences = re.split(r"(?<=[.!?])\s+", paragraph.strip())

        for sentence in sentences:
            candidate = f"{chunk} {sentence}".strip() if chunk else sentence

            if len(candidate) <= chunk_size:
                chunk = candidate
            else:
                if chunk:
                    chunks.append(chunk)

                if len(sentence) > chunk_size:
                    start = 0

                    while start < len(sentence):
                        end = start + chunk_size
                        chunks.append(sentence[start:end])
                        start += chunk_size - overlap

                    chunk = ""
                else:
                    chunk = sentence
    if chunk:
        chunks.append(chunk)

    return chunks


def build_policy_documents(txt_path):
    text = txt_path.read_text(encoding="utf-8")
    # Separate pages using the markers created during PDF extraction
    pages = re.split(r"--- Page (\d+) ---", text)

    documents = []
    for i in range(1, len(pages), 2):
        page_number = int(pages[i])
        page_text = pages[i + 1].strip()
        chunks = split_text(page_text)
        for index, chunk in enumerate(chunks):
            documents.append({
                "id": f"policy_{page_number}_{index}",
                "content": chunk,
                "metadata": {
                    "source_type": "policy",
                    "page": page_number,
                    "chunk_index": index
                }
            })

    return documents


def load_documents(data_dir):
    products = load_products(data_dir)
    product_docs = build_product_documents(products)
    policy_docs = build_policy_documents(
        data_dir / "policies-extracted-processed.txt"
    )

    return product_docs + policy_docs

'''
import json
from pathlib import Path
OUTPUT_DIR = Path("./data/processed")
documents = load_documents(OUTPUT_DIR)
output_path = OUTPUT_DIR / f"documents.json"
with open(output_path, "w", encoding="utf-8") as f:
    json.dump(documents, f, indent=4)
'''