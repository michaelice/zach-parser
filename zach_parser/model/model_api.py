from zach_parser.model.vlm_service import VisionClient


def get_vision_model(config):
    if config.get("cls", "http") != "http":
        raise ValueError("Unsupported vision protocol. Use http.")
    return VisionClient(config)
