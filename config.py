
import re 

START_URL = 'http://54.214.7.161/'
USERNAME = 'hidden'
PASSWORD = 'hidden'
GERMAN_IP = '85.214.132.117'
DECOY = "VISUALPING{0000deadbeef0000}"

RE_PASS = re.compile(r"VISUALPING\{[0-9a-fA-F]{16}\}")
RE_CSS_URL = re.compile(r"""url\(\s*['"]?([^'")]+)['"]?\s*\)""", re.IGNORECASE)

TIMEOUT = 10 
MAX_PAGE = 10