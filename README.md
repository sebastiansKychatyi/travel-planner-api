# Travel Planner API

A RESTful API for organizing travel projects around artworks from the [Art Institute of Chicago](https://www.artic.edu/). Each project can hold up to 10 places. Every place is validated against the live Chicago API before being saved to the database.



## Tech Stack

| Layer | Technology |
|---|---|
| Framework | FastAPI |
| ORM | SQLAlchemy |
| Database | SQLite |
| Validation | Pydantic v2 |
| HTTP client | httpx (async) |
| Runtime | Python 3.11 · Uvicorn |
| Container | Docker · docker-compose |


## Quick Start

```bash
# Start Docker 
docker-compose up --build
```

 URL 
 API root  http://localhost:8080 
Swagger UI | http://localhost:8080/docs 
ReDoc | http://localhost:8080/redoc 

```bash
# Stop and remove containers
docker-compose down
```

> The SQLite database (`travel_planner.db`) is created automatically on first launch via `Base.metadata.create_all`. No migrations needed.

---

## Project Structure

```
travel-planner-api/
├── app/
│   ├── main.py        # FastAPI app, routes, startup hook
│   ├── crud.py        # Database operations and business logic
│   ├── services.py    # Art Institute of Chicago API client
│   ├── models.py      # SQLAlchemy ORM models
│   ├── schemas.py     # Pydantic request/response schemas
│   └── database.py    # Engine, session factory, Base
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── .dockerignore
└── .gitignore
```


## Key Features & Business Logic

### External ID validation
Every `external_id` is verified against `https://api.artic.edu/api/v1/artworks/{id}` before the place is saved. Non-existent or non-numeric IDs are rejected with `400 Bad Request`.

### 10-place limit
Enforced at two layers:
- **Pydantic**: `ProjectCreate.places` validator rejects arrays longer than 10 at request parsing time.
- **CRUD**: `add_place_to_project` checks the current count before inserting.

### Duplicate guard
The same `external_id` cannot be added to the same project twice. Enforced in application logic and backed by a `UNIQUE` database constraint on `(project_id, external_id)`.

### Delete guard
A project cannot be deleted if any of its places has `is_visited: true`. Returns `400 Bad Request`.

### Completion status
The `is_complete` field is computed automatically in the response schema: `true` when the project has at least one place and all places are visited.

---

## API Endpoints

| Method | Path | Description |
|---|---|---|
| `POST` | `/projects/` | Create a project (optionally with places) |
| `GET` | `/projects/` | List all projects |
| `GET` | `/projects/{id}` | Get a project with all its places |
| `PATCH` | `/projects/{id}` | Update name, description, or start date |
| `DELETE` | `/projects/{id}` | Delete a project (no visited places allowed) |
| `POST` | `/projects/{id}/places/` | Add a validated place to a project |
| `PATCH` | `/places/{id}` | Update notes or mark as visited |

---

## Manual Testing Guide

Open **http://localhost:8080/docs** and run the steps below in order.
Replace `{project_id}` and `{place_id}` with the `id` values returned by each call.

---

### 1. Create a project

**`POST /projects/`**
```json
{
  "name": "Chicago Art Tour",
  "description": "My favourite paintings",
  "start_date": "2025-06-01"
}
```
Expected: **`201`** — project created. Save the returned `id` as `{project_id}`.

---

### 2. Add a valid artwork — Nighthawks (ID 129481)

**`POST /projects/{project_id}/places/`**
```json
{
  "external_id": "129481",
  "notes": "Edward Hopper, 1942"
}
```
Expected: **`201`** — Chicago API confirms the artwork exists, place saved. Save the returned `id` as `{place_id}`.

---

### 3. Add a second valid artwork

**`POST /projects/{project_id}/places/`**
```json
{
  "external_id": "27992",
  "notes": "Georges Seurat, 1886"
}
```
Expected: **`201`**.

---

### 4. Verify project state

**`GET /projects/{project_id}`**

Expected: **`200`** — response contains 2 places, `"is_complete": false`.

---

### 5. Reject a non-existent artwork ID

**`POST /projects/{project_id}/places/`**
```json
{
  "external_id": "99999999"
}
```
Expected: **`400`**
```json
{ "detail": "Artwork '99999999' not found in the Chicago API." }
```

---

### 6. Reject a non-numeric ID

**`POST /projects/{project_id}/places/`**
```json
{
  "external_id": "abc"
}
```
Expected: **`400`**
```json
{ "detail": "external_id must be a numeric artwork ID, got 'abc'." }
```

---

### 7. Reject a duplicate

**`POST /projects/{project_id}/places/`**
```json
{
  "external_id": "129481"
}
```
Expected: **`400`**
```json
{ "detail": "Place '129481' is already in this project." }
```

---

### 8. Mark a place as visited

**`PATCH /places/{place_id}`**
```json
{
  "is_visited": true
}
```
Expected: **`200`** — `"is_visited": true` in response.

---

### 9. Verify delete guard

**`DELETE /projects/{project_id}`**

Expected: **`400`**
```json
{ "detail": "Cannot delete a project that has visited places." }
```

---

### 10. Verify completion status

Mark every place in the project as visited via `PATCH /places/{id}`, then:

**`GET /projects/{project_id}`**

Expected: **`200`** — `"is_complete": true`.

---

### 11. Verify the 10-place limit

Add 8 more valid artworks to reach 10 total (suggested IDs: `16487`, `20684`, `14620`, `109330`, `151424`, `59426`, `80607`, `111628`), then:

**`POST /projects/{project_id}/places/`**
```json
{
  "external_id": "28560"
}
```
Expected: **`400`**
```json
{ "detail": "A project cannot have more than 10 places." }
```


