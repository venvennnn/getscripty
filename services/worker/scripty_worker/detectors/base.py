"""Swappable model interfaces.

Calling any unavailable adapter raises. It does not return a guessed result.
"""


class UnavailableModel:
    def __init__(self, name: str) -> None:
        self.name = name

    def run(self, video_id: str) -> None:
        raise NotImplementedError(
            f"{self.name} is not implemented. No output was produced for video {video_id}."
        )


def detector() -> UnavailableModel:
    return UnavailableModel("detector")


def embedder() -> UnavailableModel:
    return UnavailableModel("embedder")


def transcriber() -> UnavailableModel:
    return UnavailableModel("transcriber")


def ocr() -> UnavailableModel:
    return UnavailableModel("ocr")


def vlm() -> UnavailableModel:
    return UnavailableModel("vlm")
