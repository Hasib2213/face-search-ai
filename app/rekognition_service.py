import boto3
import base64
from typing import List, Dict, Any
from app.config import settings


class RekognitionService:
    def __init__(self):
        self.client = boto3.client(
            "rekognition",
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
            region_name=settings.AWS_REGION,
        )
        self.collection_id = "face-search-collection"
        self._ensure_collection()

    def _ensure_collection(self):
        """Collection না থাকলে তৈরি করো"""
        try:
            self.client.describe_collection(CollectionId=self.collection_id)
        except self.client.exceptions.ResourceNotFoundException:
            self.client.create_collection(CollectionId=self.collection_id)

    def index_face(self, image_bytes: bytes, image_id: str) -> Dict[str, Any]:
        """
        Input image থেকে face index করো AWS Rekognition collection-এ।
        এই face-এর বিপরীতে পরে gallery search করবো।
        """
        response = self.client.index_faces(
            CollectionId=self.collection_id,
            Image={"Bytes": image_bytes},
            ExternalImageId=image_id,
            DetectionAttributes=["ALL"],
            MaxFaces=1,         # একটা image-এ একজনই মূল person
            QualityFilter="AUTO",
        )

        if not response["FaceRecords"]:
            raise ValueError("এই image-এ কোনো face detect হয়নি")

        face = response["FaceRecords"][0]
        return {
            "face_id": face["Face"]["FaceId"],
            "image_id": image_id,
            "confidence": round(face["Face"]["Confidence"], 2),
            "bounding_box": face["Face"]["BoundingBox"],
        }

    def search_faces_in_gallery(
        self,
        gallery_images: List[Dict],   # [{"id": str, "bytes": bytes}]
        face_ids: List[str],           # indexed face IDs থেকে search করবো
        threshold: float = 80.0,       # similarity threshold %
    ) -> List[Dict[str, Any]]:
        """
        Gallery-র প্রতিটা image-এ input face গুলো আছে কিনা খোঁজো।
        threshold: কত % মিললে same person ধরবো (default 80%)
        """
        matches = []

        for img in gallery_images:
            try:
                # প্রতিটা gallery image-এ face search করো
                response = self.client.search_faces_by_image(
                    CollectionId=self.collection_id,
                    Image={"Bytes": img["bytes"]},
                    FaceMatchThreshold=threshold,
                    MaxFaces=10,
                )

                for match in response["FaceMatches"]:
                    if match["Face"]["ExternalImageId"] in face_ids or \
                       match["Face"]["FaceId"] in face_ids:
                        matches.append({
                            "gallery_image_id": img["id"],
                            "matched_face_id": match["Face"]["FaceId"],
                            "similarity": round(match["Similarity"], 2),
                            "input_image_ref": match["Face"]["ExternalImageId"],
                        })
                        break  # এই gallery image-এ match পেয়ে গেছি

            except self.client.exceptions.InvalidParameterException:
                # এই gallery image-এ face নেই, skip করো
                continue
            except Exception as e:
                # অন্য error হলে log করে continue করো
                print(f"Warning: {img['id']} scan করতে সমস্যা: {e}")
                continue

        # similarity অনুযায়ী sort করো (সবচেয়ে বেশি মিল আগে)
        matches.sort(key=lambda x: x["similarity"], reverse=True)
        return matches

    def delete_faces(self, face_ids: List[str]):
        """Search শেষে collection থেকে face গুলো মুছে ফেলো"""
        if face_ids:
            self.client.delete_faces(
                CollectionId=self.collection_id,
                FaceIds=face_ids
            )
