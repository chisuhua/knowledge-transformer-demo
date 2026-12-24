import urllib.request


def verify():
    return urllib.request.urlopen("http://example.invalid").status
