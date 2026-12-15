"""Optional local visual descriptor. No network or classification head."""

import hashlib, io
from functools import lru_cache
from pathlib import Path
from PIL import Image

SHA = "047dcff4addef86ea5bc2eff13c9614dc11f47ab1160d0a71a25e7db994f4e1f"


@lru_cache(1)
def load():
    import torch, torchvision

    weights = (
        Path(__file__).resolve().parents[2]
        / "FINAL_IEEE_SUBMISSION_913/tests_repro/models/mobilenet_v3_small-047dcff4.pth"
    )
    payload = weights.read_bytes()
    if hashlib.sha256(payload).hexdigest() != SHA:
        raise ValueError("unexpected weights")
    torch.set_num_threads(1)
    net = torchvision.models.mobilenet_v3_small(weights=None)
    net.load_state_dict(
        torch.load(io.BytesIO(payload), map_location="cpu", weights_only=True)
    )
    net.classifier = torch.nn.Identity()
    net.eval()
    return (
        torch,
        net,
        torchvision.models.MobileNet_V3_Small_Weights.IMAGENET1K_V1.transforms(),
    )


def embed(jpeg):
    torch, net, tf = load()
    with torch.inference_mode(), Image.open(io.BytesIO(jpeg)) as img:
        return net(tf(img.convert("RGB"))[None])[0].tolist()
