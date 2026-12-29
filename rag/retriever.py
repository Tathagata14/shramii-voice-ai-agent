from pathlib import Path

from langchain_core.documents import Document

from sklearn.feature_extraction.text import (
    TfidfVectorizer
)

from sklearn.metrics.pairwise import (
    cosine_similarity
)


BASE_DIR = Path(__file__).resolve().parent


def load_knowledge_base():

    documents = []

    for filename in [
        "faq.txt",
        "price_list.txt"
    ]:

        path = BASE_DIR / filename

        content = path.read_text(
            encoding="utf-8"
        )

        chunks = content.split("\n\n")

        for index, chunk in enumerate(chunks):

            chunk = chunk.strip()

            if not chunk:
                continue

            documents.append(
                Document(
                    page_content=chunk,
                    metadata={
                        "source": filename,
                        "chunk_id": index
                    }
                )
            )

    return documents


def retrieve_documents(
    query,
    top_k=3,
    min_score=0.10
):

    if not query or not query.strip():
        return []

    documents = load_knowledge_base()

    if not documents:
        return []

    texts = [
        document.page_content
        for document in documents
    ]

    vectorizer = TfidfVectorizer(
        ngram_range=(1, 2),
        stop_words="english"
    )

    document_vectors = (
        vectorizer.fit_transform(texts)
    )

    query_vector = vectorizer.transform(
        [query]
    )

    scores = cosine_similarity(
        query_vector,
        document_vectors
    )[0]

    ranked_indices = scores.argsort()[::-1]

    results = []

    for index in ranked_indices[:top_k]:

        score = float(scores[index])

        if score < min_score:
            continue

        results.append({
            "content": documents[index].page_content,
            "source": documents[index].metadata["source"],
            "score": round(score, 4)
        })

    return results
