# Authentication Testing Guide

This backend is built with **FastAPI (Python)**. It provides the same authentication flow you requested: signup, login, bcrypt password hashing, JWT tokens, auth middleware, and a protected `/profile` endpoint.

## Endpoints

| Endpoint | Method | Auth Required |
|----------|--------|---------------|
| `/signup` | POST | No |
| `/login` | POST | No |
| `/profile` | GET | Yes (`Authorization: Bearer <token>`) |

## Start the Server

```powershell
.venv\Scripts\python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

API docs: http://127.0.0.1:8000/docs

## Run Automated Tests

```powershell
.venv\Scripts\python -m pytest tests/test_auth.py -v
```

---

## Test Cases

### 1. Signup with valid data

| Field | Value |
|-------|-------|
| **Endpoint** | `/signup` |
| **HTTP Method** | `POST` |
| **Headers** | `Content-Type: application/json` |
| **Request Body** | `{"name":"Jane Doe","email":"jane@example.com","password":"secret123"}` |
| **Expected Status** | `201` |
| **Expected Response** | `{"message":"User registered successfully","user":{"id":1,"name":"Jane Doe","email":"jane@example.com"}}` |

---

### 2. Signup with an existing email

| Field | Value |
|-------|-------|
| **Endpoint** | `/signup` |
| **HTTP Method** | `POST` |
| **Headers** | `Content-Type: application/json` |
| **Request Body** | `{"name":"Jane Doe","email":"jane@example.com","password":"secret123"}` |
| **Expected Status** | `400` |
| **Expected Response** | `{"detail":"Email already registered"}` |

---

### 3. Login with correct credentials

| Field | Value |
|-------|-------|
| **Endpoint** | `/login` |
| **HTTP Method** | `POST` |
| **Headers** | `Content-Type: application/json` |
| **Request Body** | `{"email":"jane@example.com","password":"secret123"}` |
| **Expected Status** | `200` |
| **Expected Response** | `{"message":"Login successful","access_token":"<jwt>","token_type":"bearer","user":{"id":1,"name":"Jane Doe","email":"jane@example.com"}}` |

---

### 4. Login with an incorrect password

| Field | Value |
|-------|-------|
| **Endpoint** | `/login` |
| **HTTP Method** | `POST` |
| **Headers** | `Content-Type: application/json` |
| **Request Body** | `{"email":"jane@example.com","password":"wrong-password"}` |
| **Expected Status** | `401` |
| **Expected Response** | `{"detail":"Invalid password"}` |

---

### 5. Login with a non-existent email

| Field | Value |
|-------|-------|
| **Endpoint** | `/login` |
| **HTTP Method** | `POST` |
| **Headers** | `Content-Type: application/json` |
| **Request Body** | `{"email":"missing@example.com","password":"secret123"}` |
| **Expected Status** | `404` |
| **Expected Response** | `{"detail":"User not found"}` |

---

### 6. Access `/profile` without a token

| Field | Value |
|-------|-------|
| **Endpoint** | `/profile` |
| **HTTP Method** | `GET` |
| **Headers** | _(none)_ |
| **Request Body** | _(none)_ |
| **Expected Status** | `401` |
| **Expected Response** | `{"detail":"Authorization token required"}` |

---

### 7. Access `/profile` with an invalid token

| Field | Value |
|-------|-------|
| **Endpoint** | `/profile` |
| **HTTP Method** | `GET` |
| **Headers** | `Authorization: Bearer not-a-real-token` |
| **Request Body** | _(none)_ |
| **Expected Status** | `401` |
| **Expected Response** | `{"detail":"Invalid token"}` |

---

### 8. Access `/profile` with an expired token

| Field | Value |
|-------|-------|
| **Endpoint** | `/profile` |
| **HTTP Method** | `GET` |
| **Headers** | `Authorization: Bearer <expired-jwt>` |
| **Request Body** | _(none)_ |
| **Expected Status** | `401` |
| **Expected Response** | `{"detail":"Token has expired"}` |

> In Postman, use request **8. Profile - Expired Token** from the collection, or generate an expired token via the automated test suite.

---

### 9. Access `/profile` with a valid token

| Field | Value |
|-------|-------|
| **Endpoint** | `/profile` |
| **HTTP Method** | `GET` |
| **Headers** | `Authorization: Bearer <valid-jwt-from-login>` |
| **Request Body** | _(none)_ |
| **Expected Status** | `200` |
| **Expected Response** | `{"message":"Profile retrieved successfully","user":{"id":1,"name":"Jane Doe","email":"jane@example.com"}}` |

---

## Postman Setup

1. Open Postman.
2. Click **Import** and select `postman/Expense_Tracker_Auth.postman_collection.json`.
3. Confirm the collection variable `baseUrl` is `http://127.0.0.1:8000`.
4. Start the backend server.

### Step-by-step manual testing

1. Run **1. Signup - Valid Data** → expect `201`.
2. Run **2. Signup - Existing Email** → expect `400`.
3. Run **3. Login - Correct Credentials** → expect `200`; the collection saves `accessToken` automatically.
4. Run **4. Login - Incorrect Password** → expect `401`.
5. Run **5. Login - Non-existent Email** → expect `404`.
6. Run **6. Profile - Without Token** → expect `401`.
7. Run **7. Profile - Invalid Token** → expect `401`.
8. Run **8. Profile - Expired Token** → expect `401`.
9. Run **9. Profile - Valid Token** → expect `200` (uses saved `accessToken` from step 3).

---

## curl Examples

```bash
# Signup
curl -X POST http://127.0.0.1:8000/signup \
  -H "Content-Type: application/json" \
  -d "{\"name\":\"Jane Doe\",\"email\":\"jane@example.com\",\"password\":\"secret123\"}"

# Login
curl -X POST http://127.0.0.1:8000/login \
  -H "Content-Type: application/json" \
  -d "{\"email\":\"jane@example.com\",\"password\":\"secret123\"}"

# Profile (replace TOKEN)
curl http://127.0.0.1:8000/profile \
  -H "Authorization: Bearer TOKEN"
```

---

## Implementation Notes

- Passwords are hashed with **bcrypt** before storage (`auth.py`, `user_store.py`).
- JWT tokens are issued on successful login (`auth.py`).
- `JWTAuthMiddleware` protects `/profile` by verifying the `Authorization` header (`auth_middleware.py`).
- Users are stored in `users.json` (gitignored).
- Set `JWT_SECRET` in production for a secure signing key.
