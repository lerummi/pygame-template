import os
import base64
import streamlit as st
from dotenv import load_dotenv
from openai import OpenAI
from PIL import Image, ImageDraw
import io
import numpy as np
from sklearn.svm import SVC
from streamlit_image_coordinates import streamlit_image_coordinates
import matplotlib.cm as cm
import matplotlib.colors as mcolors

# Load environment variables
load_dotenv()
api_key = os.getenv("OPENAI_API_KEY")
if not api_key:
    st.error("Please set OPENAI_API_KEY in .env file")
    st.stop()

# Initialize OpenAI client
client = OpenAI(api_key=api_key)

# Initialize session state
if "generated_image" not in st.session_state:
    st.session_state.generated_image = None
if "labeled_points" not in st.session_state:
    st.session_state.labeled_points = []
if "trained_model" not in st.session_state:
    st.session_state.trained_model = None
if "prediction_image" not in st.session_state:
    st.session_state.prediction_image = None
if "probability_map" not in st.session_state:
    st.session_state.probability_map = None
if "current_label" not in st.session_state:
    st.session_state.current_label = 1  # 1 = walkable, 0 = non-walkable

# Helper functions
def extract_features(image_array, x, y):
    """Extract RGB values from 5x5 grid around point (x, y)

    This extracts features from:
    - The center pixel (1)
    - First ring of neighbors (8 pixels)
    - Second ring of neighbors (16 pixels)
    Total: 25 pixels × 3 RGB values = 75 features
    """
    h, w = image_array.shape[:2]
    features = []

    # Extract from 5x5 grid (radius=2)
    for dy in [-2, -1, 0, 1, 2]:
        for dx in [-2, -1, 0, 1, 2]:
            nx, ny = x + dx, y + dy
            # Handle boundaries
            nx = max(0, min(w - 1, nx))
            ny = max(0, min(h - 1, ny))
            # Get RGB values
            pixel = image_array[ny, nx]
            features.extend(pixel[:3])  # R, G, B

    return features


def create_labeled_image(base_image, points):
    """Create image with labeled points visualized"""
    img = base_image.copy()
    draw = ImageDraw.Draw(img)

    for x, y, label in points:
        color = (0, 255, 0) if label == 1 else (255, 0, 0)  # Green for walkable, red for non-walkable
        radius = 8  # Increased from 5 for better visibility on large images

        # Draw larger background circle for visibility
        bg_radius = radius + 3
        draw.ellipse([x - bg_radius, y - bg_radius, x + bg_radius, y + bg_radius],
                     fill=(0, 0, 0), outline=None)

        # Draw main colored circle
        draw.ellipse([x - radius, y - radius, x + radius, y + radius],
                     fill=color, outline=(255, 255, 255), width=2)

    return img


def train_classifier(image_array, points):
    """Train SVC classifier on labeled points"""
    if len(points) < 2:
        return None, "Need at least 2 labeled points to train"

    # Check if we have both classes
    labels_set = set([label for _, _, label in points])
    if len(labels_set) < 2:
        return None, "Need both walkable and non-walkable points to train"

    # Extract features
    X = []
    y = []
    for x, py, label in points:
        features = extract_features(image_array, x, py)
        X.append(features)
        y.append(label)

    # Train SVC with probability estimates enabled
    model = SVC(kernel='rbf', C=10, gamma='scale', probability=True)
    model.fit(X, y)

    return model, None


def predict_full_image(model, image_array):
    """Predict walkability probabilities for all pixels in the image

    Returns an image with a colormap showing:
    - Red (0.0): Definitely non-walkable
    - Yellow (0.5): Uncertain
    - Green (1.0): Definitely walkable
    """
    h, w = image_array.shape[:2]
    probability_map = np.zeros((h, w), dtype=np.float32)

    # Predict in batches for efficiency
    for y in range(h):
        features_row = []
        for x in range(w):
            features = extract_features(image_array, x, y)
            features_row.append(features)

        # Get probability predictions (returns [prob_class_0, prob_class_1] for each pixel)
        probabilities = model.predict_proba(features_row)
        # Extract probability of class 1 (walkable)
        probability_map[y, :] = probabilities[:, 1]

    # Create continuous colormap visualization using matplotlib
    # RdYlGn: Red (0.0) -> Yellow (0.5) -> Green (1.0)
    colormap = cm.get_cmap('RdYlGn')

    # Apply colormap to probability map
    # colormap returns RGBA, we need RGB
    colored = colormap(probability_map)

    # Convert from float [0,1] RGBA to uint8 [0,255] RGB
    viz = (colored[:, :, :3] * 255).astype(np.uint8)

    return Image.fromarray(viz), probability_map


# Streamlit UI
st.title("AI Image Generator & Walkability Classifier")

# Section 1: Image Generation
st.header("1. Generate Image")
prompt = st.text_area(
    "Enter your image prompt:",
    value="""Top-down view of a high-quality medieval fantasy world map, featuring:
- Pixel art style
- Winding rivers flowing through forests and plains
- Stone and dirt roads at least 20 pixels wide (which is like 2% of the total image width) connecting towns and castles
- Villages, towns, castles, and individual houses scattered across the landscape
- Rolling hills and tall mountains in the background
- Diverse terrain: forests, fields, lakes, and mountains
- Detailed textures for land, water, and buildings, in bright, vivid colors
- Artistic map style, clear and readable from above""",
    height=200
)

size = st.selectbox(
    "Select image size:",
    options=["1024x1024", "1792x1024", "1024x1792"],
    index=0
)

if st.button("Generate Image", type="primary"):
    with st.spinner("Generating image..."):
        try:
            response = client.images.generate(
                model="gpt-image-1-mini",
                prompt=prompt,
                size=size,
            )

            image_data = response.data[0].b64_json
            image_bytes = base64.b64decode(image_data)
            image = Image.open(io.BytesIO(image_bytes))

            st.session_state.generated_image = image
            st.session_state.labeled_points = []
            st.session_state.trained_model = None
            st.session_state.prediction_image = None

            st.success("Image generated successfully!")
            st.rerun()

        except Exception as e:
            st.error(f"Error generating image: {str(e)}")

# Section 2: Point Labeling
if st.session_state.generated_image is not None:
    st.divider()
    st.header("2. Label Points (Walkable / Non-Walkable)")

    col1, col2 = st.columns([1, 3])

    with col1:
        label_mode = st.radio(
            "Select label mode:",
            options=["Walkable", "Non-Walkable"],
            index=0 if st.session_state.current_label == 1 else 1
        )
        st.session_state.current_label = 1 if label_mode == "Walkable" else 0

        st.write(f"**Current mode:** {label_mode}")
        st.write(f"**Total points:** {len(st.session_state.labeled_points)}")
        walkable_count = sum(1 for _, _, l in st.session_state.labeled_points if l == 1)
        non_walkable_count = len(st.session_state.labeled_points) - walkable_count
        st.write(f"- Walkable: {walkable_count}")
        st.write(f"- Non-Walkable: {non_walkable_count}")

        if st.button("Clear All Points"):
            st.session_state.labeled_points = []
            st.rerun()

    with col2:
        st.write("Click on the image to add labeled points:")

        # Create image with labeled points
        labeled_img = create_labeled_image(
            st.session_state.generated_image,
            st.session_state.labeled_points
        )

        # Display image with click coordinates
        # Get original image dimensions
        img_width, img_height = labeled_img.size

        # Display at actual size to avoid coordinate scaling issues
        coords = streamlit_image_coordinates(labeled_img, key="image_coords", width=img_width)

        if coords is not None:
            # Coordinates should now be in actual image space
            x_click = int(coords["x"])
            y_click = int(coords["y"])

            # Debug: show what coordinates were clicked
            st.write(f"Debug: Clicked at ({x_click}, {y_click}), Image size: {img_width}x{img_height}")

            # Check if this is a new click by comparing coordinates
            current_coords = (x_click, y_click)

            # Only add point if we don't already have this exact coordinate
            if current_coords not in [(x, y) for x, y, _ in st.session_state.labeled_points]:
                x, y = current_coords
                st.session_state.labeled_points.append((x, y, st.session_state.current_label))
                st.rerun()

# Section 3: Training
if st.session_state.generated_image is not None and len(st.session_state.labeled_points) > 0:
    st.divider()
    st.header("3. Train Classifier & Predict")

    col1, col2 = st.columns([1, 1])

    with col1:
        if st.button("Train SVC Classifier", type="primary"):
            with st.spinner("Training classifier..."):
                image_array = np.array(st.session_state.generated_image)
                model, error = train_classifier(image_array, st.session_state.labeled_points)

                if error:
                    st.error(error)
                else:
                    st.session_state.trained_model = model
                    st.success("Classifier trained successfully!")

                    with st.spinner("Predicting full image..."):
                        pred_img, prob_map = predict_full_image(model, image_array)
                        st.session_state.prediction_image = pred_img
                        st.session_state.probability_map = prob_map

                    st.rerun()

    with col2:
        if st.session_state.trained_model is not None:
            st.success("Model is trained! You can add more points and retrain to improve.")

# Section 4: Prediction Visualization
if st.session_state.prediction_image is not None:
    st.divider()
    st.header("4. Prediction Result")

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Original Image")
        st.image(st.session_state.generated_image, use_container_width=True)

    with col2:
        st.subheader("Walkability Prediction (Probability Map)")
        st.write("""
        **Color Legend:**
        - 🔴 **Red** (0.0): Definitely non-walkable
        - 🟡 **Yellow** (0.5): Uncertain
        - 🟢 **Green** (1.0): Definitely walkable
        """)
        st.image(st.session_state.prediction_image, use_container_width=True)

        # Download button for prediction
        pred_buffer = io.BytesIO()
        st.session_state.prediction_image.save(pred_buffer, format='PNG')
        st.download_button(
            label="Download Prediction",
            data=pred_buffer.getvalue(),
            file_name="walkability_prediction.png",
            mime="image/png"
        )
