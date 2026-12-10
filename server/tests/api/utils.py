from flaskr.utils.token import encode_token

def get_auth_headers(client, user_id=1, org_id=1):
    app = client.application
    token = encode_token({"user_id": user_id, "org_id": org_id})
    return {
        "Authorization": f"Bearer {token}",
        "QfqqVersion": "1.0.0"
    }

def get_default_headers():
    return {
        "QfqqVersion": "1.0.0"
    }
