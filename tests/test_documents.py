import pytest

from invoice_intake.documents import content_block


def test_pdf_is_a_document_block(tmp_path):
    f = tmp_path / "a.pdf"
    f.write_bytes(b"%PDF-1.4")
    block = content_block(f)
    assert block["type"] == "document"
    assert block["source"]["media_type"] == "application/pdf"


@pytest.mark.parametrize("name, media_type", [
    ("a.jpg", "image/jpeg"),
    ("a.JPEG", "image/jpeg"),
    ("a.png", "image/png"),
])
def test_images_are_image_blocks(tmp_path, name, media_type):
    f = tmp_path / name
    f.write_bytes(b"fake")
    block = content_block(f)
    assert block["type"] == "image"
    assert block["source"]["media_type"] == media_type


def test_unknown_type_raises(tmp_path):
    f = tmp_path / "a.txt"
    f.write_text("hello")
    with pytest.raises(ValueError):
        content_block(f)
        