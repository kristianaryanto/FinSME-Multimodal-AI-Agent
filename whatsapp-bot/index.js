const { Client, LocalAuth } = require('whatsapp-web.js');
const qrcode = require('qrcode-terminal');
const axios = require('axios');
const FormData = require('form-data');

// --- Konfigurasi ---
const BACKEND_URL = 'http://backend:8811';
const MAX_HISTORY = 6;

// --- Inisialisasi State & Client ---
const userConversations = {};
console.log('Inisialisasi WhatsApp Client v3.2 (MIME Type Fix)...');

const client = new Client({
    authStrategy: new LocalAuth(),
    puppeteer: { headless: true, args: ['--no-sandbox', '--disable-setuid-sandbox'] }
});

client.on('qr', (qr) => {
    console.log('--- SILAKAN SCAN QR CODE INI DENGAN WHATSAPP ANDA ---');
    qrcode.generate(qr, { small: true });
});

client.on('ready', () => {
    console.log('✅ WhatsApp Client v3.2 siap digunakan!');
});

// --- Fungsi Helper ---
const updateUserHistory = (chatId, role, message) => {
    if (!userConversations[chatId]) {
        userConversations[chatId] = { history: [], pending_action: null, transaction_data: null };
    }
    const conv = userConversations[chatId];
    conv.history.push({ role, parts: [message] });
    if (conv.history.length > MAX_HISTORY) {
        conv.history.shift();
    }
};

// --- Handler Pesan Utama ---
client.on('message', async (message) => {
    const chat = await message.getChat();
    const userMessage = message.body;
    const chatId = message.from;

    console.log(`Pesan dari ${chatId}: "${userMessage || 'Pesan Media'}"`);

    if (!userConversations[chatId]) {
        userConversations[chatId] = { history: [], pending_action: null, transaction_data: null };
    }

    // Alur 1: Prioritas utama untuk pesan media (gambar atau suara)
    if (message.hasMedia) {
        const media = await message.downloadMedia();
        let endpoint = '';
        let mediaType = '';
        
        if (media && media.mimetype) {
             if (media.mimetype.startsWith('image/')) {
                endpoint = '/process-image';
                mediaType = 'gambar';
            } else if (media.mimetype.startsWith('audio/')) {
                endpoint = '/process-voice';
                mediaType = 'pesan suara';
            }
        }

        if (endpoint) {
            chat.sendMessage(`Okay, saya terima ${mediaType}-nya. Lagi diproses ya...`);
            try {
                const formData = new FormData();
                const buffer = Buffer.from(media.data, 'base64');
                const fileExtension = mediaType === 'gambar' ? '.jpg' : '.ogg';
                
                formData.append('file', buffer, { filename: chatId + fileExtension });
                formData.append('mime_type', media.mimetype);
                
                const response = await axios.post(BACKEND_URL + endpoint, formData, { headers: formData.getHeaders() });
                message.reply(response.data.message);

            } catch (error) {
                const errorDetail = error.response?.data?.detail || error.message;
                console.error(`Error proses ${mediaType}:`, errorDetail);
                message.reply(`❌ Waduh, gagal memproses ${mediaType} Anda. Sepertinya ada masalah di sistem. Silakan coba lagi nanti.`);
            }
            return;
        }
    }

    // Alur 2: Proses pesan teks
    updateUserHistory(chatId, 'user', userMessage);
    try {
        const intentResponse = await axios.post(`${BACKEND_URL}/classify-intent-with-memory`, {
            history: userConversations[chatId].history,
            chat_id: chatId
        });

        const { intent, response_text, action_to_run, transaction_data } = intentResponse.data;
        console.log(`[${chatId}] Intent: ${intent}, Action: ${action_to_run}`);

        if (response_text) {
            message.reply(response_text);
            updateUserHistory(chatId, 'model', response_text);
        }

        if (intent.startsWith('konfirmasi_')) {
            userConversations[chatId].pending_action = action_to_run;
            if(transaction_data) {
                userConversations[chatId].transaction_data = transaction_data;
            }
        }

        if (intent === 'jalankan_aksi') {
            const pendingAction = userConversations[chatId].pending_action;
            if (pendingAction === 'request_analisa') {
                const anlResponse = await axios.get(`${BACKEND_URL}/analyze-finance`);
                message.reply(anlResponse.data.analysis_result);
            } else if (pendingAction === 'input_transaksi') {
                const textToProcess = userConversations[chatId].transaction_data;
                if (textToProcess) {
                    const transResponse = await axios.post(`${BACKEND_URL}/process-transaction-text-final`, {
                        transaction_text: textToProcess
                    });
                    message.reply(transResponse.data.message);
                }
            }
            userConversations[chatId].pending_action = null;
            userConversations[chatId].transaction_data = null;
        }
    } catch (error) {
        console.error('Error proses teks:', error.response?.data || error.message);
        message.reply('Aduh, sistem saya lagi ada gangguan sedikit. Mohon coba lagi beberapa saat ya.');
    }
});

client.initialize();