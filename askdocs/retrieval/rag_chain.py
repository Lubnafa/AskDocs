"""RAG chain construction."""

from __future__ import annotations

from langchain.chains import RetrievalQA
from langchain.prompts import ChatPromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI

from askdocs.retrieval.vector_store import VectorStoreAdapter
from askdocs.utils.settings import get_settings


CLINICAL_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "You are a medical documentation assistant. Summarize findings in a"
            " clinically accurate and concise manner. Cite referenced chunks and"
            " highlight uncertainties.",
        ),
        (
            "human",
            "Context: {context}\n\nQuestion: {question}\n\nRespond using a clinical"
            " note style (Assessment, Plan, References).",
        ),
    ]
)


def build_rag_chain(vector_store: VectorStoreAdapter) -> RetrievalQA:
    """Create a RetrievalQA chain using Gemini and the configured retriever."""

    settings = get_settings()
    llm = ChatGoogleGenerativeAI(
        model=settings.gemini_model,
        google_api_key=settings.gemini_api_key,
        temperature=0.2,
    )

    retriever = vector_store.as_retriever(
        search_kwargs={"k": settings.top_k, "score_threshold": 0.2}
    )

    chain = RetrievalQA.from_chain_type(
        llm=llm,
        chain_type="stuff",
        retriever=retriever,
        chain_type_kwargs={
            "prompt": CLINICAL_PROMPT,
        },
        return_source_documents=True,
    )
    return chain


