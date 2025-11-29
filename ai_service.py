"""AI Service for product image recognition using CLIP embeddings."""
import io
from typing import Optional, Tuple
import numpy as np
from PIL import Image

# Global model instance (lazy loaded)
_model = None
_processor = None


def get_model():
    """Lazy load the CLIP model."""
    global _model, _processor

    if _model is None:
        print("Loading AI model (this may take a moment on first run)...")
        try:
            import torch
            from transformers import CLIPProcessor, CLIPModel

            model_name = "openai/clip-vit-base-patch32"
            _processor = CLIPProcessor.from_pretrained(model_name)
            _model = CLIPModel.from_pretrained(model_name)
            _model.eval()  # Set to evaluation mode
            print("AI model loaded successfully!")
        except Exception as e:
            print(f"Error loading model: {e}")
            print("Falling back to simple feature extraction...")
            return None, None

    return _model, _processor


def extract_embedding(image: Image.Image) -> np.ndarray:
    """Extract embedding vector from an image using CLIP."""
    model, processor = get_model()

    if model is None:
        # Fallback: use simple color/histogram features
        return extract_simple_features(image)

    try:
        import torch

        # Preprocess image
        inputs = processor(images=image, return_tensors="pt")

        # Extract features
        with torch.no_grad():
            image_features = model.get_image_features(**inputs)

        # Normalize and convert to numpy
        embedding = image_features.cpu().numpy().flatten()
        embedding = embedding / np.linalg.norm(embedding)

        return embedding

    except Exception as e:
        print(f"Error extracting embedding: {e}")
        return extract_simple_features(image)


def extract_simple_features(image: Image.Image) -> np.ndarray:
    """Fallback: Extract simple features from image (color histogram + resize)."""
    # Resize to standard size
    img_resized = image.resize((64, 64)).convert('RGB')
    img_array = np.array(img_resized)

    # Color histograms for each channel
    features = []
    for channel in range(3):
        hist, _ = np.histogram(img_array[:, :, channel], bins=32, range=(0, 256))
        features.extend(hist)

    # Add mean/std for each channel
    for channel in range(3):
        features.append(img_array[:, :, channel].mean())
        features.append(img_array[:, :, channel].std())

    # Flatten small thumbnail
    thumbnail = image.resize((8, 8)).convert('RGB')
    features.extend(np.array(thumbnail).flatten())

    # Normalize
    features = np.array(features, dtype=np.float32)
    if np.linalg.norm(features) > 0:
        features = features / np.linalg.norm(features)

    # Pad to 512 dimensions
    if len(features) < 512:
        features = np.pad(features, (0, 512 - len(features)))

    return features[:512]


def compute_similarity(embedding1: np.ndarray, embedding2: np.ndarray) -> float:
    """Compute cosine similarity between two embeddings."""
    # Normalize embeddings
    norm1 = np.linalg.norm(embedding1)
    norm2 = np.linalg.norm(embedding2)

    if norm1 == 0 or norm2 == 0:
        return 0.0

    embedding1_normalized = embedding1 / norm1
    embedding2_normalized = embedding2 / norm2

    # Cosine similarity
    similarity = np.dot(embedding1_normalized, embedding2_normalized)

    return float(similarity)


def find_matching_products(query_embedding: np.ndarray,
                           product_embeddings: list,
                           top_k: int = 5,
                           threshold: float = 0.5) -> list:
    """Find products that match the query image."""
    matches = []

    for product_data in product_embeddings:
        stored_embedding = product_data['embedding']
        similarity = compute_similarity(query_embedding, stored_embedding)

        if similarity >= threshold:
            matches.append({
                'product_id': product_data['product_id'],
                'product_name': product_data['name'],
                'sku': product_data['sku'],
                'price': product_data['price'],
                'category': product_data['category'],
                'confidence': round(similarity * 100, 2),
                'image_id': product_data['id'],
                'image_path': product_data['image_path']
            })

    # Sort by confidence (highest first)
    matches.sort(key=lambda x: x['confidence'], reverse=True)

    return matches[:top_k]


def preprocess_image(image_data: bytes) -> Image.Image:
    """Preprocess uploaded image."""
    image = Image.open(io.BytesIO(image_data))

    # Convert to RGB if necessary
    if image.mode != 'RGB':
        image = image.convert('RGB')

    # Resize if too large (max 1024px on longest side)
    max_size = 1024
    if max(image.size) > max_size:
        ratio = max_size / max(image.size)
        new_size = (int(image.size[0] * ratio), int(image.size[1] * ratio))
        image = image.resize(new_size, Image.Resampling.LANCZOS)

    return image


def identify_product(image_data: bytes, product_embeddings: list,
                     top_k: int = 5, threshold: float = 0.5) -> Tuple[list, np.ndarray]:
    """
    Main function to identify a product from an image.

    Returns:
        Tuple of (matches list, query embedding)
    """
    # Preprocess image
    image = preprocess_image(image_data)

    # Extract embedding
    query_embedding = extract_embedding(image)

    # Find matches
    matches = find_matching_products(
        query_embedding,
        product_embeddings,
        top_k=top_k,
        threshold=threshold
    )

    return matches, query_embedding
