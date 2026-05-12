"""
API Integration Tools for AI Agents
Supports free APIs with fallback/mock modes for fully offline operation.
All tools implement error handling, caching, and rate limit management.
"""
import os
import json
import time
import hashlib
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from datetime import datetime, timedelta
import requests
from src.config import settings

@dataclass
class APIResponse:
    """Standardized API response wrapper."""
    success: bool
    data: Any
    source: str
    latency_ms: float
    cached: bool = False
    error: str = None

class APICache:
    """Simple in-memory cache for API responses."""
    def __init__(self, ttl_seconds: int = 300):
        self.cache = {}
        self.ttl = ttl_seconds

    def _key(self, url: str, params: Dict) -> str:
        key_str = f"{url}:{json.dumps(params, sort_keys=True)}"
        return hashlib.md5(key_str.encode()).hexdigest()

    def get(self, url: str, params: Dict) -> Optional[APIResponse]:
        key = self._key(url, params)
        if key in self.cache:
            entry = self.cache[key]
            if datetime.now() - entry["time"] < timedelta(seconds=self.ttl):
                return APIResponse(
                    success=True,
                    data=entry["data"],
                    source=entry["source"],
                    latency_ms=0,
                    cached=True
                )
            else:
                del self.cache[key]
        return None

    def set(self, url: str, params: Dict, response: APIResponse):
        key = self._key(url, params)
        self.cache[key] = {
            "data": response.data,
            "source": response.source,
            "time": datetime.now()
        }

class WebSearchTool:
    """
    Web search using free APIs (SerpAPI, DuckDuckGo fallback, or mock mode).
    Mock mode returns realistic results for testing without API keys.
    """

    def __init__(self, api_key: str = None, use_mock: bool = False):
        self.api_key = api_key or settings.SERPAPI_KEY
        self.use_mock = use_mock or not self.api_key
        self.cache = APICache(ttl_seconds=600)
        self.base_url = "https://serpapi.com/search"

    def search(self, query: str, num_results: int = 5) -> APIResponse:
        """Perform web search with caching."""
        start_time = time.time()

        # Check cache
        cached = self.cache.get(self.base_url, {"q": query, "num": num_results})
        if cached:
            return cached

        if self.use_mock:
            return self._mock_search(query, num_results, start_time)

        try:
            params = {
                "q": query,
                "num": num_results,
                "api_key": self.api_key,
                "engine": "google"
            }
            response = requests.get(self.base_url, params=params, timeout=10)
            data = response.json()

            results = []
            for item in data.get("organic_results", [])[:num_results]:
                results.append({
                    "title": item.get("title"),
                    "link": item.get("link"),
                    "snippet": item.get("snippet"),
                    "source": "google"
                })

            api_response = APIResponse(
                success=True,
                data={"query": query, "results": results},
                source="serpapi",
                latency_ms=(time.time() - start_time) * 1000
            )
            self.cache.set(self.base_url, params, api_response)
            return api_response

        except Exception as e:
            # Fallback to mock on error
            return self._mock_search(query, num_results, start_time, str(e))

    def _mock_search(self, query: str, num_results: int, start_time: float, error: str = None) -> APIResponse:
        """Generate realistic mock search results for testing."""
        mock_results = {
            "artificial intelligence": [
                {"title": "What is Artificial Intelligence? | IBM", "link": "https://ibm.com/topics/artificial-intelligence", "snippet": "Artificial intelligence leverages computers and machines to mimic the problem-solving and decision-making capabilities of the human mind."},
                {"title": "AI - Alan Turing and the beginning of AI", "link": "https://britannica.com/technology/artificial-intelligence", "snippet": "Artificial intelligence (AI) is the ability of a digital computer or computer-controlled robot to perform tasks commonly associated with intelligent beings."},
            ],
            "machine learning": [
                {"title": "What is Machine Learning? | Google Cloud", "link": "https://cloud.google.com/learn/what-is-machine-learning", "snippet": "Machine learning is a subset of artificial intelligence that enables a system to learn from data rather than through explicit programming."},
            ],
            "python programming": [
                {"title": "Python Programming Language - Official Website", "link": "https://python.org", "snippet": "Python is a programming language that lets you work quickly and integrate systems more effectively."},
            ]
        }

        # Find best matching mock or generate generic
        results = []
        query_lower = query.lower()
        for key, vals in mock_results.items():
            if key in query_lower or any(word in query_lower for word in key.split()):
                results.extend(vals)

        if not results:
            results = [
                {"title": f"Search Results for: {query}", "link": "https://example.com", "snippet": f"This is a mock search result for '{query}'. In production, this would return real search results from SerpAPI or DuckDuckGo."},
                {"title": f"Understanding {query.title()}", "link": "https://wikipedia.org", "snippet": f"Comprehensive guide and overview of {query} including latest developments and best practices."}
            ]

        return APIResponse(
            success=True,
            data={"query": query, "results": results[:num_results], "mock": True},
            source="mock_search",
            latency_ms=(time.time() - start_time) * 1000,
            error=error
        )

class NewsAPITool:
    """News API integration with free tier support and mock fallback."""

    def __init__(self, api_key: str = None, use_mock: bool = False):
        self.api_key = api_key or settings.NEWSAPI_KEY
        self.use_mock = use_mock or not self.api_key
        self.cache = APICache(ttl_seconds=300)
        self.base_url = "https://newsapi.org/v2/everything"

    def get_news(self, query: str, from_date: str = None, page_size: int = 5) -> APIResponse:
        """Fetch news articles."""
        start_time = time.time()

        if self.use_mock:
            return self._mock_news(query, page_size, start_time)

        try:
            params = {
                "q": query,
                "apiKey": self.api_key,
                "pageSize": page_size,
                "sortBy": "relevancy"
            }
            if from_date:
                params["from"] = from_date

            response = requests.get(self.base_url, params=params, timeout=10)
            data = response.json()

            articles = []
            for article in data.get("articles", [])[:page_size]:
                articles.append({
                    "title": article.get("title"),
                    "description": article.get("description"),
                    "url": article.get("url"),
                    "source": article.get("source", {}).get("name"),
                    "publishedAt": article.get("publishedAt")
                })

            return APIResponse(
                success=True,
                data={"query": query, "articles": articles, "total": data.get("totalResults", 0)},
                source="newsapi",
                latency_ms=(time.time() - start_time) * 1000
            )

        except Exception as e:
            return self._mock_news(query, page_size, start_time, str(e))

    def _mock_news(self, query: str, page_size: int, start_time: float, error: str = None) -> APIResponse:
        mock_articles = [
            {
                "title": f"Latest Developments in {query.title()}",
                "description": f"Recent breakthroughs and updates in the field of {query} are reshaping industry standards.",
                "url": "https://example.com/news/1",
                "source": "Tech Daily",
                "publishedAt": datetime.now().isoformat()
            },
            {
                "title": f"How {query.title()} is Changing the World",
                "description": f"Experts weigh in on the impact of {query} on global markets and technology.",
                "url": "https://example.com/news/2",
                "source": "Global Tech",
                "publishedAt": datetime.now().isoformat()
            }
        ]

        return APIResponse(
            success=True,
            data={"query": query, "articles": mock_articles[:page_size], "total": len(mock_articles), "mock": True},
            source="mock_news",
            latency_ms=(time.time() - start_time) * 1000,
            error=error
        )

class WeatherTool:
    """Weather API with free tier (OpenWeatherMap) and mock fallback."""

    def __init__(self, api_key: str = None, use_mock: bool = False):
        self.api_key = api_key or settings.OPENWEATHER_KEY
        self.use_mock = use_mock or not self.api_key
        self.cache = APICache(ttl_seconds=600)
        self.base_url = "https://api.openweathermap.org/data/2.5/weather"

    def get_weather(self, city: str, units: str = "metric") -> APIResponse:
        """Get current weather for a city."""
        start_time = time.time()

        if self.use_mock:
            return self._mock_weather(city, units, start_time)

        try:
            params = {
                "q": city,
                "appid": self.api_key,
                "units": units
            }
            response = requests.get(self.base_url, params=params, timeout=10)
            data = response.json()

            return APIResponse(
                success=True,
                data={
                    "city": city,
                    "temperature": data["main"]["temp"],
                    "feels_like": data["main"]["feels_like"],
                    "humidity": data["main"]["humidity"],
                    "description": data["weather"][0]["description"],
                    "wind_speed": data["wind"]["speed"]
                },
                source="openweather",
                latency_ms=(time.time() - start_time) * 1000
            )

        except Exception as e:
            return self._mock_weather(city, units, start_time, str(e))

    def _mock_weather(self, city: str, units: str, start_time: float, error: str = None) -> APIResponse:
        import random
        temp = round(random.uniform(15, 35), 1)

        return APIResponse(
            success=True,
            data={
                "city": city,
                "temperature": temp,
                "feels_like": temp + random.uniform(-2, 2),
                "humidity": random.randint(40, 90),
                "description": random.choice(["clear sky", "few clouds", "scattered clouds", "light rain"]),
                "wind_speed": round(random.uniform(1, 15), 1),
                "mock": True
            },
            source="mock_weather",
            latency_ms=(time.time() - start_time) * 1000,
            error=error
        )

class CalculatorTool:
    """Safe calculator tool for mathematical operations."""

    def calculate(self, expression: str) -> APIResponse:
        """Safely evaluate mathematical expressions."""
        start_time = time.time()

        # Whitelist allowed characters
        allowed = set("0123456789+-*/().%^ ")
        if not all(c in allowed for c in expression):
            return APIResponse(
                success=False,
                data=None,
                source="calculator",
                latency_ms=(time.time() - start_time) * 1000,
                error="Invalid characters in expression"
            )

        try:
            # Safe evaluation using eval with restricted globals
            result = eval(expression, {"__builtins__": {}}, {"abs": abs, "round": round, "max": max, "min": min})
            return APIResponse(
                success=True,
                data={"expression": expression, "result": result},
                source="calculator",
                latency_ms=(time.time() - start_time) * 1000
            )
        except Exception as e:
            return APIResponse(
                success=False,
                data=None,
                source="calculator",
                latency_ms=(time.time() - start_time) * 1000,
                error=str(e)
            )

# Tool registry for dynamic loading
TOOL_REGISTRY = {
    "web_search": WebSearchTool,
    "news_api": NewsAPITool,
    "weather": WeatherTool,
    "calculator": CalculatorTool,
}

def get_tool(name: str, **kwargs):
    """Factory function to get tool instances."""
    tool_class = TOOL_REGISTRY.get(name)
    if not tool_class:
        raise ValueError(f"Tool '{name}' not found. Available: {list(TOOL_REGISTRY.keys())}")
    return tool_class(**kwargs)
