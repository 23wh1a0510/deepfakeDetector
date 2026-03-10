import streamlit as st
import cv2
import numpy as np
from tensorflow.keras.models import load_model
from tensorflow.keras.applications.mobilenet_v2 import preprocess_input
from PIL import Image
import tensorflow as tf
import tempfile

# -----------------------------
# Page Config
# -----------------------------
st.set_page_config(page_title="Deepfake Detector", layout="wide")

# -----------------------------
# COLORFUL CUSTOM UI
# -----------------------------
st.markdown("""
<style>

/* Background Gradient */
.stApp {
    background: linear-gradient(135deg, #667eea, #764ba2, #ff6ec4);
    background-size: 300% 300%;
    animation: gradientMove 12s ease infinite;
}

@keyframes gradientMove {
    0% {background-position: 0% 50%;}
    50% {background-position: 100% 50%;}
    100% {background-position: 0% 50%;}
}

/* Main Title */
.title {
    text-align: center;
    font-size: 48px;
    font-weight: 900;
    color: white;
    text-shadow: 0 4px 15px rgba(0,0,0,0.3);
    margin-bottom: 5px;
}

/* Subtitle */
.subtitle {
    text-align: center;
    font-size: 18px;
    color: #f3f3f3;
    margin-bottom: 30px;
}

/* Glass Card */
.section-box {
    background: rgba(255, 255, 255, 0.15);
    backdrop-filter: blur(12px);
    padding: 30px;
    border-radius: 20px;
    box-shadow: 0 10px 30px rgba(0,0,0,0.2);
    margin-bottom: 30px;
    color: white;
}

/* Real Banner */
.real-banner {
    background: linear-gradient(90deg, #00c853, #69f0ae);
    color: white;
    padding: 20px;
    border-radius: 15px;
    text-align: center;
    font-size: 24px;
    font-weight: bold;
    box-shadow: 0 5px 15px rgba(0,0,0,0.3);
}

/* Fake Banner */
.fake-banner {
    background: linear-gradient(90deg, #ff1744, #ff616f);
    color: white;
    padding: 20px;
    border-radius: 15px;
    text-align: center;
    font-size: 24px;
    font-weight: bold;
    box-shadow: 0 5px 15px rgba(0,0,0,0.3);
}

/* Progress Bar */
.stProgress > div > div > div {
    background-color: #ffeb3b;
}

/* File uploader */
.stFileUploader {
    background: rgba(255,255,255,0.2);
    padding: 15px;
    border-radius: 15px;
}

/* Footer */
.footer {
    text-align: center;
    font-size: 14px;
    color: white;
    margin-top: 40px;
}

</style>
""", unsafe_allow_html=True)

# -----------------------------
# Load model
# -----------------------------
model = load_model("deepfake_model.h5", compile=False)
IMG_SIZE = 224

# -----------------------------
# Grad-CAM
# -----------------------------
def generate_gradcam(img_array):
    last_conv_layer = model.get_layer("Conv_1")
    grad_model = tf.keras.models.Model(
        [model.inputs],
        [last_conv_layer.output, model.output]
    )

    with tf.GradientTape() as tape:
        conv_outputs, predictions = grad_model(img_array)
        loss = predictions[:, 0]

    grads = tape.gradient(loss, conv_outputs)
    pooled_grads = tf.reduce_mean(grads, axis=(0,1,2))

    conv_outputs = conv_outputs[0]
    heatmap = conv_outputs @ pooled_grads[..., tf.newaxis]
    heatmap = tf.squeeze(heatmap)

    heatmap = np.maximum(heatmap, 0)
    heatmap /= (np.max(heatmap) + 1e-8)
    heatmap = cv2.resize(heatmap, (IMG_SIZE, IMG_SIZE))

    return heatmap

# -----------------------------
# Suspicious region logic
# -----------------------------
def get_suspicious_regions(heatmap):
    h, w = heatmap.shape

    regions = {
        "👀 Eyes – unnatural texture": heatmap[int(0.25*h):int(0.45*h), int(0.2*w):int(0.8*w)].mean(),
        "👃 Nose – structural inconsistency": heatmap[int(0.4*h):int(0.6*h), int(0.4*w):int(0.6*w)].mean(),
        "🙂 Cheeks – inconsistent skin": heatmap[int(0.45*h):int(0.7*h), int(0.1*w):int(0.9*w)].mean(),
        "👄 Mouth – blending artifacts": heatmap[int(0.55*h):int(0.75*h), int(0.3*w):int(0.7*w)].mean(),
        "🧑 Jawline – boundary mismatch": heatmap[int(0.7*h):h, :].mean(),
        "🧠 Forehead – unnatural shading": heatmap[0:int(0.25*h), :].mean()
    }

    # Sort by activation strength
    sorted_regions = sorted(regions.items(), key=lambda x: x[1], reverse=True)

    # Return top 3 most activated regions
    top_regions = [region[0] for region in sorted_regions[:3]]

    return top_regions


# -----------------------------
# HEADER
# -----------------------------
st.markdown('<div class="title">🧠 Deepfake Image Detector</div>', unsafe_allow_html=True)
st.markdown('<div class="subtitle">Upload a face image to detect if it is REAL or FAKE</div>', unsafe_allow_html=True)

# -----------------------------
# Upload Section
# -----------------------------
st.markdown('<div class="section-box">', unsafe_allow_html=True)
uploaded_file = st.file_uploader("📤 Upload Image (JPG / PNG)", type=["jpg","jpeg","png"])
st.markdown('</div>', unsafe_allow_html=True)

if uploaded_file:
    image = Image.open(uploaded_file).convert("RGB")
    img = np.array(image)

    img_resized = cv2.resize(img, (IMG_SIZE, IMG_SIZE))
    input_img = np.expand_dims(img_resized, axis=0)
    input_img = preprocess_input(input_img)

    score = model.predict(input_img)[0][0]
    heatmap = generate_gradcam(input_img)

    heatmap_color = cv2.applyColorMap(np.uint8(255 * heatmap), cv2.COLORMAP_JET)
    overlay = cv2.addWeighted(img_resized, 0.6, heatmap_color, 0.4, 0)

    confidence = score if score > 0.5 else (1 - score)

    # RESULT SECTION
    st.markdown('<div class="section-box">', unsafe_allow_html=True)

    if score > 0.5:
        st.markdown('<div class="fake-banner">❌ FAKE IMAGE DETECTED</div>', unsafe_allow_html=True)
    else:
        st.markdown('<div class="real-banner">✅ REAL IMAGE DETECTED</div>', unsafe_allow_html=True)

    st.markdown("### 📊 Confidence Level")
    st.progress(int(confidence * 100))
    st.write(f"{confidence*100:.2f}%")

    st.markdown('</div>', unsafe_allow_html=True)

    # VISUAL SECTION
    st.markdown('<div class="section-box">', unsafe_allow_html=True)
    st.markdown("### 🔍 Visual Explanation")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.image(img_resized, caption="Original")

    with col2:
        st.image(heatmap_color, caption="Heatmap")

    with col3:
        st.image(overlay, caption="Overlay")

    if score > 0.5:
        suspicious = get_suspicious_regions(heatmap)
        if suspicious:
            st.markdown("### ⚠️ Suspicious Areas Detected")
            for s in suspicious:
                st.write(s)

    st.markdown('</div>', unsafe_allow_html=True)

    # DOWNLOAD
    result_img = Image.fromarray(overlay)
    with tempfile.NamedTemporaryFile(delete=False, suffix=".png") as tmp:
        result_img.save(tmp.name)
        st.download_button("⬇️ Download Result", open(tmp.name, "rb"), file_name="result.png")

# FOOTER
st.markdown('<div class="footer">⚠️ For educational purposes only</div>', unsafe_allow_html=True)
#py -3.10 -m streamlit run app.py
