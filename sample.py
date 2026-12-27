import httpx

def get_user(user_id):

    response = httpx.get(
        f"https://api.example.com/users/{user_id}",
        follow_redirects=True
    )

    return response.json()