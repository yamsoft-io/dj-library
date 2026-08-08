from pathlib import Path

from dj_library.adapters.outbound.sources.csv_manifest import CsvManifestSourceReader
from dj_library.adapters.outbound.sources.local_folder import LocalFolderSourceReader
from dj_library.domain.entities import LibrarySource
from dj_library.domain.enums import SourceKind


def test_local_folder_reader_discovers_supported_files(tmp_path: Path):
    (tmp_path / "a.mp3").write_bytes(b"fake")
    (tmp_path / "ignore.txt").write_text("x")
    source = LibrarySource("folder", SourceKind.LOCAL_FOLDER, str(tmp_path))
    items = list(LocalFolderSourceReader().discover(source))
    assert len(items) == 1
    assert items[0].local_path.name == "a.mp3"


def test_csv_reader_supports_bulk_metadata(tmp_path: Path):
    audio = tmp_path / "a.mp3"
    audio.write_bytes(b"fake")
    manifest = tmp_path / "import.csv"
    manifest.write_text(
        "path,title,artist,bpm,key\n"
        "a.mp3,Track,Artist,124,8A\n",
        encoding="utf-8",
    )
    source = LibrarySource("csv", SourceKind.CSV_MANIFEST, str(manifest))
    item = next(iter(CsvManifestSourceReader().discover(source)))
    assert item.title == "Track"
    assert item.artist == "Artist"
    assert item.bpm == 124
    assert item.musical_key == "8A"
