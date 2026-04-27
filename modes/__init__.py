from typing import Callable, TypedDict

from modes import autonomous_driving, embodied_intel


class ModeSpec(TypedDict):
    label: str
    build_prompt: Callable[[str], str]


REGISTRY: dict[str, ModeSpec] = {
    "autonomous_driving": {
        "label": "Autonomous Driving",
        "build_prompt": autonomous_driving.build_prompt,
    },
    "embodied_intel": {
        "label": "Embodied Intelligence",
        "build_prompt": embodied_intel.build_prompt,
    },
}
