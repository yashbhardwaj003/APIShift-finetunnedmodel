import requests

def call_api():
    url = "https://jsonplaceholder.typicode.com/posts/1"
    try:
        resp = requests.get(url)
        if resp.status_code == 200:
            return resp.json()
        else:
            print("Error:", resp.status_code)
            return None
    except requests.exceptions.RequestException as e:
        print("Request failed:", e)
        return None