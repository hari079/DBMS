import requests
import json

def test_register():
    url = "http://localhost:5000/api/auth/register"
    data = {
        "username": "testdoc_valid_lic_02",
        "email": "testdoc_valid_02@example.com",
        "password": "password123",
        "first_name": "Test",
        "last_name": "Doctor",
        "user_type": "doctor",
        "license_number": "DOC987654"
    }
    response = requests.post(url, json=data)
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.json()}")

if __name__ == "__main__":
    test_register()
