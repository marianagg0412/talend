import requests
from bs4 import BeautifulSoup
import json
import re
from requests.adapters import HTTPAdapter, Retry

BASE_URL = "https://books.toscrape.com/"

# --- HTTP Session with retries ---
session = requests.Session()
retries = Retry(total=5, backoff_factor=1, status_forcelist=[500, 502, 503, 504])
session.mount("http://", HTTPAdapter(max_retries=retries))
session.mount("https://", HTTPAdapter(max_retries=retries))

def fetch(url: str):
    """Fetch a page with retries and correct encoding."""
    res = session.get(url, timeout=10)
    res.encoding = "utf-8"
    return res

# --- Scrape all categories ---
def scrape_categories():
    res = fetch(BASE_URL)
    soup = BeautifulSoup(res.text, "html.parser")
    cats = soup.select("div.side_categories ul li ul li a")

    categories = []
    for c in cats:
        name = c.get_text(strip=True)
        url = BASE_URL + c["href"]
        categories.append((name, url))
    return categories

# --- Scrape all books in a category ---
def scrape_books_in_category(category_name, category_url, output_file):
    page_url = category_url
    while True:
        res = fetch(page_url)
        soup = BeautifulSoup(res.text, "html.parser")

        books = soup.select("article.product_pod h3 a")
        for b in books:
            book_url = BASE_URL + "catalogue/" + b["href"].replace("../../../", "")
            scrape_book_detail(book_url, category_name, output_file)

        # Next page?
        next_page = soup.select_one("li.next a")
        if next_page:
            page_url = category_url.replace("index.html", "") + next_page["href"]
        else:
            break

# --- Scrape all books in a category (to list) ---
def scrape_books_in_category_to_list(category_name, category_url, books_list):
    page_url = category_url
    while True:
        res = fetch(page_url)
        soup = BeautifulSoup(res.text, "html.parser")

        books = soup.select("article.product_pod h3 a")
        for b in books:
            book_url = BASE_URL + "catalogue/" + b["href"].replace("../../../", "")
            scrape_book_detail_to_list(book_url, category_name, books_list)

        # Next page?
        next_page = soup.select_one("li.next a")
        if next_page:
            page_url = category_url.replace("index.html", "") + next_page["href"]
        else:
            break

# --- Scrape book details ---
def scrape_book_detail(book_url, category_name, output_file):
    res = fetch(book_url)
    soup = BeautifulSoup(res.text, "html.parser")

    title = soup.h1.get_text(strip=True)

    rating_str = soup.select_one("p.star-rating")["class"][1]

    table = {row.th.get_text(strip=True): row.td.get_text(strip=True)
             for row in soup.select("table.table.table-striped tr")}

    availability = table.get("Availability", "")

    raw_data = {
        "title": title,
        "stock_text": availability,  # keep raw availability text
        "price_excl_tax": table.get("Price (excl. tax)", ""),
        "tax": table.get("Tax", ""),
        "upc": table.get("UPC", ""),
        "rating_raw": rating_str,
        "category": category_name
    }

    # Append JSON line
    with open(output_file, "a", encoding="utf-8") as f:
        f.write(json.dumps(raw_data) + "\n")

    print(f"Saved: {title}")

# --- Scrape book details (to list) ---
def scrape_book_detail_to_list(book_url, category_name, books_list):
    res = fetch(book_url)
    soup = BeautifulSoup(res.text, "html.parser")

    title = soup.h1.get_text(strip=True)

    rating_str = soup.select_one("p.star-rating")["class"][1]

    table = {row.th.get_text(strip=True): row.td.get_text(strip=True)
             for row in soup.select("table.table.table-striped tr")}

    availability = table.get("Availability", "")

    raw_data = {
        "title": title,
        "stock_text": availability,  # keep raw availability text
        "price_excl_tax": table.get("Price (excl. tax)", ""),
        "tax": table.get("Tax", ""),
        "upc": table.get("UPC", ""),
        "rating_raw": rating_str,
        "category": category_name
    }

    books_list.append(raw_data)
    print(f"Saved: {title}")

# --- MAIN ---
if __name__ == "__main__":
    output_file = "books_raw.json"
    
    # Store all books in memory first
    all_books = []

    categories = scrape_categories()
    for name, url in categories:
        print(f"Scraping category: {name}")
        scrape_books_in_category_to_list(name, url, all_books)

    # Write as proper JSON array
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(all_books, f, indent=2, ensure_ascii=False)

    print("Scraping complete. Data saved to", output_file)
