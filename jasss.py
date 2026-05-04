import requests
import argparse
import re
import os
from urllib.parse import urlparse
from bs4 import BeautifulSoup

def clean_filename(url):
    parsed = urlparse(url)
    raw = parsed.netloc + parsed.path
    clean = re.sub(r'[^a-zA-Z0-9]', '', raw)
    return clean[:80] if clean else "page"

def normalize_url(url):
    if not url.startswith(('http://', 'https://')):
        url = 'https://' + url
    return url

def get_headers():
    return {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Accept-Language': 'en-US,en;q=0.9',
        'Accept-Encoding': 'gzip, deflate, br',
        'Connection': 'keep-alive',
        'Upgrade-Insecure-Requests': '1',
        'Sec-Fetch-Dest': 'document',
        'Sec-Fetch-Mode': 'navigate',
        'Sec-Fetch-Site': 'none',
        'Cache-Control': 'max-age=0',
    }

def check_site_availability(url):
    try:
        headers = get_headers()
        response = requests.get(url, headers=headers, timeout=12)
        if response.status_code == 200:
            print("Website is available (online)")
            return True
        elif response.status_code == 503:
            print("Website returned error 503 (possibly bot protection)")
            return True
        else:
            print(f"Website is unavailable (status code: {response.status_code})")
            return False
    except requests.exceptions.RequestException as e:
        print(f"Website is unavailable (connection error: {e})")
        return False

def extract_value_after_keyword(html, keyword):
    keyword_lower = keyword.lower()
    html_lower = html.lower()
    positions = [m.start() for m in re.finditer(re.escape(keyword_lower), html_lower)]
    if not positions:
        return None
    results = []
    for pos in positions[:3]:
        start = pos + len(keyword)
        snippet = html[start:start + 200]
        quote_match = re.search(r'["\']([^"\']{3,80})["\']', snippet)
        if quote_match:
            results.append(quote_match.group(1).strip())
            continue
        colon_match = re.search(r':\s*([^<]{3,80})', snippet)
        if colon_match:
            value = colon_match.group(1).strip()
            if value:
                results.append(value)
                continue
        soup = BeautifulSoup(snippet, "html.parser")
        text = soup.get_text(separator=" ", strip=True)
        text = re.sub(r'\s+', ' ', text).strip()
        if text and len(text) > 2:
            results.append(text[:80])
    unique_results = list(dict.fromkeys(results))
    return unique_results[0] if unique_results else None

def search_keywords(html, keywords):
    print("\nSearch results:\n")
    found_any = False
    for keyword in keywords:
        value = extract_value_after_keyword(html, keyword)
        if value:
            print(f"{keyword}: {value}")
            found_any = True
        else:
            print(f"{keyword}: not found")
    if not found_any:
        print("\nNo keywords were found on the page.")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('-s', '--site', required=True, help='Target website URL')
    args = parser.parse_args()
    url = normalize_url(args.site)
    if not check_site_availability(url):
        return
    try:
        headers = get_headers()
        response = requests.get(url, headers=headers, timeout=15)
        html = response.text
    except Exception as e:
        print(f"Error downloading the page: {e}")
        return
    filename = clean_filename(url) + ".html"
    filepath = os.path.join(os.getcwd(), filename)
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(html)
    print(f"\nWebsite downloaded to file {filename}")
    keywords_input = input("\nEnter keywords to search (comma separated): ").strip()
    if not keywords_input:
        print("No keywords entered.")
        return
    keywords = [k.strip() for k in keywords_input.split(',') if k.strip()]
    search_keywords(html, keywords)

if __name__ == "__main__":
    main()
