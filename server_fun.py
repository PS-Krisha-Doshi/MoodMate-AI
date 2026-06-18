# server_fun.py — Weekend Wizard MCP Tools Server
# All APIs are free, no API keys required.

from mcp.server.fastmcp import FastMCP
from typing import Optional, Dict, Any, List
import requests
import html

mcp = FastMCP("FunTools")


# ─────────────────────────────────────────
# 1. WEATHER  (Open-Meteo — no key needed)
# ─────────────────────────────────────────
@mcp.tool()
def get_weather(latitude: float, longitude: float) -> Dict[str, Any]:
    """
    Return current weather conditions for a lat/long coordinate pair.
    Uses Open-Meteo (free, no key). Returns temperature (°C), wind speed,
    and a human-readable weather description derived from WMO weather codes.
    """
    WMO_CODES = {
        0: "Clear sky", 1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast",
        45: "Foggy", 48: "Depositing rime fog",
        51: "Light drizzle", 53: "Moderate drizzle", 55: "Dense drizzle",
        61: "Slight rain", 63: "Moderate rain", 65: "Heavy rain",
        71: "Slight snow", 73: "Moderate snow", 75: "Heavy snow",
        80: "Slight rain showers", 81: "Moderate rain showers", 82: "Violent rain showers",
        95: "Thunderstorm", 96: "Thunderstorm with slight hail", 99: "Thunderstorm with heavy hail",
    }
    try:
        url = "https://api.open-meteo.com/v1/forecast"
        params = {
            "latitude": latitude,
            "longitude": longitude,
            "current": "temperature_2m,apparent_temperature,weather_code,wind_speed_10m,relative_humidity_2m",
            "timezone": "auto",
        }
        r = requests.get(url, params=params, timeout=20)
        r.raise_for_status()
        current = r.json().get("current", {})
        code = current.get("weather_code", -1)
        current["description"] = WMO_CODES.get(code, f"Weather code {code}")
        return current
    except requests.RequestException as e:
        return {"error": f"Weather API failed: {str(e)}"}


# ─────────────────────────────────────────
# 2. BOOK RECS  (Open Library — no key)
# ─────────────────────────────────────────
@mcp.tool()
def book_recs(topic: str, limit: int = 5) -> Dict[str, Any]:
    """
    Return book recommendations for a given topic/genre using Open Library search.
    Each result includes title, author, first publication year, and an Open Library URL.
    """
    try:
        r = requests.get(
            "https://openlibrary.org/search.json",
            params={"q": topic, "limit": limit},
            timeout=20,
        )
        r.raise_for_status()
        docs = r.json().get("docs", [])
        picks: List[Dict[str, Any]] = []
        for d in docs:
            key = d.get("key", "")
            picks.append({
                "title": d.get("title", "Unknown title"),
                "author": (d.get("author_name") or ["Unknown author"])[0],
                "year": d.get("first_publish_year"),
                "url": f"https://openlibrary.org{key}" if key else None,
            })
        return {"topic": topic, "count": len(picks), "results": picks}
    except requests.RequestException as e:
        return {"error": f"Open Library API failed: {str(e)}"}


# ─────────────────────────────────────────
# 3. JOKES  (JokeAPI — no key)
# ─────────────────────────────────────────
@mcp.tool()
def random_joke() -> Dict[str, Any]:
    """
    Return a single, safe, family-friendly one-liner joke from JokeAPI.
    Safe-mode is enabled so no dark/explicit content is returned.
    """
    try:
        r = requests.get(
            "https://v2.jokeapi.dev/joke/Any",
            params={"type": "single", "safe-mode": True},
            timeout=20,
        )
        r.raise_for_status()
        data = r.json()
        if data.get("error"):
            return {"joke": "Why don't scientists trust atoms? Because they make up everything!"}
        return {"joke": data.get("joke", "No joke found"), "category": data.get("category")}
    except requests.RequestException as e:
        # Fallback joke so the agent never gets stuck
        return {"joke": "Why did the scarecrow win an award? Because he was outstanding in his field!"}


# ─────────────────────────────────────────
# 4. DOG PHOTO  (Dog CEO — no key)
# ─────────────────────────────────────────
@mcp.tool()
def random_dog() -> Dict[str, Any]:
    """
    Return a random dog image URL from the Dog CEO API.
    The 'message' field in the response contains the direct image URL.
    """
    try:
        r = requests.get("https://dog.ceo/api/breeds/image/random", timeout=20)
        r.raise_for_status()
        data = r.json()
        return {
            "image_url": data.get("message", ""),
            "status": data.get("status", ""),
        }
    except requests.RequestException as e:
        return {"error": f"Dog CEO API failed: {str(e)}"}


# ─────────────────────────────────────────
# 5. TRIVIA  (Open Trivia DB — no key)
# ─────────────────────────────────────────
@mcp.tool()
def trivia() -> Dict[str, Any]:
    """
    Return one multiple-choice trivia question from Open Trivia DB.
    Includes the question, correct answer, incorrect options, category, and difficulty.
    HTML entities in text are automatically unescaped.
    """
    try:
        r = requests.get(
            "https://opentdb.com/api.php",
            params={"amount": 1, "type": "multiple"},
            timeout=20,
        )
        r.raise_for_status()
        results = r.json().get("results", [])
        if not results:
            return {"error": "No trivia question returned"}
        q = results[0]
        # Unescape HTML entities (Open Trivia DB sends &amp; etc.)
        q["question"] = html.unescape(q["question"])
        q["correct_answer"] = html.unescape(q["correct_answer"])
        q["incorrect_answers"] = [html.unescape(a) for a in q["incorrect_answers"]]
        # Combine and shuffle all answers for display
        import random
        all_answers = q["incorrect_answers"] + [q["correct_answer"]]
        random.shuffle(all_answers)
        return {
            "category": q.get("category"),
            "difficulty": q.get("difficulty"),
            "question": q["question"],
            "options": all_answers,
            "correct_answer": q["correct_answer"],
        }
    except requests.RequestException as e:
        return {"error": f"Trivia API failed: {str(e)}"}



# ─────────────────────────────────────────
# 6. CAT PHOTO  (TheCatAPI — no key)
# ─────────────────────────────────────────
@mcp.tool()
def random_cat() -> Dict[str, Any]:
    """
    Return a random cat image URL from the TheCatAPI.
    The response contains 'image_url' pointing to the direct image.
    """
    try:
        r = requests.get("https://api.thecatapi.com/v1/images/search", timeout=20)
        r.raise_for_status()
        data = r.json()
        if data and isinstance(data, list):
            return {"image_url": data[0].get("url", ""), "status": "success"}
        return {"error": "Invalid response format"}
    except requests.RequestException as e:
        return {"error": f"TheCatAPI failed: {str(e)}"}



# ─────────────────────────────────────────
# 8. ADVICE  (AdviceSlip — no key)
# ─────────────────────────────────────────
@mcp.tool()
def get_advice() -> Dict[str, Any]:
    """
    Return a random piece of general advice or wisdom from AdviceSlip.
    """
    try:
        r = requests.get("https://api.adviceslip.com/advice", timeout=20)
        r.raise_for_status()
        data = r.json()
        slip = data.get("slip", {})
        return {
            "advice": slip.get("advice", "No advice found today."),
            "id": slip.get("id")
        }
    except requests.RequestException as e:
        return {"advice": "Always look on the bright side of life!", "error": str(e)}


# ─────────────────────────────────────────
# 7. RIDDLE OF THE DAY  (Riddles API — no key)
# ─────────────────────────────────────────
@mcp.tool()
def get_riddle() -> Dict[str, Any]:
    """
    Return a random riddle with its question and answer.
    """
    RIDDLES = [
        {"riddle": "I speak without a mouth and hear without ears. I have no body, but I come alive with wind. What am I?", "answer": "An echo"},
        {"riddle": "You measure my life in hours and I serve you by expiring. I'm quick when I'm thin and slow when I'm fat. The wind is my enemy. What am I?", "answer": "A candle"},
        {"riddle": "I have keys but no locks. I have space but no room. You can enter but can't go outside. What am I?", "answer": "A keyboard"},
        {"riddle": "What has hands but cannot clap?", "answer": "A clock"},
        {"riddle": "What is full of holes but still holds water?", "answer": "A sponge"},
        {"riddle": "What gets wet while drying?", "answer": "A towel"},
        {"riddle": "The more of them you take, the more you leave behind. What are they?", "answer": "Footsteps"},
        {"riddle": "What belongs to you, but other people use it more than you do?", "answer": "Your name"},
        {"riddle": "I follow you all day long, but when the sun goes down I disappear. What am I?", "answer": "Your shadow"},
        {"riddle": "What has to be broken before you can use it?", "answer": "An egg"}
    ]
    try:
        r = requests.get("https://riddles-api.vercel.app/random", timeout=10)
        r.raise_for_status()
        data = r.json()
        return {
            "riddle": data.get("riddle"),
            "answer": data.get("answer")
        }
    except Exception:
        import random
        return random.choice(RIDDLES)


# ─────────────────────────────────────────
# 8. NUMBER TRIVIA  (NumbersAPI — no key)
# ─────────────────────────────────────────
@mcp.tool()
def number_trivia() -> Dict[str, Any]:
    """
    Return an interesting, random trivia fact about a number.
    """
    FACTS = [
        "0 is the only number that cannot be represented in Roman numerals.",
        "7 is the most popular 'favorite number' in the world across multiple cultures.",
        "9 is the number of symphonies Ludwig van Beethoven completed before his death.",
        "12 is the number of people who have ever walked on the Earth's moon.",
        "13 is known as a 'baker's dozen', originating from when bakers added a 13th loaf to avoid penalties for short weight.",
        "23 is the magic number in the Birthday Paradox: with just 23 people in a room, there is a 50.7% chance that at least two share a birthday.",
        "28 is a perfect number, which means it equals the sum of its proper positive divisors (1 + 2 + 4 + 7 + 14).",
        "73 is Sheldon Cooper's favorite number because it is the 21st prime number, its mirror (37) is the 12th prime, and its mirror (21) is the product of 7 and 3.",
        "100 is the temperature in Celsius at which water boils under standard atmospheric pressure.",
        "1729 is the Hardy-Ramanujan number, the smallest number expressible as the sum of two cubes in two different ways (1³ + 12³ and 9³ + 10³).",
        "4 is the only number in the English language that has the same number of letters as its value.",
        "8 is considered an extremely lucky number in Chinese culture because its pronunciation ('Ba') sounds similar to the word for wealth or fortune.",
        "111 is a repdigit, meaning all its digits are the same, and is also called a 'Nelson' in cricket scoring.",
        "40 is the only number whose letters are in alphabetical order when spelled out (f-o-r-t-y).",
        "360 is a highly composite number, making it incredibly easy to divide into equal portions (which is why there are 360 degrees in a circle)."
    ]
    try:
        r = requests.get("http://numbersapi.com/random/trivia", timeout=5)
        if r.status_code == 200 and "404" not in r.text and "aaPanel" not in r.text:
            return {"fact": r.text.strip()}
    except Exception:
        pass

    import random
    return {"fact": random.choice(FACTS)}


if __name__ == "__main__":
    mcp.run()  # Runs as stdio MCP server


