import os
import json
import gspread
import google.generativeai as genai
from datetime import datetime
from fastapi import FastAPI, HTTPException, Body, UploadFile, File, Form
from pydantic import BaseModel
from typing import List, Dict, Any

# --- Konfigurasi Awal ---
from dotenv import load_dotenv
load_dotenv()

genai.configure(api_key=os.environ["GEMINI_API_KEY"])
model = genai.GenerativeModel('gemini-2.5-flash-lite-preview-06-17')

try:
    gc = gspread.service_account(filename='credentials.json')
    # Ganti 'Asisten Keuangan UMKM' dengan nama Google Sheet Anda jika berbeda
    sh = gc.open("Asisten Keuangan UMKM").sheet1
except Exception as e:
    print(f"KRITIS: Gagal terhubung ke Google Sheet. Error: {e}")
    sh = None

app = FastAPI()

# --- Model Data Pydantic ---
class ConversationData(BaseModel):
    history: List[Dict[str, Any]]
    chat_id: str

class TransactionData(BaseModel):
    transaction_text: str

# --- Fungsi Helper ---
def save_to_sheet(data: dict):
    if not sh:
        print("ERROR: Koneksi Sheet tidak tersedia, data tidak dapat disimpan.")
        return False
    try:
        tanggal = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        row = [
            tanggal, data.get('tipe', 'Tidak Diketahui'), data.get('kategori', 'Lain-lain'),
            data.get('deskripsi', ''), data.get('jumlah', 0)
        ]
        sh.append_row(row)
        print(f"INFO: Data berhasil disimpan ke Sheet: {row}")
        return True
    except Exception as e:
        print(f"ERROR: Gagal menyimpan ke Sheet: {e}")
        return False

def parse_gemini_response(response_text: str) -> dict:
    try:
        clean_text = response_text.strip().replace('```json', '').replace('```', '').strip()
        return json.loads(clean_text)
    except json.JSONDecodeError:
        print(f"ERROR: Gagal mem-parsing JSON dari Gemini: {response_text}")
        return None

# --- API Endpoints ---
@app.get("/")
def read_root():
    return {"status": "Backend Asisten Keuangan UMKM Aktif v3.2 (MIME Type Fix)"}

@app.post("/classify-intent-with-memory")
async def classify_intent_with_memory(data: ConversationData):
    prompt = f"""
        Anda adalah AI asisten keuangan UMKM yang cerdas, empatik, dan berhati-hati.
        Analisa RIWAYAT PERCAKAPAN untuk memahami MAKSUD dari PESAN TERBARU.

        Riwayat Percakapan:
        {json.dumps(data.history, indent=2)}

        Pilihan Maksud (Intent):
        1. "konfirmasi_transaksi": Jika PESAN TERBARU pengguna jelas ingin mencatat transaksi.
        2. "konfirmasi_analisa": Jika PESAN TERBARU pengguna jelas meminta laporan/analisa keuangan.
        3. "jalankan_aksi": Jika PESAN TERBARU adalah jawaban konfirmasi ('ya'/'betul'/'ok'/'gas') atas pertanyaan Anda sebelumnya.
        4. "curhat": Jika pengguna tampak berkeluh kesah tentang bisnis/keuangan, atau mengungkapkan emosi.
        5. "sapaan_menu": Jika pengguna hanya menyapa, bertanya hal umum, atau pesannya tidak jelas.

        Aturan Penting:
        - Jika intent 'konfirmasi_transaksi' atau 'konfirmasi_analisa', BUATLAH pertanyaan konfirmasi yang singkat dan jelas.
        - Jika intent 'curhat', BUATLAH respons yang empatik, suportif, dan singkat.
        - Jika intent 'jalankan_aksi', tentukan aksi ('input_transaksi' atau 'request_analisa') berdasarkan konteks sebelumnya.

        Output HARUS dalam format JSON berikut tanpa markdown:
        {{
            "intent": "nama_intent_dipilih",
            "response_text": "Teks balasan untuk pengguna (pertanyaan konfirmasi, respons empati, atau pesan menu).",
            "action_to_run": "input_transaksi / request_analisa / null",
            "transaction_data": "Teks asli pesan jika terkait transaksi, jika tidak maka null"
        }}
        
        Sekarang, analisa percakapan di atas dan hasilkan JSON untuk pesan terbaru.
    """
    try:
        response = model.generate_content(prompt)
        parsed_data = parse_gemini_response(response.text)
        return parsed_data or {"intent": "sapaan_menu", "response_text": "Maaf, saya agak bingung.", "action_to_run": None, "transaction_data": None}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error di Gemini: {e}")

@app.post("/process-transaction-text-final")
async def process_transaction_text_final(data: TransactionData):
    prompt = f"""
        Ekstrak informasi transaksi dari teks ini: "{data.transaction_text}".
        Outputkan HANYA JSON: {{"tipe": "Masuk/Keluar", "kategori": "...", "deskripsi": "...", "jumlah": 0}}
    """
    try:
        response = model.generate_content(prompt)
        parsed_data = parse_gemini_response(response.text)
        if parsed_data and save_to_sheet(parsed_data):
            desc = parsed_data.get('deskripsi', 'Transaksi')
            amount = parsed_data.get('jumlah', 0)
            return {"status": "success", "message": f"✅ Berhasil! Transaksi '{desc}' sejumlah {amount:,} sudah masuk catatan."}
        else:
            raise HTTPException(status_code=400, detail="Gagal memproses teks transaksi.")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error saat memproses transaksi final: {e}")

# @app.post("/process-image")
# async def process_image(file: UploadFile = File(...), mime_type: str = Form(...)):
#     temp_file_path = f"/tmp/{file.filename}"
#     with open(temp_file_path, "wb") as buffer:
#         buffer.write(await file.read())

#     try:
#         print(f"Memproses gambar: {temp_file_path} dengan MIME type: {mime_type}")
#         uploaded_file = genai.upload_file(path=temp_file_path, mime_type=mime_type)
#         prompt = """
#             Analisa gambar invoice ini dan ekstrak informasinya ke dalam format JSON.
#             Format: {{"tipe": "Masuk/Keluar", "kategori": "...", "deskripsi": "...", "jumlah": 0}}
#             Hanya berikan output JSON saja tanpa markdown.
#         """
#         response = model.generate_content([prompt, uploaded_file])
        
#         os.remove(temp_file_path)
#         genai.delete_file(uploaded_file.name)

#         parsed_data = parse_gemini_response(response.text)
#         if parsed_data and save_to_sheet(parsed_data):
#             desc = parsed_data.get('deskripsi', 'Transaksi dari gambar')
#             amount = parsed_data.get('jumlah', 0)
#             return {"status": "success", "message": f"✅ Oke, transaksi dari gambar '{desc}' sejumlah {amount:,} berhasil dicatat."}
#         else:
#             raise HTTPException(status_code=400, detail="Gagal memproses data dari gambar.")
#     except Exception as e:
#         if os.path.exists(temp_file_path):
#             os.remove(temp_file_path)
#         raise HTTPException(status_code=500, detail=f"Error saat proses gambar: {str(e)}")


# --- ENDPOINT YANG HILANG & DITAMBAHKAN KEMBALI ---
@app.post("/process-image")
async def process_image(file: UploadFile = File(...)):
    """Memproses transaksi dari input gambar (invoice)."""
    # Menyimpan file sementara di dalam container
    temp_file_path = f"/tmp/{file.filename}"
    with open(temp_file_path, "wb") as buffer:
        buffer.write(await file.read())

    try:
        print(f"Memproses file gambar: {temp_file_path}")
        uploaded_file = genai.upload_file(path=temp_file_path)
        prompt = """
            Analisa gambar invoice ini. Ekstrak informasi berikut dan berikan dalam format JSON.
            1. Tipe transaksi (Masuk/Keluar?).
            2. Kategori yang paling relevan (contoh: Pembelian Stok, Makanan, Transportasi, Penjualan).
            3. Deskripsi singkat dari item utama.
            4. Jumlah total transaksi dalam angka.
            Jangan ada formatting atau markdown (seperti ```json).
            Hanya berikan output JSON. Format: {{"tipe": "", "kategori": "", "deskripsi": "", "jumlah": 0}}
        """
        response = model.generate_content([prompt, uploaded_file])
        
        # Selalu bersihkan file setelah digunakan
        genai.delete_file(uploaded_file.name)
        os.remove(temp_file_path)

        parsed_data = parse_gemini_response(response.text)
        if parsed_data and save_to_sheet(parsed_data):
            desc = parsed_data.get('deskripsi', 'Transaksi dari gambar')
            amount = parsed_data.get('jumlah', 0)
            return {"status": "success", "message": f"✅ Oke, transaksi dari gambar '{desc}' sejumlah {amount:,} berhasil dicatat."}
        else:
            raise HTTPException(status_code=400, detail="Gagal memproses atau menyimpan data dari gambar.")

    except Exception as e:
        # Pastikan file sementara dihapus bahkan jika terjadi error
        if os.path.exists(temp_file_path):
            os.remove(temp_file_path)
        print(f"Error saat memproses gambar: {e}")
        raise HTTPException(status_code=500, detail=f"Terjadi error pada server saat proses gambar: {str(e)}")


@app.post("/process-voice")
async def process_voice(file: UploadFile = File(...), mime_type: str = Form(...)):
    temp_file_path = f"/tmp/{file.filename}"
    with open(temp_file_path, "wb") as buffer:
        buffer.write(await file.read())

    try:
        print(f"Memproses audio: {temp_file_path} dengan MIME type: {mime_type}")
        audio_file = genai.upload_file(path=temp_file_path, mime_type=mime_type)
        prompt = f"""
            Tugas Anda adalah memproses file audio ini. Lakukan 2 hal:
            1. Transkripsikan audio ini ke dalam teks Bahasa Indonesia.
            2. Berdasarkan teks transkripsi tersebut, ekstrak informasi transaksinya ke dalam format JSON.
            Jika audio tidak jelas atau bukan transaksi, kembalikan JSON dengan "tipe" bernilai null.
            Format JSON: {{"tipe": "Masuk/Keluar/null", "kategori": "...", "deskripsi": "...", "jumlah": 0}}
            Hanya berikan output JSON saja tanpa markdown.
        """
        response = model.generate_content([prompt, audio_file])
        os.remove(temp_file_path)
        genai.delete_file(audio_file.name)
        
        parsed_data = parse_gemini_response(response.text)
        if parsed_data and parsed_data.get("tipe"):
            if save_to_sheet(parsed_data):
                desc = parsed_data.get('deskripsi', 'Transaksi dari suara')
                amount = parsed_data.get('jumlah', 0)
                return {"status": "success", "message": f"✅ Oke, transaksi dari suara '{desc}' sejumlah {amount:,} berhasil dicatat."}
            else:
                raise HTTPException(status_code=500, detail="Gagal menyimpan data dari suara ke sheet.")
        else:
            return {"status": "failed", "message": "Maaf, saya kurang jelas menangkap audionya atau sepertinya itu bukan transaksi. Bisa coba lagi?"}
    except Exception as e:
        if os.path.exists(temp_file_path):
            os.remove(temp_file_path)
        raise HTTPException(status_code=500, detail=f"Error saat proses suara: {str(e)}")


@app.get("/analyze-finance")
async def analyze_finance():
    if not sh:
        return {"analysis_result": "Maaf, saya tidak bisa terhubung ke database Google Sheet saat ini."}
    try:
        records = sh.get_all_records()
        if not records:
            return {"analysis_result": "Belum ada data transaksi untuk dianalisa. Yuk, mulai catat transaksi dulu!"}

        data_string = "\n".join([f"- {r['Tanggal']}, {r['Tipe']}, {r['Kategori']}, {r['Deskripsi']}, {r['Jumlah']}" for r in records])
        
        # --- PROMPT YANG DIPERBARUI ---
        prompt = f"""
            Anda adalah analis keuangan UMKM yang membuat laporan untuk ditampilkan di WhatsApp.
            
            Gunakan HANYA format yang didukung WhatsApp untuk membuat teks mudah dibaca:
            - Gunakan *teks tebal* untuk judul atau penekanan (contoh: *Ringkasan Utama*).
            - Gunakan ```angka atau kode``` untuk angka nominal uang agar terlihat jelas.
            - Gunakan tanda hubung (-) untuk membuat daftar (bullet points).
            - Gunakan garis baru (enter) untuk membuat spasi antar bagian agar tidak terlalu padat.
            - JANGAN gunakan heading markdown (##), garis horizontal (---), atau tabel.

            Data Arus Kas:
            {data_string}

            Sekarang, buatkan analisa keuangan berdasarkan data di atas dengan struktur berikut:

            Halo Bos! Ini analisa keuangan singkatnya ya:

            *Ringkasan Utama*
            - Total Pemasukan: ```[hitung total pemasukan]```
            - Total Pengeluaran: ```[hitung total pengeluaran]```
            - Untung/Rugi Bersih: ```[hitung laba/rugi bersih]```

            *Pengeluaran Terbesar*
            - [Sebutkan 3 kategori pengeluaran terbesar dalam bentuk daftar]

            *Saran Praktis & Friendly*
            - [Berikan 2-3 saran konkret, santai, dan memotivasi dalam bentuk daftar]
        """
        response = model.generate_content(prompt)
        # Kita tidak perlu mengubah apapun pada output Gemini, karena sudah diformat untuk WA
        return {"analysis_result": response.text}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Gagal menganalisa data: {str(e)}")
