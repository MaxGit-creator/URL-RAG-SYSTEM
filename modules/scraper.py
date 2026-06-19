import requests
import trafilatura #Content Extractor
from bs4 import BeautifulSoup #Rule based HTML Extractor
from urllib.parse import urlparse #Breaks a url into parts (Schema,netloc,path)

#Validation of URL
def is_valid_url(url:str) -> bool:
    '''check if the string is a proper URL(Must have a Scheme http/https and a domain)'''

    try:
        result = urlparse(url.strip())
        return all([result.scheme in ("http","https"), result.netloc])
    except Exception:
        return False
    


#Clean Row Text 
def clean_text(text:str) -> str:
    '''Removes extra white spaces and blank lines from the extracted text'''
    lines =text.splitlines()
    cleaned =[line.strip() for line in lines if line.strip()]
    return "\n".join(cleaned)

# raw_text = " Artificial intelligence      is becoming  \n  more and more         \n        popular              \n      in today's world.          \n      The technology,   \n     technology,        \n     technology      \n      is being used           \n         in many different        \n      different           \n         industries such as healthcare,         \n      education,          \n           finance, and retail.Many companies          \n          are investing heavily         \n        heavily          \n           in AI solutions         \n           because they believe    \n                that these systems\n                can improve efficiency            \n             and productivity.However, there are also           \n        some challenges           \n          and challenges            \n         related to data privacy,            \n         ethics, and implementation                  \n    costs.Overall, AI has the potential              \n    to transform            \n       transform       \n           the way people work              "
# print(clean_text(raw_text))

#BeutifulSoup Fallback

def bs4_extract(html: str) ->str:
    soup =BeautifulSoup(html,"html.parser")

    #Remove irrelevant tags
    tags = ["script","style","nav","footer","header","aside"]
    for tag in soup(tags):
        tag.decompose()

    #Collect paragraph text
    paragraphs = soup.find_all("p")
    text ="\n".join([p.get_text() for p in paragraphs])
    return text

#Main Function

def scrape_url(url: str) -> str:

    #validation
    if not is_valid_url(url):
        raise ValueError(f"Invalid URL Provided: {url}")
    
    #Fetch HTML 
    try:
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            )
        }
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        html = response.text

    except requests.exceptions.Timeout:
        raise TimeoutError(f"Request timed out for URL: {url}")
    except requests.exceptions.HTTPError as e:
        raise ConnectionError(f"HTTP error fetching URL: {e}")
    except requests.exceptions.RequestException as e:
        raise ConnectionError(f"Failed to fetch URL: {e}")
    
    #Trying trafilature 
    extracted =trafilatura.extract(
        html,
        include_comments=False,
        include_tables=True,
        no_fallback=False
    )

    #If Trafilature Fails Fallback to bs4
    if not extracted or len(extracted.strip()) < 100:

        extracted =bs4_extract(html)

    #Final check
    if not extracted or len(extracted.strip()) < 50:
        raise ValueError(
            "Could not Extract meaningful content from this page"
        )
    
    return clean_text(extracted)

#==============================================================================

# if __name__ == "__main__":
#     test_url = "https://www.netflix.com/in/"
#     print(f"Scraping: {test_url}\n")

#     text = scrape_url(test_url)

#     print(f"✅ Extracted {len(text)} characters")
#     print(f"✅ Word count: {len(text.split())} words")
#     print("\n--- First 500 characters ---\n")
#     print(text[:500])