"""Exercise the exact pinned OAuth2 Proxy binary against the local disposable issuer."""
import http.cookiejar
import urllib.error
import urllib.request


class StopAtRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def start_sign_in(opener):
    try:
        opener.open('http://127.0.0.1:14181/upstream', timeout=15).close()
    except urllib.error.HTTPError as error:
        with error:
            assert error.code == 302, f'Expected login redirect, got HTTP {error.code}'
            return error.headers['Location']
    raise AssertionError('Expected login redirect')


for name in ['owner', 'other-user', 'wrong-issuer', 'wrong-audience', 'wrong-nonce', 'bad-signature']:
    urllib.request.urlopen('http://127.0.0.1:19000/case?name=' + name).close()
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    try:
        response = opener.open('http://127.0.0.1:14181/upstream', timeout=15)
    except urllib.error.HTTPError as error:
        response = error
    reached = 'OWNER_UPSTREAM_REACHED' in response.read().decode()
    assert reached == (name == 'owner'), f'{name}: unexpected upstream authorization (HTTP {response.code})'
    print(f'{name}: ' + ('allowed' if reached else 'denied'))

urllib.request.urlopen('http://127.0.0.1:19000/case?name=owner').close()
cookies = http.cookiejar.CookieJar()
start = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cookies), StopAtRedirect())
finish = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cookies))
first = start_sign_in(start)
second = start_sign_in(start)
for authorization_url in (first, second):
    with finish.open(authorization_url, timeout=15) as response:
        assert b'OWNER_UPSTREAM_REACHED' in response.read(), 'Overlapping sign-in did not reach upstream'
print('overlapping sign-ins: both allowed')
print('PROXY_IDENTITY_SIGNATURE_ISSUER_AUDIENCE_NONCE_TESTS_PASSED')
