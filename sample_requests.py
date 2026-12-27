import requests


def get_user(user_id: int):

    url = f"https://api.example.com/users/{user_id}"

    response = requests.get(
        url,
        headers={
            "Accept": "application/json"
        },
        timeout=10,
    )

    response.raise_for_status()

    return response.json()