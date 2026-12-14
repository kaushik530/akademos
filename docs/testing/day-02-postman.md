# Day 2 Postman / HTTP Walkthrough

Base URL used below: `http://127.0.0.1:8000` (start Uvicorn on that port if you
prefer the same URL). No real credentials or tokens are stored in this document.

Create a Postman environment with:

- `base_url` = `http://127.0.0.1:8000`
- `token` = empty
- `request_id` = a fresh UUID for each submission

## 1. Signup

`POST {{base_url}}/api/auth/signup`

```json
{
  "name": "Postman Learner",
  "email": "postman-learner@example.com",
  "password": "choose-a-local-test-password"
}
```

Expected: HTTP 200 with `access_token`, `token_type: "bearer"`, and a `user`
object. The response must not contain `password` or `password_hash`.

In the Postman **Tests** tab, save the token:

```js
pm.environment.set("token", pm.response.json().access_token);
```

## 2. Login

`POST {{base_url}}/api/auth/login`

```json
{
  "email": "postman-learner@example.com",
  "password": "choose-a-local-test-password"
}
```

Expected: HTTP 200 and the same contract as signup. A wrong password returns
HTTP 401 with a generic message.

## 3. Use the Bearer token

For every assessment request, add the header:

```text
Authorization: Bearer {{token}}
```

You can also use Postman's **Authorization → Bearer Token** tab with
`{{token}}`. Missing, malformed, or expired tokens return HTTP 401.

## 4. Request the next question

`GET {{base_url}}/api/assessments`

Expected:

```json
{
  "done": false,
  "question": {
    "id": "ARR-DIAG-01",
    "primary_kc": "ARR",
    "tagged_kcs": ["BIGO"],
    "kind": "diagnostic",
    "format": "typed",
    "stem": "...",
    "options": null
  }
}
```

The question ID and order are deterministic for a learner. Previously answered
questions are not returned.

## 5. Submit a correct answer

`POST {{base_url}}/api/assessments/submit`

```json
{
  "question_id": "<QUESTION_ID_FROM_GET>",
  "answer": "<CORRECT_OPTION_ID_OR_TYPED_ANSWER>",
  "request_id": "<FRESH_UUID>"
}
```

For local testing, the backend-only key is in
`backend/content/questions/*.json`; do not expect the API to reveal it. MCQs use
an option ID such as `a`. Typed questions use the expected answer or an explicit
accepted variant.

Expected: HTTP 200 with `correct: true`, an explanation, a mastery label such as
`no_evidence` or `looks_solid`, and `next: "question"` or `"done"`. Raw BKT
probabilities are not returned.

## 6. Submit a wrong answer

Use a valid but incorrect MCQ option ID (for example, a different option from the
same question). Expected: HTTP 200 with `correct: false`, the explanation, and the
updated label.

An invalid option ID returns HTTP 400. An unknown question ID returns HTTP 404.

## 7. Retry the same request ID

Repeat the exact same request from step 5 or 6 with the **same** `request_id`.

Expected: HTTP 200 with the previously stored result. A second response row is
not inserted and BKT is not updated twice.

Then retry with the same `request_id` but a different question or answer.
Expected: HTTP 409.

Trying a previously answered question with a **new** `request_id` also returns
HTTP 409.

## 8. Try an invalid token

`GET {{base_url}}/api/assessments` with:

```text
Authorization: Bearer not-a-real-token
```

Expected: HTTP 401 and `WWW-Authenticate: Bearer`.

## 9. Verify completion

Keep calling `GET /api/assessments` and submitting unseen questions. After all 20
validated questions are answered, the next GET returns HTTP 200:

```json
{
  "done": true,
  "question": null
}
```

Different learners can still receive the same question because histories are
per-user.

## 10. Verify the answer key is absent

Inspect a GET response before submission. It must not contain any of:

- `answer`
- `expected`
- `accepted_variants`
- `explanation`
- `misconception`
- `reviewed_by` / `review_status`
- any raw BKT probability field

MCQ options expose only `id` and `text`. The explanation appears only in the
submission response, after grading.

## Useful status codes

| Status | Meaning |
|---:|---|
| 200 | Success |
| 400 | Invalid answer format/option |
| 401 | Missing, invalid, or expired token |
| 404 | Unknown question ID |
| 409 | Duplicate email, already answered question, or request-ID conflict |
| 422 | Malformed request body (for example, invalid UUID) |
