
import requests
import json
import time
import asyncio
import threading

API_URL = "https://httpbin.org"

# Intentionally poorly designed legacy implementation
def call_api(
    endpoint,
    method="GET",
    params=None,
    data=None,
    headers=None,
    token=None,
    username=None,
    password=None,
    timeout=None,
    stream=False,
    allow_redirects=True,
    session=None
):
    try:
        if session is None:
            session = requests.Session()

        url = API_URL + endpoint

        if headers is None:
            headers = {}

        if token:
            headers["Authorization"] = "Bearer " + token

        auth = None
        if username and password:
            auth = (username, password)

        if method == "GET":
            response = session.get(
                url,
                params=params,
                headers=headers,
                auth=auth,
                timeout=timeout
            )

        elif method == "POST":
            response = session.post(
                url,
                data=json.dumps(data),
                headers=headers,
                auth=auth,
                timeout=timeout
            )

        elif method == "PUT":
            response = session.put(
                url,
                data=json.dumps(data),
                headers=headers,
                auth=auth,
                timeout=timeout
            )

        elif method == "PATCH":
            response = session.patch(
                url,
                data=json.dumps(data),
                headers=headers,
                auth=auth,
                timeout=timeout
            )

        elif method == "DELETE":
            response = session.delete(
                url,
                params=params,
                headers=headers,
                auth=auth,
                timeout=timeout
            )

        else:
            return {"error": "Invalid HTTP method"}

        if stream:
            return response.iter_content(chunk_size=1024)

        if response.status_code >= 400:
            print("API Error:", response.status_code)
            return {
                "status": response.status_code,
                "error": response.text
            }

        try:
            return response.json()
        except Exception:
            return response.text

    except Exception as e:
        print("Something went wrong:", e)
        return None


# Session management
def create_session():
    s = requests.Session()
    s.headers.update({
        "User-Agent": "LegacyClient/1.0"
    })
    return s


# Authentication
def login(username, password):
    response = requests.post(
        API_URL + "/basic-auth/" + username + "/" + password,
        auth=(username, password)
    )
    return response.json()


# Async API call - intentionally incorrect
async def async_call(endpoint):
    response = requests.get(API_URL + endpoint)
    return response.json()


# Streaming API
def stream_api(endpoint):
    response = requests.get(
        API_URL + endpoint,
        stream=True
    )
    return response.iter_content(chunk_size=512)


# Redirect handling
def redirect_api(endpoint):
    response = requests.get(
        API_URL + endpoint,
        allow_redirects=True
    )
    return response.url


# Timeout handling
def timeout_api(endpoint):
    response = requests.get(
        API_URL + endpoint,
        timeout=None
    )
    return response.json()


# Advanced configuration
def advanced_api(endpoint):
    session = requests.Session()

    session.verify = False
    session.trust_env = True

    response = session.get(
        API_URL + endpoint
    )

    return response.text
