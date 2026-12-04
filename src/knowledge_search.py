from pydantic import BaseModel, Field
import requests

# 1 Sandboxed Tool Suite Formulation
class WikipediaSearchInput(BaseModel):
    query: str = Field(
        ...,
        description=(
            "Entity or topic name to search in Wikipedia."
        )
    )

def knowledge_search(query: str) -> str:

    # 1. Validate input
    if not query.strip():
        raise ValueError("Search query cannot be empty.")

    headers = {
        "User-Agent": "KnowledgeSearchAgent/1.0 (educational project)"
    }

    try:
        # 2. Search Wikipedia
        response = requests.get(
            "https://en.wikipedia.org/w/api.php",
            params={
                "action": "query",
                "format": "json",
                "list": "search",
                "srsearch": query,
                "srlimit": 3
            },
            headers=headers,
            timeout=10
        )

        response.raise_for_status()

        search_data = response.json()
        pages = search_data.get("query", {}).get("search", [])

        if not pages:
            return f"No Wikipedia articles found for: {query}"

        results = []

        # 3. Retrieve article extracts
        for page in pages:

            title = page.get("title")

            if not title:
                continue

            article_response = requests.get(
                "https://en.wikipedia.org/w/api.php",
                params={
                    "action": "query",
                    "format": "json",
                    "prop": "extracts",
                    "exintro": True,
                    "explaintext": True,
                    "titles": title
                },
                headers=headers,
                timeout=10
            )

            article_response.raise_for_status()

            article_data = article_response.json()

            articles = article_data.get(
                "query", {}
            ).get("pages", {})

            # 4. Extract article information
            for article in articles.values():

                extract = article.get("extract", "")

                if extract:
                    results.append(
                        f"Title: {title}\n"
                        f"Summary: {extract[:1200]}\n"
                        f"Source: https://en.wikipedia.org/wiki/"
                        f"{title.replace(' ', '_')}"
                    )

        if not results:
            return f"No usable summaries found for: {query}"

        # 5. Return grounded search results
        return "\n\n---\n\n".join(results)

    except requests.RequestException as e:
        raise RuntimeError(
            f"Wikipedia API request failed: {e}"
        )

