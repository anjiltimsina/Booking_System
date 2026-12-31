# Booking System

A FastAPI backend with two APIs:

1. **Document upload** - takes a PDF or TXT file, splits it into chunks and stores the embeddings in Qdrant.
2. **Chat** - answers questions from the uploaded documents, remembers the conversation, and books interviews.

I wrote the RAG flow directly instead of using a framework chain, so every step can be read in [`app/services/rag.py`](app/services/rag.py).

## Tech used

| Purpose | Tool |
|---|---|
| API | FastAPI |
| Vector database | Qdrant |
| Embeddings | `BAAI/bge-small-en-v1.5` through FastEmbed (runs locally on CPU) |
| Documents and bookings | PostgreSQL with async SQLAlchemy |
| Chat memory | Redis |
| LLM | `gpt-oss-120b` on Cerebras |

## Running it

You need Python 3.12 or newer, Docker, and an API key from [Cerebras](https://cloud.cerebras.ai).

**1. Clone and create a virtual environment**

```bash
git clone https://github.com/anjiltimsina/Booking_System.git
cd Booking_System
python -m venv .venv
```

Activate it with `.venv\Scripts\activate` on Windows, or `source .venv/bin/activate` on Mac and Linux.

**2. Install the packages**

```bash
pip install -e ".[dev]"
```

**3. Add your settings**

Copy `.env.example` to a new file called `.env` and put your key in `LLM_API_KEY`. The other values work as they are.

**4. Start the databases, then the API**

```bash
docker compose up -d
uvicorn app.main:app
```

Run both from the project root, because `.env` is read from the current folder. The first start takes a little longer since it downloads the embedding model (about 70 MB). The database tables and the Qdrant collection are created automatically.

Open http://localhost:8000/docs to try both APIs from the browser.

## Using the APIs

There is a small test document in `examples/`. It describes a made-up company.

### Upload a document

`POST /api/v1/documents`

| Field | Value |
|---|---|
| `file` | A `.pdf` or `.txt` file, up to 10 MB |
| `chunking_strategy` | `fixed` or `sentence` |

```bash
curl -F "file=@examples/everest_cloud.txt" -F "chunking_strategy=sentence" http://localhost:8000/api/v1/documents
```

In Windows PowerShell, use `curl.exe` instead of `curl`.

```json
{
  "id": "19c675da-1b8c-4882-81bb-aa909c1db91e",
  "filename": "everest_cloud.txt",
  "chunking_strategy": "sentence",
  "chunk_count": 1,
  "status": "completed",
  "created_at": "2026-12-30T18:19:57.980638Z"
}
```

### Chat

`POST /api/v1/chat`

`session_id` can be any text. Use the same one to continue a conversation and a new one to start fresh.

```json
{
  "session_id": "demo",
  "message": "What does the Pro plan cost?"
}
```

```json
{
  "answer": "The Pro plan costs $25 per month.",
  "sources": [
    { "filename": "everest_cloud.txt", "chunk_index": 0, "score": 0.6724123 }
  ],
  "booking": null
}
```

A follow-up such as "And the Basic one?" works in the same session.

### Book an interview

Booking happens in the same chat. The details can come in one message or over several.

```
User: I want to book an interview
Bot:  To book the interview, I still need: your full name, a valid email address,
      the interview date, the interview time.
User: I am Ram, ram@gmail.com, tomorrow at 3pm
Bot:  Your interview is booked, Ram: Friday, 01 January 2027 at 15:00.
```

When a booking is saved, the response also has a `booking` object with its ID. To see everything in the table:

```bash
docker compose exec postgres psql -U rag_user -d rag_db -c "SELECT name, email, booking_date, booking_time FROM bookings;"
```

## How it works

### Upload

```
file -> extract text -> split into chunks -> create embeddings -> Qdrant
```

A row is saved in PostgreSQL before the embeddings are created, with the status `processing`. It changes to `completed` at the end, or `failed` if something goes wrong. Uploading the same file again retries it.

### Chat

```
message + history from Redis
        |
        v
LLM decides: question, booking or small talk
        |
        |-- question:   search Qdrant -> LLM answers from the chunks found
        |-- booking:    collect details -> validate -> save in PostgreSQL
        |-- small talk: short reply
        v
save the message and reply in Redis
```

For a question, the first LLM call also rewrites the message so it makes sense by itself. "And the Basic one?" becomes something like "price of Basic plan", and that is what gets searched.

## Chunking strategies

**`fixed`** cuts the text every 800 characters, with 150 characters repeated between neighbours. It works on any text, including tables and text without punctuation, but it can cut a sentence in half.

**`sentence`** adds whole sentences until the next one would go over 800 characters. It suits normal writing better. It uses a simple rule for sentence endings, so it can split after something like "Dr.".

## Why I did it this way

**The LLM does not save bookings.** It only pulls the name, email, date and time out of the message. Normal Python code checks that the email is valid and the time is in the future, and asks again for anything missing. Until it is complete, the booking is kept as a draft in Redis.

**Weak search results are dropped.** Qdrant always returns the nearest chunks, even when they are unrelated. I tried it with two unrelated documents: the right chunk scored about 0.66, and chunks from the wrong document scored up to 0.55. I set the minimum to 0.55. If nothing passes, the bot says it could not find the answer and the second LLM call is skipped.

**The same file is not stored twice.** Files are compared by a hash of their content, so renaming one makes no difference. Uploading it again with the other chunking strategy replaces the old chunks. Otherwise the same text would show up twice in the search.

**Redis for chats, PostgreSQL for bookings.** Chat history is temporary: the last 10 messages are kept, and they expire after 24 hours. Bookings need to stay.

**The LLM provider can be changed in `.env`.** Any service with an OpenAI-compatible API should work if it supports strict JSON schemas.

## Project structure

```
app/
  api/          routes, they only deal with requests and responses
  schemas/      shape of the API input and output
  db/           database tables and sessions
  services/     the actual work
    extraction.py     PDF/TXT to text
    chunking.py       the two chunking strategies
    embeddings.py     text to vectors
    vector_store.py   everything that talks to Qdrant
    ingestion.py      the upload flow
    memory.py         chat history and booking drafts in Redis
    llm.py            prompts and LLM calls
    booking.py        validates and saves bookings
    rag.py            the chat flow
  config.py     settings from .env
  main.py       starts the app and its connections
tests/
```

## Tests

```bash
pytest
ruff check .
mypy app
```

The tests cover chunking, booking validation and the vector store. They do not need Docker or an API key.

## Known limits

- Scanned PDFs are rejected, because there is no OCR.
- The embedding model is for English, so other languages will not search well.
- Two people can book the same time. The task did not mention limited slots.
- All booking times are treated as Nepal time.
- The APIs have no login, and anyone who knows a `session_id` can continue that chat.
- Tables are created at startup. A real deployment should use migrations such as Alembic.

## If something does not start

| Problem | Likely reason |
|---|---|
| `Field required` errors | `.env` is missing, or the command was not run from the project root |
| `password authentication failed` | The password was changed after the first start. `docker compose down -v` resets it, but deletes all stored data |
| Port 5432 already in use | PostgreSQL is already running on your computer |
| Chat returns 502 | The LLM call failed. Check the key, the model name and your rate limit |