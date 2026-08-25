from urllib.parse import urljoin, urlparse, parse_qs
import config
import requests 
from bs4 import BeautifulSoup
import io
try:
    from PIL import Image, ExifTags
    HAVE_PIL = True
except ImportError:
    HAVE_PIL = False

TARGET_HOST = urlparse(config.START_URL).netloc 
SESSION = requests.Session()
SESSION.auth = (config.USERNAME, config.PASSWORD)

def in_scope(url):
    """Keep the crawl on the target host so we never send creds off-site."""
    return urlparse(url).netloc == TARGET_HOST
 
 
def fetch(url):
    try:
        response = SESSION.get(url,headers={"X-Forwarded-For": config.GERMAN_IP}, timeout=config.TIMEOUT)
        if response.status_code != 200:
            return None, f"HTTP {response.status_code}"
        return response, None
    except requests.exceptions.RequestException as e:
        return None, str(e)
 
def find_passwords(content):
    """Shared regex helper. Works on str or bytes."""
    if isinstance(content, bytes):
        content = content.decode("latin-1", errors="ignore")
    return set(config.RE_PASS.findall(content))
 
 
def pull_links(content, base_url):
    """Resource URLs from tag attributes (BeautifulSoup) + CSS url(...)."""
    raw_links = []

    # 1. url(...) -- covers inline <style>, style="" attributes, AND external
    #    .css files uniformly, since we just scan the whole body. When called
    #    on a stylesheet, base_url is the .css URL, so relative refs resolve
    #    against the stylesheet's location, which is correct.
    for u in config.RE_CSS_URL.findall(content):
        raw_links.append(u)

    # 2. Tag attributes via BeautifulSoup (robust to malformed HTML).
    soup = BeautifulSoup(content, "html.parser")
    attr_map = {
        "a": "href", "link": "href", "img": "src", "script": "src",
        "iframe": "src", "source": "src", "video": "src", "audio": "src",
        "embed": "src", "object": "data",
    }
    for tag, attr in attr_map.items():
        for el in soup.find_all(tag):
            if el.get(attr):
                raw_links.append(el[attr])

    # srcset: "a.png 1x, b.png 2x" -> a.png, b.png
    for el in soup.find_all(["img", "source"]):
        srcset = el.get("srcset")
        if srcset:
            for part in srcset.split(","):
                part = part.strip()
                if part:
                    raw_links.append(part.split()[0])

    # absolutize, drop fragments, skip inline data: URIs
    out = []
    for raw in raw_links:
        if raw.startswith("data:"):
            continue
        out.append(urljoin(base_url, raw).split("#")[0])
    return out

def page_in_bounds(url):
    """Skip pagination-trap URLs: allow page<=MAX_PAGE, block anything higher."""
    vals = parse_qs(urlparse(url).query).get("page")
    if not vals:
        return True          
    try:
        return int(vals[0]) <= config.MAX_PAGE
    except ValueError:
        return True          


def image_check(content):
    """metadata + byte scan of an image resource."""
    found = set()

    # 1. Byte scan: catches a password appended to the file or sitting in an
    #    uncompressed field as plain ASCII.
    found |= find_passwords(content)

    if not HAVE_PIL:
        return found

    try:
        img = Image.open(io.BytesIO(content))
    except Exception:
        return found  # not a decodable image; the byte scan already ran

    # 2. Metadata scan. Pillow decompresses PNG zTXt chunks here, so this
    #    catches text the raw byte scan physically cannot see.
    for value in img.info.values():
        found |= find_passwords(str(value))
        if isinstance(value, (bytes, bytearray)):
            found |= find_passwords(value)

    # EXIF (JPEG/TIFF): base IFD plus the Exif/GPS sub-IFDs, where fields
    # like UserComment and ImageDescription live.
    exif = img.getexif()
    if exif:
        for value in exif.values():
            found |= find_passwords(str(value))
        for ifd in (ExifTags.IFD.Exif, ExifTags.IFD.GPSInfo):
            try:
                for value in exif.get_ifd(ifd).values():
                    found |= find_passwords(str(value))
                    if isinstance(value, (bytes, bytearray)):
                        found |= find_passwords(value)
            except Exception:
                pass

    return found