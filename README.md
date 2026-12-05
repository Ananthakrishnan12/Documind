# DocuMind AI – Intelligent Invoice Processing System

An AI-powered document processing application designed to automate invoice data extraction, validation, and storage using Python, FastAPI, OCR, and Large Language Models (LLMs).

DocuMind AI extracts structured information from PDF and image-based invoices, validates the extracted data, and provides REST APIs to manage invoice records.

## Overview

Traditional invoice processing involves manually reading documents and entering information into databases. DocuMind AI simplifies this process by combining Optical Character Recognition (OCR), Generative AI, and backend automation.

The system processes invoices, extracts important fields, validates the information, and stores the results for further retrieval.

## Key Features

- **Invoice Upload:** Upload PDF and image-based invoices.
- **OCR Processing:** Extract text from digital and scanned documents.
- **AI-Powered Extraction:** Use OpenAI LLMs to identify structured invoice information.
- **LangGraph Workflow:** Organize document extraction and validation workflows.
- **Data Validation:** Validate required fields and financial calculations using Pydantic.
- **MongoDB Integration:** Store processed invoice information.
- **Redis Integration:** Cache results and track document processing status.
- **Background Processing:** Use Celery and Redis to queue invoice-processing tasks.
- **REST APIs:** Upload, process, retrieve, and manage invoice records.

## Technology Stack

| Category | Technologies |
|---|---|
| Programming Language | Python |
| Backend Framework | FastAPI |
| AI / LLM | OpenAI API |
| AI Workflow | LangGraph |
| OCR | PyMuPDF, Tesseract OCR |
| Data Validation | Pydantic |
| Database | MongoDB |
| Caching | Redis |
| Background Tasks | Celery |
| API Testing | Postman |
| Version Control | Git, GitHub |

## System Architecture

```text
                 Client / Postman
                        |
                        v
                 FastAPI Backend
                        |
                        v
                 Invoice Upload
                        |
                        v
                  OCR Processing
                PyMuPDF / Tesseract
                        |
                        v
                Extracted Text
                        |
                        v
              LangGraph AI Workflow
                        |
                        v
                OpenAI LLM Extraction
                        |
                        v
              Pydantic Data Validation
                        |
                 +------+------+
                 |             |
                 v             v
              MongoDB        Redis
           Invoice Data   Cache / Status
```

For background processing, Celery workers consume queued invoice-processing tasks through Redis.

## Invoice Information Extracted

DocuMind AI is designed to identify structured invoice fields, including:

- Invoice Number
- Vendor Name
- Customer Name
- Invoice Date
- Due Date
- Currency
- Subtotal
- Tax Amount
- Total Amount
- Purchase Order Number
- Payment Terms
- Additional Notes

## Project Structure

```text
DocumindAI/
│
├── app/
│   ├── main.py
│   ├── config.py
│   ├── database.py
│   ├── schemas.py
│   ├── redis_service.py
│   ├── celery_app.py
│   │
│   ├── services/
│   │   ├── ocr_service.py
│   │   ├── agent_workflow.py
│   │   └── document_service.py
│   │
│   └── tasks/
│       └── invoice_tasks.py
│
├── frontend/
│
├── uploads/
│
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

*Adjust the structure above to match the actual files in your repository.*

## Installation and Setup

### 1. Clone the Repository

```bash
git clone https://github.com/Ananthakrishnan12/Documind.git

cd Documind
```

### 2. Create a Virtual Environment

```bash
python -m venv documind
```

Activate it on Windows:

```bash
documind\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create a `.env` file in the project root.

```env
OPENAI_API_KEY=your_openai_api_key

MONGODB_URI=your_mongodb_connection_string
MONGODB_DATABASE=documind_ai

REDIS_URL=redis://localhost:6379/0
```

Never commit your actual `.env` file or API credentials to GitHub.

### 5. Start Redis

Make sure Docker Desktop is running, then execute:

```bash
docker run -d --name documind-redis -p 6379:6379 redis:7
```

Verify Redis:

```bash
docker exec -it documind-redis redis-cli ping
```

Expected output:

```text
PONG
```

### 6. Start FastAPI

```bash
uvicorn app.main:app --reload --port 8000
```

Application URL:

```text
http://127.0.0.1:8000
```

FastAPI Swagger documentation:

```text
http://127.0.0.1:8000/docs
```

### 7. Start Celery Worker

Open another terminal, activate the virtual environment, and run:

```bash
celery -A app.celery_app worker --pool=threads -c 4 --loglevel=info
```

This starts a Celery worker with four concurrent threads, provided your Celery configuration supports this setup.

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Check application health |
| POST | `/api/documents/process` | Upload and process an invoice |
| GET | `/api/documents` | Retrieve invoice records |
| GET | `/api/documents/{document_id}` | Retrieve invoice details |
| GET | `/api/documents/{document_id}/status` | Check processing status |
| GET | `/api/documents/{document_id}/source` | Retrieve original uploaded document |
| POST | `/api/documents/batch-process` | Submit multiple invoices for processing, if enabled |

Refer to the FastAPI Swagger documentation for the exact request parameters and response formats supported by your implementation.

## Background Processing and Concurrency

DocuMind AI can use Celery and Redis to manage invoice-processing tasks asynchronously.

Example configuration:

- Maximum batch size: 50 invoices.
- Worker concurrency: 4 threads.
- Redis: Task broker and processing status/cache.
- MongoDB: Persistent invoice storage.

These are configurable targets, not a guarantee of throughput. Actual performance depends on OCR processing time, OpenAI API quotas, system resources, and database performance.

## Future Enhancements

- Multi-document processing support.
- Batch invoice processing and optimized worker scaling.
- Advanced invoice validation.
- Duplicate invoice detection.
- Document classification.
- Processing analytics dashboard.
- Improved error handling and retry mechanisms.
- Production deployment and monitoring.

## Developer

**Anantha Krishnan M**

AI/ML Engineer | Python Developer | Generative AI

- **Email:** ananthmle@gmail.com
- **LinkedIn:** https://www.linkedin.com/in/ananthakrishnan336/
- **GitHub:** https://github.com/Ananthakrishnan12
- **Location:** Chennai, Tamil Nadu, India

---

*DocuMind AI – Transforming invoice processing through Intelligent Automation and Generative AI.*
