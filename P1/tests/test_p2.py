from io import BytesIO
from zipfile import ZipFile

from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_conversion_forwards_codec_and_bitrate(monkeypatch):
    def open_converter(request, timeout):
        assert request.full_url.endswith("/video/convert?codec=vp8&bitrate_kbps=250")
        assert request.data == b"source"
        return BytesIO(b"converted")

    monkeypatch.setattr("urllib.request.urlopen", open_converter)
    result = client.post(
        "/video/convert?codec=vp8&bitrate_kbps=250",
        files={"file": ("source.mp4", b"source")},
    )
    assert result.status_code == 200
    assert result.headers["content-type"] == "video/webm"
    assert result.content == b"converted"


def test_conversion_validates_codec_and_upload():
    invalid_codec = client.post("/video/convert?codec=unknown", files={"file": ("x", b"x")})
    empty_upload = client.post("/video/convert?codec=av1", files={"file": ("x", b"")})
    assert invalid_codec.status_code == 422
    assert empty_upload.status_code == 400


def test_hls_preview_serves_members_from_generated_archive(monkeypatch):
    marker = b"#EXTM3U\nvariant_0.m3u8\n"
    archive = BytesIO()
    with ZipFile(archive, "w") as bundle:
        bundle.writestr("master.m3u8", marker)
        bundle.writestr("variant_0_0000.ts", b"segment")
    monkeypatch.setattr("app.main._hls_previews", {})
    monkeypatch.setattr("urllib.request.urlopen", lambda *args, **kwargs: BytesIO(archive.getvalue()))

    created = client.post("/video/hls-preview", files={"file": ("source.mp4", b"source")})
    assert created.status_code == 201
    preview = created.json()
    playlist = client.get(preview["playlist"])
    assert playlist.headers["content-type"] == "application/vnd.apple.mpegurl"
    assert playlist.content == marker
    assert "content-disposition" not in playlist.headers
    segment = client.get(preview["playlist"].replace("master.m3u8", "variant_0_0000.ts"))
    assert segment.status_code == 200
    assert segment.headers["content-type"] == "video/mp2t"
    assert "content-disposition" not in segment.headers
    assert segment.content == b"segment"
    download = client.get(preview["download"])
    direct = client.post("/video/ladder", files={"file": ("source.mp4", b"source")})
    for result in (download, direct):
        assert result.status_code == 200
        assert result.headers["content-type"] == "application/zip"
        assert result.headers["content-disposition"] == 'attachment; filename="ladder.zip"'
        assert result.content == archive.getvalue()
    assert client.get(preview["playlist"].replace("master.m3u8", "missing.ts")).status_code == 404
