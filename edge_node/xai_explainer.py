"""
Grad-CAM (Gradient-weighted Class Activation Mapping) for Explainable Surveillance AI.
Provides interpretable visual evidence for operator-facing alerts.
Highlights feature attributions directly on security camera frames.
"""

import io
import base64
import torch
import torch.nn.functional as F
import numpy as np
import cv2
from typing import Tuple, Optional


class GradCAMExplainer:
    def __init__(self, model: torch.nn.Module, target_layer: Optional[torch.nn.Module] = None):
        """
        Args:
            model: PyTorch SurveillanceClassifier
            target_layer: Convolutional layer to hook into (defaults to model.conv3)
        """
        self.model = model
        self.model.eval()
        self.target_layer = target_layer if target_layer is not None else getattr(model, "conv3", None)

        self.gradients: Optional[torch.Tensor] = None
        self.activations: Optional[torch.Tensor] = None

        if self.target_layer is not None:
            self.target_layer.register_forward_hook(self._forward_hook)
            self.target_layer.register_full_backward_hook(self._backward_hook)

    def _forward_hook(self, module, input, output):
        self.activations = output.detach()

    def _backward_hook(self, module, grad_input, grad_output):
        self.gradients = grad_output[0].detach()

    def generate_heatmap(
        self,
        input_tensor: torch.Tensor,
        target_class_idx: Optional[int] = None
    ) -> np.ndarray:
        """
        Computes normalized Grad-CAM saliency heatmap for the target class.
        """
        self.model.zero_grad()
        output = self.model(input_tensor)

        if target_class_idx is None:
            target_class_idx = int(torch.argmax(output, dim=1).item())

        # Target class score
        score = output[0, target_class_idx]
        score.backward(retain_graph=True)

        if self.gradients is None or self.activations is None:
            # Fallback if hooks didn't capture
            return np.ones((input_tensor.shape[2], input_tensor.shape[3]), dtype=np.float32) * 0.5

        # Global average pooling of gradients: alpha_k = (1/Z) * sum(grad)
        weights = torch.mean(self.gradients, dim=(2, 3), keepdim=True)
        # Weighted combination of forward activation maps
        cam = torch.sum(weights * self.activations, dim=1, keepdim=True)
        # Apply ReLU to retain only features that positively correlate with class
        cam = F.relu(cam)

        cam_np = cam.squeeze().cpu().numpy()
        cam_min, cam_max = np.min(cam_np), np.max(cam_np)
        if cam_max > cam_min:
            cam_np = (cam_np - cam_min) / (cam_max - cam_min)
        else:
            cam_np = np.zeros_like(cam_np)

        return cam_np.astype(np.float32)

    def overlay_on_frame(
        self,
        frame_bgr: np.ndarray,
        heatmap: np.ndarray,
        alpha: float = 0.5,
        colormap: int = cv2.COLORMAP_JET
    ) -> np.ndarray:
        """
        Resizes heatmap to frame dimensions, applies colormap, and blends with original image.
        """
        h, w = frame_bgr.shape[:2]
        heatmap_resized = cv2.resize(heatmap, (w, h))
        heatmap_uint8 = np.uint8(255 * heatmap_resized)
        colored_heatmap = cv2.applyColorMap(heatmap_uint8, colormap)

        blended = cv2.addWeighted(frame_bgr, 1.0 - alpha, colored_heatmap, alpha, 0)
        return blended

    def explain_alert(
        self,
        frame_bgr: np.ndarray,
        target_class_idx: int = 1,
        bbox: Optional[list] = None
    ) -> Tuple[np.ndarray, str]:
        """
        Generates full explainability visual with Grad-CAM heatmap, bounding box, and label overlay.
        Returns blended image array and base64 encoded data URI.
        """
        h, w = frame_bgr.shape[:2]
        # Preprocess frame for CNN (224x224, normalized)
        resized = cv2.resize(frame_bgr, (224, 224))
        rgb = cv2.cvtColor(resized, cv2.COLOR_BGR2RGB)
        tensor = torch.from_numpy(rgb).permute(2, 0, 1).float() / 255.0
        # Normalize with ImageNet stats
        mean = torch.tensor([0.485, 0.456, 0.406]).view(3, 1, 1)
        std = torch.tensor([0.229, 0.224, 0.225]).view(3, 1, 1)
        tensor = ((tensor - mean) / std).unsqueeze(0)

        heatmap = self.generate_heatmap(tensor, target_class_idx)
        blended = self.overlay_on_frame(frame_bgr, heatmap, alpha=0.55)

        # Draw explanation bounding box if provided
        if bbox and len(bbox) == 4:
            x1, y1, x2, y2 = bbox
            cv2.rectangle(blended, (x1, y1), (x2, y2), (0, 0, 255), 2)
            cv2.putText(
                blended,
                "EVIDENCE (Grad-CAM Saliency)",
                (x1, max(20, y1 - 8)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                (0, 0, 255),
                2
            )

        # Encode to JPEG base64 string for direct browser rendering
        _, buffer = cv2.imencode(".jpg", blended, [cv2.IMWRITE_JPEG_QUALITY, 85])
        base64_str = base64.b64encode(buffer).decode("utf-8")
        data_uri = f"data:image/jpeg;base64,{base64_str}"

        return blended, data_uri
