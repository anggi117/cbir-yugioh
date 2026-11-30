"""Ekstraktor fitur CBIR. Semua keluaran: float32, L2-normalisasi, sehingga kosinus = dot product."""
import cv2
import numpy as np

from .preprocess import CARD_H, CARD_W, crop_artwork

REGIONS = ("art", "card")


def canonical(img: np.ndarray) -> np.ndarray:
    """Seragamkan ukuran kartu ke 590x860 (gambar galeri bermacam ukuran)."""
    if img.shape[:2] == (CARD_H, CARD_W):
        return img
    return cv2.resize(img, (CARD_W, CARD_H), interpolation=cv2.INTER_AREA)


def region_of(card: np.ndarray, region: str) -> np.ndarray:
    card = canonical(card)
    if region == "art":
        return crop_artwork(card)
    if region == "card":
        return card
    raise ValueError(region)


def _l2(x: np.ndarray) -> np.ndarray:
    return x / (np.linalg.norm(x, axis=1, keepdims=True) + 1e-12)


# --- B0: histogram warna HSV per blok spasial 2x2 (akar -> jarak Hellinger ~ kosinus) --------
def hsv_hist(img: np.ndarray, bins=(8, 4, 4), grid=2) -> np.ndarray:
    hsv = cv2.cvtColor(cv2.resize(img, (128, 128), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2HSV)
    h, w = hsv.shape[:2]
    feats = []
    for gy in range(grid):
        for gx in range(grid):
            blk = hsv[gy * h // grid:(gy + 1) * h // grid, gx * w // grid:(gx + 1) * w // grid]
            hist = cv2.calcHist([blk], [0, 1, 2], None, list(bins), [0, 180, 0, 256, 0, 256]).ravel()
            feats.append(np.sqrt(hist / (hist.sum() + 1e-12)))
    return np.concatenate(feats).astype(np.float32)


# --- B1: dHash 16x16 (256 bit) sebagai vektor +-1 (kosinus monoton dengan jarak Hamming) --------
def dhash(img: np.ndarray, size=16) -> np.ndarray:
    g = cv2.cvtColor(cv2.resize(img, (size + 1, size), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
    bits = (g[:, 1:] > g[:, :-1]).ravel()
    return (bits.astype(np.float32) * 2 - 1)


class Extractor:
    """Pembungkus: __call__(list citra BGR region) -> (N, D) ternormalisasi."""

    def __init__(self, name: str, batch: int = 32):
        self.name, self.batch = name, batch
        self._model = None
        self._tf = None

    # ---- klasik
    def _classic(self, imgs):
        fn = hsv_hist if self.name == "hsv" else dhash
        return _l2(np.stack([fn(i) for i in imgs]))

    # ---- deep (pretrained, CPU)
    def _load_deep(self):
        if self.name == "resnet50":
            import timm
            self._model = timm.create_model("resnet50.a1_in1k", pretrained=True, num_classes=0).eval()
            cfg = self._model.pretrained_cfg
            self._mean, self._std, self._size = cfg["mean"], cfg["std"], 224
        elif self.name == "dinov2s":
            import timm
            self._model = timm.create_model("vit_small_patch14_dinov2.lvd142m", pretrained=True,
                                            num_classes=0, img_size=224).eval()
            cfg = self._model.pretrained_cfg
            self._mean, self._std, self._size = cfg["mean"], cfg["std"], 224
        elif self.name == "clip":
            import open_clip
            m, _, pre = open_clip.create_model_and_transforms("ViT-B-32", pretrained="laion2b_s34b_b79k")
            self._model = m.eval()
            self._mean = (0.48145466, 0.4578275, 0.40821073)
            self._std, self._size = (0.26862954, 0.26130258, 0.27577711), 224
        else:
            raise ValueError(self.name)

    def _deep(self, imgs):
        import torch
        if self._model is None:
            self._load_deep()
        mean = torch.tensor(self._mean).view(1, 3, 1, 1)
        std = torch.tensor(self._std).view(1, 3, 1, 1)
        out = []
        for i in range(0, len(imgs), self.batch):
            chunk = [cv2.cvtColor(cv2.resize(x, (self._size, self._size), interpolation=cv2.INTER_AREA),
                                  cv2.COLOR_BGR2RGB) for x in imgs[i:i + self.batch]]
            t = torch.from_numpy(np.stack(chunk)).permute(0, 3, 1, 2).float() / 255.0
            t = (t - mean) / std
            with torch.inference_mode():  # mode ini berlaku per thread, jadi dipasang di sini, bukan sekali saat memuat model
                f = self._model.encode_image(t) if self.name == "clip" else self._model(t)
            out.append(f.float().numpy())
        return _l2(np.concatenate(out))

    def __call__(self, imgs):
        return self._classic(imgs) if self.name in ("hsv", "dhash") else self._deep(imgs)


METHODS = ("hsv", "dhash", "resnet50", "dinov2s", "clip")
