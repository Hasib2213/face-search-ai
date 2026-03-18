from pydantic import BaseModel
from typing import List, Optional, Dict, Any


class IndexedFace(BaseModel):
    image_index: int
    filename: Optional[str]
    face_id: str
    image_id: str
    confidence: float
    bounding_box: Dict[str, float]


class InputImageResponse(BaseModel):
    session_id: str
    message: str
    indexed_faces: List[IndexedFace]
    errors: Optional[List[str]] = None

    model_config = {
        "json_schema_extra": {
            "example": {
                "session_id": "550e8400-e29b-41d4-a716-446655440000",
                "message": "সফলভাবে ২টা face index করা হয়েছে। এখন /search দিয়ে gallery scan করো।",
                "indexed_faces": [
                    {
                        "image_index": 1,
                        "filename": "person1.jpg",
                        "face_id": "abc123",
                        "image_id": "session_id_input_0",
                        "confidence": 99.87,
                        "bounding_box": {"Width": 0.3, "Height": 0.4, "Left": 0.2, "Top": 0.1}
                    }
                ],
                "errors": None
            }
        }
    }


class FaceMatch(BaseModel):
    gallery_image_id: str
    matched_face_id: str
    similarity: float
    input_image_ref: str


class SearchResponse(BaseModel):
    session_id: str
    total_gallery_scanned: int
    total_matches: int
    similarity_threshold: float
    matches: List[FaceMatch]
    skipped_files: Optional[List[str]] = None
    message: str

    model_config = {
        "json_schema_extra": {
            "example": {
                "session_id": "550e8400-e29b-41d4-a716-446655440000",
                "total_gallery_scanned": 150,
                "total_matches": 12,
                "similarity_threshold": 80.0,
                "matches": [
                    {
                        "gallery_image_id": "photo_2023_birthday.jpg",
                        "matched_face_id": "xyz789",
                        "similarity": 98.34,
                        "input_image_ref": "session_id_input_0"
                    }
                ],
                "skipped_files": None,
                "message": "150টা ছবি scan করে 12টা match পাওয়া গেছে"
            }
        }
    }
