import json
import re
from pathlib import Path

import faiss
import numpy as np
import typer

from mortgage_platform.core.config import get_settings
from mortgage_platform.rag.gemini_client import GeminiClient

_DEFAULT_POLICIES = Path("policies")
_DEFAULT_INDEX = Path("data/faiss")

app = typer.Typer(no_args_is_help=True)


def _chunk_text(text: str, max_chars: int = 1200) -> list[str]:
    parts = re.split(r"\n{2,}", text.strip())
    chunks: list[str] = []
    buf = ""
    for p in parts:
        p = p.strip()
        if not p:
            continue
        if len(buf) + len(p) + 2 > max_chars and buf:
            chunks.append(buf)
            buf = p
        else:
            buf = f"{buf}\n\n{p}" if buf else p
    if buf:
        chunks.append(buf)
    return chunks


@app.command()
def build(
    policies_dir: Path = typer.Option(
        _DEFAULT_POLICIES,
        "--policies-dir",
        help="Directory of markdown policy files",
    ),
    index_dir: Path = typer.Option(
        _DEFAULT_INDEX,
        "--index-dir",
        help="Output directory for FAISS artifacts",
    ),
) -> None:
    """Chunk markdown policies, embed with Gemini, and write FAISS index + chunks.json."""
    settings = get_settings()
    index_dir.mkdir(parents=True, exist_ok=True)
    client = GeminiClient()
    records: list[dict] = []
    texts: list[str] = []

    for path in sorted(policies_dir.glob("*.md")):
        content = path.read_text(encoding="utf-8")
        doc_id = path.stem
        for i, ch in enumerate(_chunk_text(content)):
            citation_id = f"{doc_id}:v1:{i}"
            meta = {
                "doc_id": doc_id,
                "version": "v1",
                "source_uri": str(path.as_posix()),
                "classification": "internal",
                "jurisdiction": None,
                "product_type": None,
            }
            records.append({"citation_id": citation_id, "text": ch, "metadata": meta})
            texts.append(ch)

    if not texts:
        typer.echo("No markdown files found; nothing to index.")
        raise typer.Exit(code=1)

    typer.echo(f"Embedding {len(texts)} chunks...")
    vecs = client.embed_texts_sync(texts)
    dim = vecs.shape[1]
    norms = np.linalg.norm(vecs, axis=1, keepdims=True)
    norms = np.where(norms == 0, 1, norms)
    vecs = (vecs / norms).astype(np.float32)

    index = faiss.IndexFlatIP(dim)
    index.add(vecs)

    faiss.write_index(index, str(index_dir / "index.faiss"))
    with (index_dir / "chunks.json").open("w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False, indent=2)
    manifest = {
        "dim": dim,
        "embedding_model": settings.gemini_model_embed,
        "num_vectors": int(index.ntotal),
    }
    with (index_dir / "manifest.json").open("w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    typer.echo(f"Wrote index to {index_dir}")


def main() -> None:
    app()


if __name__ == "__main__":
    main()
