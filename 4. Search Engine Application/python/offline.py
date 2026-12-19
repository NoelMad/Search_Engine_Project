from pathlib import Path
import numpy as np
from PIL import Image

from feature_extractor import FeatureExtractor

IMAGE_EXTENSIONS = ("*.jpg", "*.jpeg", "*.png", "*.webp")


def main() -> None:
    input_dir = Path("./static/reverse_img_store")
    output_dir = Path("./static/feature")
    output_dir.mkdir(parents=True, exist_ok=True)

    fe = FeatureExtractor()

    img_paths: list[Path] = []
    for ext in IMAGE_EXTENSIONS:
        img_paths.extend(input_dir.glob(ext))

    for img_path in sorted(set(img_paths)):
        if not img_path.is_file():
            continue

        with Image.open(img_path) as img:
            feature = fe.extract(img=img.convert("RGB"))

        feature_path = output_dir / f"{img_path.stem}.npy"
        np.save(feature_path, feature)


if __name__ == "__main__":
    main()