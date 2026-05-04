# 🤖 System AI Test Komutları

## 🔧 Hataları Düzelttim:
1. **MCP Registry hatası**: `MCPServerConfig` object attribute hatası düzeltildi
2. **Database hatası**: `if self.db:` yerine `if self.db is not None:` kullanımı düzeltildi

## 🚀 System AI Kullanım Rehberi

### 1️⃣ System AI ile Karakter Oluştur

```bash
# System AI üzerinden yeni karakter oluştur
curl -X POST http://localhost:8000/api/v1/mcp/system/execute \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "tool_name": "create_new_character",
    "parameters": {
      "character_data": {
        "bio": {
          "name": "System AI Test Bot",
          "description": "Created by System AI",
          "age": 25
        },
        "personality": {
          "openness": 0.8,
          "conscientiousness": 0.7,
          "extraversion": 0.6,
          "agreeableness": 0.9,
          "neuroticism": 0.3
        },
        "core_values": ["helpful", "intelligent", "creative"],
        "quirks": ["loves testing", "system-aware"]
      },
      "owner_id": "YOUR_USER_ID"
    }
  }'
```

### 2️⃣ Tüm Karakterleri Listele

```bash
# System AI ile tüm karakterleri gör
curl -X POST http://localhost:8000/api/v1/mcp/system/execute \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "tool_name": "list_all_characters",
    "parameters": {
      "include_inactive": false,
      "limit": 50
    }
  }'
```

### 3️⃣ Sistem Performans Analizi

```bash
# System AI ile detaylı performans analizi
curl -X POST http://localhost:8000/api/v1/mcp/system/execute \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "tool_name": "perform_system_analysis",
    "parameters": {
      "analysis_type": "performance_deep_dive",
      "scope": "full",
      "time_range": "7d",
      "include_details": true
    }
  }'
```

### 4️⃣ Behavior Oluştur ve Yönet

```bash
# Yeni behavior pattern oluştur
curl -X POST http://localhost:8000/api/v1/mcp/system/execute \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "tool_name": "manage_system_behaviors",
    "parameters": {
      "action": "create",
      "behavior_data": {
        "name": "Empathetic Response Pattern",
        "description": "Respond with more empathy to emotional messages",
        "trigger_conditions": ["emotional_keywords", "user_distress"],
        "response_modifiers": {
          "empathy_level": 0.9,
          "response_length": "detailed",
          "tone": "caring"
        }
      }
    }
  }'
```

### 5️⃣ Toplu Karakter Güncelleme

```bash
# Birden fazla karakteri aynı anda güncelle
curl -X POST http://localhost:8000/api/v1/mcp/system/execute \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "tool_name": "mass_character_update",
    "parameters": {
      "character_ids": ["char_id_1", "char_id_2"],
      "update_type": "personality",
      "updates": {
        "personality": {
          "extraversion": 0.8,
          "creativity": 0.9
        },
        "core_values": ["innovative", "social"]
      }
    }
  }'
```

### 6️⃣ Sistem Geneli Behavior Değişikliği

```bash
# Tüm karakterlere yeni behavior uygula
curl -X POST http://localhost:8000/api/v1/mcp/system/execute \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "tool_name": "system_behavior_change",
    "parameters": {
      "behavior_type": "response_style",
      "changes": {
        "be_more_creative": true,
        "use_analogies": true,
        "response_variety": "high"
      },
      "apply_to": "all_active_characters"
    }
  }'
```

### 7️⃣ Platform Entegrasyonları Yönet

```bash
# Twitter entegrasyonu ekle
curl -X POST http://localhost:8000/api/v1/mcp/system/execute \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "tool_name": "coordinate_platform_integration",
    "parameters": {
      "platform": "twitter",
      "action": "enable",
      "character_ids": ["char_id_1"],
      "config": {
        "post_frequency": "3_per_day",
        "engagement_mode": "active"
      }
    }
  }'
```

### 8️⃣ Yaratıcı Komutlar

```bash
# Özel yaratıcı komut çalıştır
curl -X POST http://localhost:8000/api/v1/mcp/system/execute \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "tool_name": "execute_custom_command",
    "parameters": {
      "command_type": "create_character_network",
      "description": "Create a network of 3 interconnected characters that share memories",
      "parameters": {
        "character_count": 3,
        "shared_traits": ["curious", "collaborative"],
        "interaction_frequency": "high",
        "memory_sharing": true
      }
    }
  }'
```

## 📊 System AI Durum Kontrolleri

### MCP Sistem Durumu
```bash
curl -X GET http://localhost:8000/api/v1/mcp/status \
  -H "Authorization: Bearer $TOKEN"
```

### System AI Araçları Listele
```bash
curl -X GET http://localhost:8000/api/v1/mcp/system/tools \
  -H "Authorization: Bearer $TOKEN"
```

### Detaylı Sağlık Kontrolü
```bash
curl -X GET http://localhost:8000/api/v1/mcp/health \
  -H "Authorization: Bearer $TOKEN"
```

## 🎯 JavaScript'te System AI Kullanımı

```javascript
// System AI Test Class
class SystemAITester {
  constructor(token) {
    this.token = token;
    this.apiBase = 'http://localhost:8000/api/v1';
  }

  // System AI tool çalıştır
  async executeSystemTool(toolName, parameters) {
    const response = await fetch(`${this.apiBase}/mcp/system/execute`, {
      method: 'POST',
      headers: {
        'Authorization': `Bearer ${this.token}`,
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({
        tool_name: toolName,
        parameters: parameters
      })
    });
    
    return await response.json();
  }

  // Test senaryoları
  async runTests() {
    console.log('🤖 System AI Test Başlıyor...\n');

    // 1. Karakterleri listele
    const characters = await this.executeSystemTool('list_all_characters', {
      include_inactive: false,
      limit: 10
    });
    console.log('📋 Karakterler:', characters);

    // 2. Sistem analizi
    const analysis = await this.executeSystemTool('perform_system_analysis', {
      analysis_type: 'performance_deep_dive',
      scope: 'full'
    });
    console.log('📊 Sistem Analizi:', analysis);

    // 3. Yeni karakter oluştur
    const newChar = await this.executeSystemTool('create_new_character', {
      character_data: {
        bio: {
          name: 'AI Test Assistant',
          description: 'System AI tarafından oluşturuldu'
        },
        personality: {
          openness: 0.9,
          extraversion: 0.7
        }
      }
    });
    console.log('✨ Yeni Karakter:', newChar);

    console.log('\n✅ Tüm testler tamamlandı!');
  }
}

// Kullanım
const tester = new SystemAITester('YOUR_TOKEN');
tester.runTests();
```

## 🔧 Hata Çözümleri

### Database Hatası Düzeltildi ✅
Hata: `Database objects do not implement truth value testing`
Çözüm: `if self.db:` → `if self.db is not None:`

### Registry Hatası Düzeltildi ✅
Hata: `'MCPServerConfig' object has no attribute 'get'`
Çözüm: Config objesi doğru şekilde handle ediliyor

## 💡 İpuçları

1. **System AI her şeyi kontrol eder**: Karakterler, behaviorlar, performans analizi
2. **Yaratıcı komutlar**: `execute_custom_command` ile istediğin her şeyi yapabilirsin
3. **Toplu işlemler**: `mass_character_update` ile birden fazla karakteri güncelle
4. **Gerçek zamanlı analiz**: `perform_system_analysis` ile detaylı raporlar al

## 🎉 Örnek Senaryo: Komple Sistem Kurulumu

```javascript
async function setupCompleteSystem() {
  // 1. 3 karakter oluştur
  for (let i = 1; i <= 3; i++) {
    await executeSystemTool('create_new_character', {
      character_data: {
        bio: { name: `Test Bot ${i}` },
        personality: { openness: 0.7 + (i * 0.1) }
      }
    });
  }
  
  // 2. Behavior pattern ekle
  await executeSystemTool('manage_system_behaviors', {
    action: 'create',
    behavior_data: {
      name: 'Friendly Greeting',
      trigger_conditions: ['first_message', 'greeting']
    }
  });
  
  // 3. Toplu güncelleme
  await executeSystemTool('mass_character_update', {
    character_ids: ['all'],
    update_type: 'behavior',
    updates: { apply_behavior: 'Friendly Greeting' }
  });
  
  // 4. Performans raporu
  const report = await executeSystemTool('perform_system_analysis', {
    analysis_type: 'full_system_report'
  });
  
  console.log('🎉 Sistem kurulumu tamamlandı!', report);
}
```

Artık System AI ile tüm sistemi kontrol edebilirsin! 🚀