# FinSME: Multimodal AI Agent for Financial Intelligence 🚀

![Python](https://img.shields.io/badge/Python-3.9-blue?logo=python)  
![FastAPI](https://img.shields.io/badge/FastAPI-High%20Performance-green?logo=fastapi)  
![Gemini 1.5](https://img.shields.io/badge/LLM-Gemini%201.5%20Flash-orange?logo=google)  
![Docker](https://img.shields.io/badge/DevOps-Docker%20Compose-blue?logo=docker)  
![WhatsApp](https://img.shields.io/badge/Interface-WhatsApp%20Bot-25D366?logo=whatsapp)

> **An autonomous financial assistant that converts unstructured data (voice notes, receipt images, chat) into structured financial analytics using Google Gemini 1.5 Flash.**

---

## 📋 Executive Summary

Small and Medium Enterprises (SMEs) often struggle with financial literacy and data entry. **FinSME** eliminates the friction of traditional accounting apps by integrating directly into WhatsApp.

It functions as an **AI Agent** that:
1.  **Reasons** about user intent using conversation history.
2.  **Extracts Entities** from unstructured inputs (images of receipts, voice recordings).
3.  **Analyzes** financial health on-demand.

This project demonstrates the implementation of a **Multimodal RAG-like pipeline** and **Agentic Workflow** using modern Microservices architecture.

---

## 🧠 Key AI & Engineering Features

### 1. Multimodal Data Extraction (OCR & ASR Replacement)
Instead of using traditional OCR or STT models, this system leverages **Gemini 1.5 Flash's native multimodal capabilities**.
* **Voice-to-JSON:** Transcribes informal voice notes (e.g., *"Jual 5 nasi goreng"*) and extracts structured transaction data (Amount, Category, Description) in a single pass.
* **Image Understanding:** Analyzes photos of invoices/receipts to extract totals and line items without template matching.

### 2. Context-Aware Intent Classification
The system utilizes a sliding window memory buffer (`MAX_HISTORY`) to maintain context.
* The LLM analyzes the `history` + `current_message` to classify intents (e.g., `konfirmasi_transaksi`, `curhat`, `request_analisa`).
* It handles ambiguity by generating clarifying questions back to the user.

### 3. Microservices Architecture
Built for scalability and separation of concerns:
* **Backend:** Python/FastAPI handles the heavy AI logic and state management.
* **Frontend/Interface:** Node.js service using `whatsapp-web.js` acts as the bridge between the user and the AI.
* **Database:** Google Sheets API (acting as a lightweight MVP database) for real-time CRUD operations.

---

## 🔧 System Architecture

```mermaid
graph LR
    User[User (WhatsApp)] -->|Image/Voice/Text| WA[Node.js WhatsApp Service]
    WA -->|Raw Data| API[FastAPI Backend]
    API -->|Prompt + Context| LLM((Google Gemini 1.5))
    LLM -->|Structured JSON| API
    API -->|Read/Write| DB[(Google Sheets)]
    API -->|Natural Language Response| WA
    WA -->|Reply| User
```

| Tech Stack      | Component               | Technology                | Description                        |
|-----------------|-------------------------|---------------------------|------------------------------------|
| **LLM Core**    | Google Gemini 1.5 Flash | Multimodal reasoning & JSON extraction |
| **Backend**     | Python, FastAPI         | Asynchronous API handling |
| **Interface**   | Node.js, whatsapp-web.js| WhatsApp protocol wrapper |
| **Data Storage**| Google Sheets API       | Cloud-based structured storage |
| **Containerization** | Docker & Docker Compose | Orchestration of services |

---

## 💻 How to Run

### Prerequisites
- Docker & Docker Compose installed.
- Google Gemini API Key.
- Google Cloud Service Account (JSON) with Sheets API access.

### Installation Steps

1. **Clone the Repository**
```bash
git clone https://github.com/yourname/FinSME-Multimodal-AI-Agent.git
cd FinSME-Multimodal-AI-Agent
```

2. **Environment Setup**
- Create a `.env` file in the root directory:
```env
GEMINI_API_KEY=your_api_key_here
```
- Place your Google Cloud credentials in `backend/credentials.json`.

3. **Run with Docker**
```bash
docker-compose up --build
```

4. **Connect WhatsApp**
- Scan the QR Code generated in the terminal using your WhatsApp mobile app.

---

## 🔍 Code Highlight: Unstructured Audio Processing

The core logic that allows users to dictate transactions is handled in `process_voice`. The prompt instructs the LLM to perform transcription and entity extraction simultaneously.

```python
# snippet from backend/main.py
prompt = f"""
    1. Transkripsikan audio ini ke dalam teks Bahasa Indonesia.
    2. Berdasarkan teks... ekstrak informasi transaksinya ke dalam format JSON.
    Format JSON: {{"tipe": "...", "kategori": "...", "jumlah": 0}}
"""
response = model.generate_content([prompt, audio_file])
```

---

## 🚀 Future Roadmap
- **Vector Database (RAG):** Implement Pinecone/ChromaDB to allow the bot to answer questions based on long-term historical financial data.
- **Visual Analytics:** Generate and send charts (Matplotlib) directly to the WhatsApp chat.
- **Secure Auth:** Replace Google Sheets with PostgreSQL/Supabase for enterprise-grade security.

---