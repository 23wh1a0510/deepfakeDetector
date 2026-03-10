import tensorflow as tf
import numpy as np
import cv2
import matplotlib.pyplot as plt
from tensorflow.keras.models import load_model
from tensorflow.keras.applications.mobilenet_v2 import preprocess_input

# -----------------------------
# Load trained model
# -----------------------------
model = load_model("deepfake_model.h5")

# -----------------------------
# Image path (CHANGE THIS)
# -----------------------------
IMAGE_PATH = "dataset/real/real_00110.jpg"
  # put any image path here

IMG_SIZE = 224

# -----------------------------
# Load and preprocess image
# -----------------------------
img = cv2.imread(IMAGE_PATH)
img = cv2.resize(img, (IMG_SIZE, IMG_SIZE))
img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)

input_img = np.expand_dims(img_rgb, axis=0)
input_img = preprocess_input(input_img)

# -----------------------------
# Get last convolution layer
# -----------------------------
last_conv_layer = model.get_layer("Conv_1")

grad_model = tf.keras.models.Model(
    [model.inputs],
    [last_conv_layer.output, model.output]
)

# -----------------------------
# Compute Grad-CAM
# -----------------------------
with tf.GradientTape() as tape:
    conv_outputs, predictions = grad_model(input_img)
    loss = predictions[:, 0]

grads = tape.gradient(loss, conv_outputs)
pooled_grads = tf.reduce_mean(grads, axis=(0, 1, 2))

conv_outputs = conv_outputs[0]
heatmap = conv_outputs @ pooled_grads[..., tf.newaxis]
heatmap = tf.squeeze(heatmap)

heatmap = np.maximum(heatmap, 0)
heatmap /= np.max(heatmap)

# -----------------------------
# Overlay heatmap on image
# -----------------------------
heatmap = cv2.resize(heatmap, (IMG_SIZE, IMG_SIZE))

heatmap = np.uint8(255 * heatmap)
heatmap = cv2.applyColorMap(heatmap, cv2.COLORMAP_JET)

superimposed_img = heatmap * 0.4 + img

# -----------------------------
# Display results
# -----------------------------
plt.figure(figsize=(10,4))

plt.subplot(1,3,1)
plt.title("Original Image")
plt.imshow(img_rgb)
plt.axis("off")

plt.subplot(1,3,2)
plt.title("Grad-CAM Heatmap")
plt.imshow(heatmap)
plt.axis("off")

plt.subplot(1,3,3)
plt.title("Overlay")
plt.imshow(superimposed_img.astype("uint8"))
plt.axis("off")

plt.show()
