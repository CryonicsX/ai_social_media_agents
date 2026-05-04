# 🧪 MCP Sistemi Test Rehberi

## 🚀 Hızlı Başlangıç Test Komutları

### 1️⃣ Backend'i Başlat

```bash
# Backend klasörüne git
cd /Users/cryonicx/Desktop/projects/aiagent/aiagent_mvp/backend

# Backend'i başlat
python3 main.py
```

### 2️⃣ API Test Komutları (Terminal)

#### 🔑 Önce Login Ol ve Token Al

```bash
# Login endpoint
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "test@example.com",
    "password": "your-password"
  }'

# Response'dan access_token'ı kopyala
# Örnek: "access_token": "eyJhbGciOiJIUzI1NiIs..."
```

#### 📝 Token'ı Değişkene Kaydet

```bash
# Token'ı bir değişkene kaydet (yukarıdan kopyala)
export TOKEN="eyJhbGciOiJIUzI1NiIs..."
```

---

## 🎯 MCP Test Senaryoları

### Test 1: Normal Mesaj (MCP Kullanmaz)

```bash
curl -X POST http://localhost:8000/api/v1/characters/YOUR_CHARACTER_ID/message \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Hello!"
  }'
```

**Beklenen**: Normal, basit bir cevap

### Test 2: Duygusal Mesaj (MCP Kullanır)

```bash
curl -X POST http://localhost:8000/api/v1/characters/YOUR_CHARACTER_ID/message \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "How are you feeling today?"
  }'
```

**Beklenen**: Detaylı, farkındalık içeren cevap

### Test 3: Performans Sorusu (MCP Kullanır)

```bash
curl -X POST http://localhost:8000/api/v1/characters/YOUR_CHARACTER_ID/message \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "How have you been doing lately? Tell me about your recent conversations."
  }'
```

**Beklenen**: Performans analizi ve trend bilgisi içeren cevap

### Test 4: Kompleks Soru (MCP + System AI)

```bash
curl -X POST http://localhost:8000/api/v1/characters/YOUR_CHARACTER_ID/message \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Can you analyze your overall performance and tell me what you have learned?"
  }'
```

**Beklenen**: Derinlemesine analiz ve sistem koordinasyonu

---

## 📊 MCP Status Kontrol

### MCP Sistem Durumu

```bash
curl -X GET http://localhost:8000/api/v1/mcp/status \
  -H "Authorization: Bearer $TOKEN"
```

**Beklenen Response:**
```json
{
  "system_status": "healthy",
  "active_instances": {
    "total": 2,
    "system_ai": 1,
    "characters": 1
  },
  "total_stats": {
    "total_instances_created": 5,
    "current_active_instances": 2
  }
}
```

### Karakter MCP Durumu

```bash
curl -X GET http://localhost:8000/api/v1/mcp/characters/YOUR_CHARACTER_ID/status \
  -H "Authorization: Bearer $TOKEN"
```

---

## 🎨 Frontend'de Test (JavaScript/React)

### Basit Test Kodu

```javascript
// Test fonksiyonları
const API_BASE = 'http://localhost:8000/api/v1';
const TOKEN = 'YOUR_TOKEN_HERE'; // Login'den aldığınız token

// Test 1: Normal Mesaj
async function testNormalMessage() {
  const response = await fetch(`${API_BASE}/characters/YOUR_CHARACTER_ID/message`, {
    method: 'POST',
    headers: {
      'Authorization': `Bearer ${TOKEN}`,
      'Content-Type': 'application/json'
    },
    body: JSON.stringify({
      message: "Hello! What's your name?"
    })
  });
  
  const data = await response.json();
  console.log('Normal Message Response:', data);
}

// Test 2: MCP Enhanced Mesaj
async function testMCPMessage() {
  const response = await fetch(`${API_BASE}/characters/YOUR_CHARACTER_ID/message`, {
    method: 'POST',
    headers: {
      'Authorization': `Bearer ${TOKEN}`,
      'Content-Type': 'application/json'
    },
    body: JSON.stringify({
      message: "How are you feeling today? Tell me about your mood and energy."
    })
  });
  
  const data = await response.json();
  console.log('MCP Enhanced Response:', data);
}

// Test 3: MCP Status Check
async function checkMCPStatus() {
  const response = await fetch(`${API_BASE}/mcp/status`, {
    headers: {
      'Authorization': `Bearer ${TOKEN}`
    }
  });
  
  const data = await response.json();
  console.log('MCP System Status:', data);
}

// Test 4: Force MCP Kullanımı
async function testForceMCP() {
  const response = await fetch(`${API_BASE}/characters/YOUR_CHARACTER_ID/message`, {
    method: 'POST',
    headers: {
      'Authorization': `Bearer ${TOKEN}`,
      'Content-Type': 'application/json',
      'X-Force-MCP': 'true' // MCP'yi zorla
    },
    body: JSON.stringify({
      message: "Simple hello"
    })
  });
  
  const data = await response.json();
  console.log('Forced MCP Response:', data);
}

// Tüm testleri çalıştır
async function runAllTests() {
  console.log('🧪 Starting MCP Tests...\n');
  
  await testNormalMessage();
  console.log('\n---\n');
  
  await testMCPMessage();
  console.log('\n---\n');
  
  await checkMCPStatus();
  console.log('\n---\n');
  
  await testForceMCP();
  
  console.log('\n✅ All tests completed!');
}

// Browser console'da çalıştır
runAllTests();
```

---

## 🔍 MCP Aktivasyonunu Test Eden Mesajlar

### ✅ MCP Aktif Olacak Mesajlar:

```javascript
const mcpTriggerMessages = [
  "How are you feeling?",
  "What's your current mood?",
  "Tell me about your emotional state",
  "How have you been doing?",
  "What's your recent performance like?",
  "Can you analyze your progress?",
  "Do you remember our last conversation?",
  "How have you grown recently?",
  "Tell me about yourself in detail",
  "What have you learned from our conversations?",
  "How is your energy level?",
  "Are you feeling tired or energetic?"
];
```

### ❌ MCP Aktif Olmayacak Mesajlar:

```javascript
const normalMessages = [
  "Hi",
  "Hello",
  "What's 2+2?",
  "Tell me a joke",
  "Good morning",
  "Thanks",
  "Bye"
];
```

---

## 🎯 React Component Test Örneği

```jsx
import React, { useState } from 'react';

function MCPTestComponent() {
  const [response, setResponse] = useState(null);
  const [loading, setLoading] = useState(false);
  const [mcpStatus, setMcpStatus] = useState(null);
  
  const API_BASE = 'http://localhost:8000/api/v1';
  const TOKEN = localStorage.getItem('auth_token');
  const CHARACTER_ID = 'YOUR_CHARACTER_ID';
  
  // Test mesajları
  const testMessages = {
    normal: "Hello! Nice to meet you.",
    emotional: "How are you feeling today? What's your current mood?",
    performance: "How have you been performing? Any interesting conversations recently?",
    complex: "Tell me about yourself, your growth, and what you've learned."
  };
  
  const sendMessage = async (messageType) => {
    setLoading(true);
    try {
      const response = await fetch(`${API_BASE}/characters/${CHARACTER_ID}/message`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${TOKEN}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          message: testMessages[messageType]
        })
      });
      
      const data = await response.json();
      setResponse({
        type: messageType,
        request: testMessages[messageType],
        response: data
      });
    } catch (error) {
      console.error('Error:', error);
    } finally {
      setLoading(false);
    }
  };
  
  const checkMCPStatus = async () => {
    try {
      const response = await fetch(`${API_BASE}/mcp/status`, {
        headers: {
          'Authorization': `Bearer ${TOKEN}`
        }
      });
      
      const data = await response.json();
      setMcpStatus(data);
    } catch (error) {
      console.error('MCP Status Error:', error);
    }
  };
  
  return (
    <div style={{ padding: '20px', fontFamily: 'monospace' }}>
      <h2>🧪 MCP Test Panel</h2>
      
      <div style={{ marginBottom: '20px' }}>
        <h3>Test Messages:</h3>
        <button onClick={() => sendMessage('normal')} disabled={loading}>
          Normal Message (No MCP)
        </button>
        <button onClick={() => sendMessage('emotional')} disabled={loading}>
          Emotional Message (MCP Active)
        </button>
        <button onClick={() => sendMessage('performance')} disabled={loading}>
          Performance Message (MCP Active)
        </button>
        <button onClick={() => sendMessage('complex')} disabled={loading}>
          Complex Message (MCP + System AI)
        </button>
      </div>
      
      <div style={{ marginBottom: '20px' }}>
        <button onClick={checkMCPStatus}>Check MCP Status</button>
      </div>
      
      {loading && <p>⏳ Processing...</p>}
      
      {response && (
        <div style={{ background: '#f0f0f0', padding: '10px', marginTop: '20px' }}>
          <h4>Response Type: {response.type}</h4>
          <p><strong>Request:</strong> {response.request}</p>
          <p><strong>Response:</strong> {response.response.message}</p>
          <details>
            <summary>Full Response Data</summary>
            <pre>{JSON.stringify(response.response, null, 2)}</pre>
          </details>
        </div>
      )}
      
      {mcpStatus && (
        <div style={{ background: '#e0f0e0', padding: '10px', marginTop: '20px' }}>
          <h4>MCP System Status</h4>
          <pre>{JSON.stringify(mcpStatus, null, 2)}</pre>
        </div>
      )}
    </div>
  );
}

export default MCPTestComponent;
```

---

## 📝 Test Senaryoları Kontrol Listesi

### ✅ Temel Testler:
- [ ] Normal mesaj → Basit cevap alınıyor mu?
- [ ] "How are you?" → Detaylı, farkındalık içeren cevap mı?
- [ ] Uzun mesaj (>100 karakter) → MCP aktif mi?
- [ ] Soru işareti içeren mesaj → MCP aktif mi?

### ✅ MCP Özellik Testleri:
- [ ] Duygusal sorular → Mood/energy bilgisi var mı?
- [ ] Performans soruları → Analytics bilgisi var mı?
- [ ] Hafıza soruları → Geçmiş conversation referansı var mı?
- [ ] Sistem soruları → System AI koordinasyonu var mı?

### ✅ Hata Durumu Testleri:
- [ ] MCP başarısız olursa → Normal cevap dönüyor mu?
- [ ] Yavaş response → Timeout çalışıyor mu?
- [ ] Invalid character ID → Hata mesajı düzgün mü?

---

## 🐛 Debug İpuçları

### Backend Logları İzle:

```bash
# Backend çalışırken logları izle
tail -f backend.log | grep -E "(MCP|Intelligence|Enhanced)"
```

### Browser Console'da Debug:

```javascript
// Response'da MCP kullanıldığını anlamak için
if (response.message.length > 100 && response.message.includes('feeling')) {
  console.log('✨ This response was likely MCP enhanced!');
}

// Response süresini kontrol et
console.time('MessageResponse');
const response = await sendMessage('How are you?');
console.timeEnd('MessageResponse');
```

### Network Tab'da Kontrol:

1. Browser DevTools → Network tab
2. Message endpoint'ini filtrele
3. Response Headers'da timing bilgisini kontrol et
4. Response boyutunu karşılaştır (MCP enhanced daha büyük)

---

## 🎉 Başarılı Test Göstergeleri

### ✅ MCP Çalışıyor:
- Duygusal sorulara detaylı cevaplar
- Karakter farkındalığı görünüyor
- Response'lar daha "aware" ve "intelligent"
- Performance bilgileri içeriyor

### ✅ Sistem Sağlıklı:
- MCP status endpoint "healthy" dönüyor
- Active instances görünüyor
- Response süreleri <2 saniye
- Hata oranı <%1

---

**Not**: `YOUR_CHARACTER_ID` ve `YOUR_TOKEN_HERE` kısımlarını gerçek değerlerle değiştirmeyi unutmayın!