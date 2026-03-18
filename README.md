# Face Search API

FastAPI + AWS Rekognition দিয়ে বানানো face matching API।
২-৩টা input image দিলে gallery থেকে same person খুঁজে বের করবে।

---

## Quick Start

### 1. Clone ও setup

```bash
cd face-search-api
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. AWS Key সেট করো

```bash
cp .env.example .env
# .env ফাইল খুলে তোমার AWS key বসাও
```

AWS Console থেকে key পাওয়ার নিয়ম:
1. https://console.aws.amazon.com → IAM → Users
2. তোমার user → Security credentials → Create access key
3. AmazonRekognitionFullAccess permission দিতে হবে

### 3. Server চালাও

```bash
python -m app.main
# অথবা:
uvicorn app.main:app --reload
```

API চলবে: http://localhost:8000
Docs দেখো: http://localhost:8000/docs

---

## API ব্যবহার

### Endpoint 1: Input Image দাও

```bash
curl -X POST "http://localhost:8000/api/v1/faces/input" \
  -F "images=@person1.jpg" \
  -F "images=@person2.jpg"
```

Response:
```json
{
  "session_id": "550e8400-xxxx-xxxx-xxxx-446655440000",
  "message": "সফলভাবে ২টা face index করা হয়েছে।",
  "indexed_faces": [...]
}
```

### Endpoint 2: Gallery Search করো

```bash
curl -X POST "http://localhost:8000/api/v1/faces/search" \
  -F "session_id=550e8400-xxxx-xxxx-xxxx-446655440000" \
  -F "threshold=80" \
  -F "gallery_images=@gallery/photo1.jpg" \
  -F "gallery_images=@gallery/photo2.jpg" \
  -F "gallery_images=@gallery/photo3.jpg"
```

Response:
```json
{
  "total_gallery_scanned": 3,
  "total_matches": 1,
  "similarity_threshold": 80.0,
  "matches": [
    {
      "gallery_image_id": "photo2.jpg",
      "similarity": 96.45,
      "input_image_ref": "session_id_input_0"
    }
  ]
}
```

---

## AWS Cost

| কাজ | Cost |
|-----|------|
| প্রথম ১০০০ face analysis/মাস | Free |
| এর পরে প্রতি ১০০০ image | ~$1.00 |
| Face search | প্রতি ১০০০ = ~$0.001 |

**মোটামুটি ৫০০ ছবির gallery scan = ~$0.50**

---

## Production Tips

- Session storage: `_indexed_faces` dict-এর বদলে **Redis** ব্যবহার করো
- Rate limiting: `slowapi` দিয়ে add করো
- Large gallery: batch করে পাঠাও (৫০ করে)
- Auth: JWT token দিয়ে endpoints protect করো
