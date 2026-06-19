from urllib.parse import urlparse #Breaks a url into parts (Schema,netloc,path)

#Validation of URL
def is_valid_url(url:str) -> bool:
    '''check if the string is a proper URL(Must have a Scheme http/https and a domain)'''

    try:
        result = urlparse(url.strip())
        return all([result.scheme in ("http","https"), result.netloc])
    except Exception:
        return False
    
print(is_valid_url("www.com"))