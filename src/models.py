"""The two embedding models compared in this project, in one place.

Both are pretrained transformer encoders (neural networks). We only run them
(inference); we do not train them.
"""

EMBEDDING_MODELS = {
    # short name: (Hugging Face model id, max tokens it reads, prefix added to QUESTIONS only)
    "minilm": ("sentence-transformers/all-MiniLM-L6-v2", 256, ""),
    "bge": ("BAAI/bge-small-en-v1.5", 512,
            "Represent this sentence for searching relevant passages: "),
}

CHUNK_SIZES = [200, 450]

# The two local LLMs that write the answers (run by Ollama, 4-bit quantised, CPU is fine)
LLM_MODELS = ["llama3.2:3b", "qwen2.5:7b"]

CHROMA_DIR = "chroma_db"


def collection_name(model: str, size: int) -> str:
    """e.g. 'minilm_200'"""
    return f"{model}_{size}"
